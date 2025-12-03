#!/usr/bin/env python3
"""评估运行器 (Phase 9 更新版)

运行完整的推荐系统评估，测试 Phase 9 增强功能：
- Phase 8: LLM 工具选择
- Phase 9.2: 参数验证
- Phase 9.3: 依赖检查
- Phase 9.4: 工具链推荐

用法:
    python tests/evaluation/eval_runner.py
    python tests/evaluation/eval_runner.py --output reports/eval_report.json
    python tests/evaluation/eval_runner.py --test-phase9  # 测试 Phase 9 功能
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root / "src"))
sys.path.insert(0, str(project_root / "tests" / "evaluation"))

from metrics import (
    RecommendationMetrics,
    EvaluationResult,
    evaluate_single_query,
)


class EvaluationRunner:
    """评估运行器 (Phase 9 增强版)"""

    def __init__(
        self,
        ground_truth_path: Optional[Path] = None,
        k_values: List[int] = [1, 3, 5],
        test_phase9: bool = False,
    ):
        """初始化评估运行器

        Args:
            ground_truth_path: ground truth 数据文件路径
            k_values: 要计算的 K 值列表
            test_phase9: 是否测试 Phase 9 功能（参数验证、依赖检查、推荐）
        """
        self.k_values = k_values
        self.test_phase9 = test_phase9

        # 加载 ground truth
        if ground_truth_path is None:
            ground_truth_path = Path(__file__).parent / "ground_truth_queries.json"

        with open(ground_truth_path, "r", encoding="utf-8") as f:
            self.ground_truth = json.load(f)

        self.queries = self.ground_truth["queries"]
        self.result = EvaluationResult()

        # Phase 9 统计
        self.phase9_stats = {
            "parameter_validation_checks": 0,
            "parameter_validation_errors": 0,
            "parameter_validation_warnings": 0,
            "dependency_checks": 0,
            "dependency_errors": 0,
            "recommendations_made": 0,
            "recommendations_accurate": 0,
        }

    def get_recommender(self, model: str = "gpt-4o-mini", min_relevance: float = 0.6):
        """获取推荐器实例（Phase 8 + Phase 9）

        Args:
            model: LLM 模型名称
            min_relevance: 最低相关性阈值
        """
        try:
            # 先确保技能系统已初始化
            from react_agent.skills_system.integration import (
                initialize_skills_system,
                get_all_skills,
                GLOBAL_SKILLS_REGISTRY,
            )

            # 检查是否已初始化
            if len(get_all_skills()) == 0:
                # 需要初始化
                from react_agent.tools_extended import ALL_GEOPHYSICS_TOOLS
                initialize_skills_system(ALL_GEOPHYSICS_TOOLS)
                print(f"✅ 技能系统已初始化 ({GLOBAL_SKILLS_REGISTRY.count()} 个工具)")

            # Phase 8: 使用 LLM 工具选择器
            from react_agent.skills_system import select_tools_for_query

            # Phase 9: 导入参数验证器和依赖检查器
            if self.test_phase9:
                try:
                    from react_agent.skills_system.parameter_validator import ParameterValidator
                    from react_agent.skills_system.dependency_checker import DependencyChecker

                    self.validator = ParameterValidator()
                    self.checker = DependencyChecker(GLOBAL_SKILLS_REGISTRY)
                    print("✅ Phase 9 功能已启用（参数验证、依赖检查、推荐）")
                except ImportError as e:
                    print(f"⚠️  Phase 9 功能不可用: {e}")
                    self.test_phase9 = False

            # 返回一个包装类，提供兼容的接口
            class LLMRecommenderWrapper:
                """包装 LLM 工具选择器，提供兼容评估脚本的接口"""

                def __init__(self, model: str, min_relevance: float, parent):
                    self.model = model
                    self.min_relevance = min_relevance
                    self.parent = parent  # 引用父类以访问 Phase 9 功能

                def recommend_skills_for_query(self, query, max_recommendations=5, min_score=0.1):
                    """
                    兼容接口：调用 LLM 工具选择器

                    Returns:
                        推荐结果列表，格式与旧版本兼容
                    """
                    try:
                        result = select_tools_for_query(
                            query=query,
                            conversation_history=None,  # 评估时不传递历史
                            model=self.model,
                            min_relevance=max(min_score, self.min_relevance),
                        )

                        # 转换为评估脚本期望的格式
                        recommendations = []
                        skill_map = {skill.tool.name: skill for skill in get_all_skills()}

                        for rec in result["recommendations"]:
                            tool_id = rec["tool_id"]
                            if tool_id in skill_map:
                                skill = skill_map[tool_id]
                                recommendations.append({
                                    "skill": skill,
                                    "score": rec["relevance"],
                                    "reason": rec["reason"],
                                })

                        # Phase 9: 如果启用，测试参数验证和依赖检查
                        if self.parent.test_phase9 and recommendations:
                            self._test_phase9_features(recommendations, query)

                        return recommendations

                    except Exception as e:
                        print(f"Warning: LLM tool selection failed for query '{query}': {e}")
                        return []

                def _test_phase9_features(self, recommendations, query):
                    """测试 Phase 9 功能（仅用于评估，不影响推荐结果）"""

                    # 1. 测试参数验证
                    for rec in recommendations[:1]:  # 只测试第一个推荐工具
                        skill = rec["skill"]

                        # 使用示例参数进行验证测试
                        if skill.metadata.examples:
                            example_params = skill.metadata.examples[0].parameters

                            try:
                                validation_result = self.parent.validator.validate(skill, example_params)
                                self.parent.phase9_stats["parameter_validation_checks"] += 1

                                if not validation_result.is_valid:
                                    self.parent.phase9_stats["parameter_validation_errors"] += 1

                                if validation_result.warnings:
                                    self.parent.phase9_stats["parameter_validation_warnings"] += len(validation_result.warnings)

                            except Exception as e:
                                pass  # 忽略验证错误，不影响评估

                    # 2. 测试依赖检查
                    for rec in recommendations[:1]:
                        skill = rec["skill"]

                        try:
                            dep_result = self.parent.checker.check_dependencies(
                                skill,
                                execution_history=[]  # 空历史
                            )
                            self.parent.phase9_stats["dependency_checks"] += 1

                            if dep_result.missing_skills:
                                self.parent.phase9_stats["dependency_errors"] += 1

                        except Exception as e:
                            pass

                    # 3. 测试工具链推荐
                    for rec in recommendations[:1]:
                        skill = rec["skill"]

                        try:
                            tool_recommendations = self.parent.checker.recommend_next_tools(
                                skill.id,
                                [skill.id]
                            )

                            if tool_recommendations.next_tools:
                                self.parent.phase9_stats["recommendations_made"] += 1

                                # 验证推荐是否准确（检查推荐的工具是否确实依赖当前工具）
                                for next_tool_id in tool_recommendations.next_tools:
                                    next_skill = GLOBAL_SKILLS_REGISTRY.get(next_tool_id)
                                    if next_skill and skill.id in next_skill.metadata.related_skills:
                                        self.parent.phase9_stats["recommendations_accurate"] += 1

                        except Exception as e:
                            pass

            return LLMRecommenderWrapper(model=model, min_relevance=min_relevance, parent=self)

        except ImportError as e:
            print(f"Warning: Could not import recommender: {e}")
            return None

    def run_tool_selection_eval(self) -> Dict[str, Any]:
        """运行工具选择评估

        Returns:
            评估结果字典
        """
        recommender = self.get_recommender()
        if recommender is None:
            return {"error": "Recommender not available"}

        self.result = EvaluationResult()

        print(f"\n运行工具选择评估 (共 {len(self.queries)} 个查询)...")

        for i, query_data in enumerate(self.queries, 1):
            query_id = query_data["id"]
            query = query_data["query"]
            expected = query_data["expected_tools"]
            relevance_scores = query_data.get("relevance_scores", {})

            if i % 10 == 0:
                print(f"  进度: {i}/{len(self.queries)}")

            # 获取推荐结果
            try:
                recommendations = recommender.recommend_skills_for_query(
                    query, max_recommendations=5
                )
                # 提取工具 ID（而非中文名称）
                if recommendations and isinstance(recommendations[0], dict):
                    # 使用 skill.id 匹配 ground truth 中的工具ID
                    recommended = [r["skill"].id for r in recommendations]
                else:
                    recommended = [str(r) for r in recommendations]
            except Exception as e:
                print(f"Error evaluating query {query_id}: {e}")
                recommended = []

            # 计算指标
            metrics = evaluate_single_query(
                recommended=recommended,
                expected=expected,
                relevance_scores=relevance_scores,
                k_values=self.k_values
            )

            # 添加结果
            self.result.add_query_result(
                query_id=query_id,
                query=query,
                recommended=recommended,
                expected=expected,
                relevance_scores=relevance_scores,
                metrics=metrics
            )

        # 计算汇总
        self.result.compute_summary()

        print("✅ 评估完成")
        return self.result.to_dict()

    def run_category_analysis(self) -> Dict[str, Any]:
        """按类别分析评估结果

        Returns:
            按类别的评估结果
        """
        if not self.result.queries:
            self.run_tool_selection_eval()

        # 按类别分组
        category_results: Dict[str, List[Dict]] = {}

        for i, query_data in enumerate(self.queries):
            category = query_data.get("expected_category", "unknown")
            if category not in category_results:
                category_results[category] = []

            if i < len(self.result.queries):
                category_results[category].append(self.result.queries[i])

        # 计算每个类别的统计
        category_summary = {}
        for category, results in category_results.items():
            if not results:
                continue

            metrics_avg = {}
            for metric in ["precision_at_1", "recall_at_3", "mrr", "hit_rate"]:
                values = [r["metrics"].get(metric, 0.0) for r in results]
                metrics_avg[metric] = sum(values) / len(values) if values else 0.0

            category_summary[category] = {
                "count": len(results),
                "metrics": metrics_avg
            }

        return category_summary

    def run_difficulty_analysis(self) -> Dict[str, Any]:
        """按难度分析评估结果

        Returns:
            按难度的评估结果
        """
        if not self.result.queries:
            self.run_tool_selection_eval()

        # 按难度分组
        difficulty_results: Dict[str, List[Dict]] = {}

        for i, query_data in enumerate(self.queries):
            difficulty = query_data.get("difficulty", "unknown")
            if difficulty not in difficulty_results:
                difficulty_results[difficulty] = []

            if i < len(self.result.queries):
                difficulty_results[difficulty].append(self.result.queries[i])

        # 计算每个难度的统计
        difficulty_summary = {}
        for difficulty, results in difficulty_results.items():
            if not results:
                continue

            metrics_avg = {}
            for metric in ["precision_at_1", "recall_at_3", "mrr", "hit_rate"]:
                values = [r["metrics"].get(metric, 0.0) for r in results]
                metrics_avg[metric] = sum(values) / len(values) if values else 0.0

            difficulty_summary[difficulty] = {
                "count": len(results),
                "metrics": metrics_avg
            }

        return difficulty_summary

    def generate_report(self, output_path: Optional[Path] = None) -> str:
        """生成评估报告

        Args:
            output_path: 输出路径（可选）

        Returns:
            Markdown 格式的报告
        """
        if not self.result.queries:
            self.run_tool_selection_eval()

        category_analysis = self.run_category_analysis()
        difficulty_analysis = self.run_difficulty_analysis()

        # 生成 Markdown 报告
        report_lines = [
            "# GeoWorld V2 Evaluation Report",
            "",
            f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**System Version**: Phase 9 - Enhanced Skills System",
            f"**Total Queries**: {len(self.result.queries)}",
            f"**K Values**: {self.k_values}",
            "",
            "---",
            "",
            "## System Configuration",
            "",
            "### Phase 8: LLM Tool Selection",
            "- **Recommendation Method**: LLM-based semantic selection",
            "- **Tool Selector Model**: gpt-4o-mini",
            "- **Min Relevance Threshold**: 0.6",
            "- **No keyword matching** (removed in Phase 8)",
            "- **No tool reuse logic** (removed in Phase 8)",
            "",
        ]

        # 添加 Phase 9 功能说明
        if self.test_phase9:
            report_lines.extend([
                "### Phase 9: Enhanced Features",
                "- **Parameter Validation**: ✅ Enabled (assumptions/limitations checking)",
                "- **Dependency Checking**: ✅ Enabled (Python packages + tool dependencies)",
                "- **Tool Chain Recommendation**: ✅ Enabled (intelligent next-step suggestions)",
                "",
                "#### Phase 9 Statistics",
                "",
                "| Feature | Count |",
                "|---------|-------|",
                f"| Parameter Validation Checks | {self.phase9_stats['parameter_validation_checks']} |",
                f"| Parameter Validation Errors | {self.phase9_stats['parameter_validation_errors']} |",
                f"| Parameter Validation Warnings | {self.phase9_stats['parameter_validation_warnings']} |",
                f"| Dependency Checks | {self.phase9_stats['dependency_checks']} |",
                f"| Dependency Errors Found | {self.phase9_stats['dependency_errors']} |",
                f"| Tool Recommendations Made | {self.phase9_stats['recommendations_made']} |",
                f"| Accurate Recommendations | {self.phase9_stats['recommendations_accurate']} |",
                "",
            ])
        else:
            report_lines.extend([
                "### Phase 9: Enhanced Features",
                "- **Status**: ⚠️ Not tested (use --test-phase9 flag)",
                "",
            ])

        report_lines.extend([
            "---",
            "",
            "## Overall Performance",
            "",
            "| Metric | Value |",
            "|--------|-------|",
        ])

        summary = self.result.summary
        for metric, value in sorted(summary.items()):
            report_lines.append(f"| {metric} | {value:.4f} |")

        report_lines.extend([
            "",
            "---",
            "",
            "## Performance by Category",
            "",
            "| Category | Count | P@1 | R@3 | MRR | Hit Rate |",
            "|----------|-------|-----|-----|-----|----------|",
        ])

        for cat, data in sorted(category_analysis.items()):
            metrics = data["metrics"]
            report_lines.append(
                f"| {cat} | {data['count']} | "
                f"{metrics.get('precision_at_1', 0):.2%} | "
                f"{metrics.get('recall_at_3', 0):.2%} | "
                f"{metrics.get('mrr', 0):.3f} | "
                f"{metrics.get('hit_rate', 0):.2%} |"
            )

        report_lines.extend([
            "",
            "---",
            "",
            "## Performance by Difficulty",
            "",
            "| Difficulty | Count | P@1 | R@3 | MRR | Hit Rate |",
            "|------------|-------|-----|-----|-----|----------|",
        ])

        for diff, data in sorted(difficulty_analysis.items()):
            metrics = data["metrics"]
            report_lines.append(
                f"| {diff} | {data['count']} | "
                f"{metrics.get('precision_at_1', 0):.2%} | "
                f"{metrics.get('recall_at_3', 0):.2%} | "
                f"{metrics.get('mrr', 0):.3f} | "
                f"{metrics.get('hit_rate', 0):.2%} |"
            )

        # 添加详细结果（前10条有问题的查询）
        failed_queries = [
            q for q in self.result.queries
            if q["metrics"].get("hit_rate", 0) == 0 and q["expected"]
        ]

        if failed_queries:
            report_lines.extend([
                "",
                "---",
                "",
                "## Failed Queries (No Hits)",
                "",
            ])

            for q in failed_queries[:10]:
                report_lines.extend([
                    f"### Query {q['query_id']}: {q['query'][:80]}...",
                    f"- **Expected**: {q['expected']}",
                    f"- **Recommended**: {q['recommended'][:3]}",
                    "",
                ])

        # 保存报告
        report = "\n".join(report_lines)

        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(report, encoding="utf-8")

            # 同时保存 JSON 格式
            json_path = output_path.with_suffix(".json")
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump({
                    "summary": self.result.summary,
                    "category_analysis": category_analysis,
                    "difficulty_analysis": difficulty_analysis,
                    "queries": self.result.queries,
                    "phase9_stats": self.phase9_stats if self.test_phase9 else None,
                    "metadata": {
                        "generated_at": datetime.now().isoformat(),
                        "total_queries": len(self.result.queries),
                        "k_values": self.k_values,
                        "phase9_enabled": self.test_phase9,
                    }
                }, f, indent=2, ensure_ascii=False)

        return report

    def check_thresholds(
        self,
        precision_at_1_min: float = 0.4,
        recall_at_3_min: float = 0.3,
        mrr_min: float = 0.5
    ) -> Dict[str, bool]:
        """检查是否达到性能阈值

        Args:
            precision_at_1_min: P@1 最低阈值
            recall_at_3_min: R@3 最低阈值
            mrr_min: MRR 最低阈值

        Returns:
            各阈值的达标情况
        """
        if not self.result.summary:
            self.run_tool_selection_eval()

        summary = self.result.summary
        return {
            "precision_at_1_passed": summary.get("avg_precision_at_1", 0) >= precision_at_1_min,
            "recall_at_3_passed": summary.get("avg_recall_at_3", 0) >= recall_at_3_min,
            "mrr_passed": summary.get("avg_mrr", 0) >= mrr_min,
            "all_passed": (
                summary.get("avg_precision_at_1", 0) >= precision_at_1_min and
                summary.get("avg_recall_at_3", 0) >= recall_at_3_min and
                summary.get("avg_mrr", 0) >= mrr_min
            )
        }


def main():
    parser = argparse.ArgumentParser(description="Run recommendation evaluation (Phase 9 enhanced)")
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output path for report"
    )
    parser.add_argument(
        "--json-only",
        action="store_true",
        help="Only output JSON results"
    )
    parser.add_argument(
        "--test-phase9",
        action="store_true",
        help="Enable Phase 9 feature testing (parameter validation, dependency checking, tool recommendations)"
    )
    args = parser.parse_args()

    print("="*70)
    print("GeoWorld V2 Evaluation Runner")
    print("="*70)
    print(f"Phase 9 Testing: {'✅ Enabled' if args.test_phase9 else '⚠️  Disabled'}")
    print("="*70)

    # 运行评估
    runner = EvaluationRunner(test_phase9=args.test_phase9)

    print("\n🚀 Running tool selection evaluation...")
    results = runner.run_tool_selection_eval()

    if args.json_only:
        print(json.dumps(results, indent=2, ensure_ascii=False))
        return

    # 生成报告
    output_path = args.output
    if output_path is None:
        reports_dir = Path(__file__).parent / "reports"
        reports_dir.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        phase9_suffix = "_phase9" if args.test_phase9 else ""
        output_path = reports_dir / f"eval_report{phase9_suffix}_{timestamp}.md"

    report = runner.generate_report(Path(output_path))

    print("\n" + "=" * 70)
    print(report)
    print("=" * 70)

    # 检查阈值
    thresholds = runner.check_thresholds()
    print(f"\n🎯 Threshold Check: {'✅ PASSED' if thresholds['all_passed'] else '❌ FAILED'}")
    for key, passed in thresholds.items():
        if key != "all_passed":
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"  - {key}: {status}")

    # Phase 9 统计摘要
    if args.test_phase9:
        print(f"\n📊 Phase 9 Statistics:")
        print(f"  - Parameter Validations: {runner.phase9_stats['parameter_validation_checks']}")
        print(f"  - Dependency Checks: {runner.phase9_stats['dependency_checks']}")
        print(f"  - Tool Recommendations: {runner.phase9_stats['recommendations_made']}")

        if runner.phase9_stats['recommendations_made'] > 0:
            accuracy = runner.phase9_stats['recommendations_accurate'] / runner.phase9_stats['recommendations_made']
            print(f"  - Recommendation Accuracy: {accuracy:.1%}")

    print(f"\n📁 Report saved to: {output_path}")
    print(f"📁 JSON data saved to: {Path(output_path).with_suffix('.json')}")


if __name__ == "__main__":
    main()
