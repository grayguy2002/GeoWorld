"""评估指标模块

实现推荐系统常用的评估指标，包括：
- Precision@K: 前K个推荐中相关项的比例
- Recall@K: 前K个推荐覆盖的相关项比例
- MRR (Mean Reciprocal Rank): 平均倒数排名
- NDCG@K: 归一化折损累积增益
- MAP (Mean Average Precision): 平均精度均值
"""

from typing import List, Dict, Set, Optional, Tuple, Any
import math


class RecommendationMetrics:
    """推荐系统评估指标"""

    @staticmethod
    def precision_at_k(
        recommended: List[str],
        expected: List[str],
        k: int
    ) -> float:
        """计算 Precision@K

        Precision@K = |推荐的前K个 ∩ 期望的| / K

        Args:
            recommended: 推荐的工具列表（按分数排序）
            expected: 期望的相关工具列表
            k: 评估的前K个

        Returns:
            Precision@K 值，范围 [0, 1]
        """
        if k <= 0:
            return 0.0

        top_k = set(recommended[:k])
        expected_set = set(expected)

        if not top_k:
            return 0.0

        hits = len(top_k & expected_set)
        return hits / k

    @staticmethod
    def recall_at_k(
        recommended: List[str],
        expected: List[str],
        k: int
    ) -> float:
        """计算 Recall@K

        Recall@K = |推荐的前K个 ∩ 期望的| / |期望的|

        Args:
            recommended: 推荐的工具列表（按分数排序）
            expected: 期望的相关工具列表
            k: 评估的前K个

        Returns:
            Recall@K 值，范围 [0, 1]
        """
        if not expected:
            return 1.0  # 如果没有期望的工具，认为完全召回

        top_k = set(recommended[:k])
        expected_set = set(expected)

        hits = len(top_k & expected_set)
        return hits / len(expected_set)

    @staticmethod
    def mrr(
        recommended: List[str],
        expected: List[str]
    ) -> float:
        """计算 Mean Reciprocal Rank (MRR)

        MRR = 1 / (第一个相关项的排名)

        Args:
            recommended: 推荐的工具列表（按分数排序）
            expected: 期望的相关工具列表

        Returns:
            MRR 值，范围 [0, 1]，如果没有相关项返回 0
        """
        if not expected:
            return 1.0

        expected_set = set(expected)

        for rank, tool in enumerate(recommended, start=1):
            if tool in expected_set:
                return 1.0 / rank

        return 0.0

    @staticmethod
    def dcg_at_k(
        recommended: List[str],
        relevance_scores: Dict[str, float],
        k: int
    ) -> float:
        """计算 Discounted Cumulative Gain (DCG@K)

        DCG@K = Σ(i=1 to K) rel_i / log2(i+1)

        Args:
            recommended: 推荐的工具列表（按分数排序）
            relevance_scores: 工具的相关性分数字典
            k: 评估的前K个

        Returns:
            DCG@K 值
        """
        dcg = 0.0
        for i, tool in enumerate(recommended[:k], start=1):
            rel = relevance_scores.get(tool, 0.0)
            dcg += rel / math.log2(i + 1)
        return dcg

    @staticmethod
    def ndcg_at_k(
        recommended: List[str],
        relevance_scores: Dict[str, float],
        k: int
    ) -> float:
        """计算 Normalized Discounted Cumulative Gain (NDCG@K)

        NDCG@K = DCG@K / IDCG@K

        Args:
            recommended: 推荐的工具列表（按分数排序）
            relevance_scores: 工具的相关性分数字典
            k: 评估的前K个

        Returns:
            NDCG@K 值，范围 [0, 1]
        """
        # 计算实际 DCG
        dcg = RecommendationMetrics.dcg_at_k(recommended, relevance_scores, k)

        # 计算理想 DCG (IDCG) - 按相关性分数排序的理想排列
        ideal_order = sorted(relevance_scores.keys(),
                            key=lambda x: relevance_scores[x],
                            reverse=True)
        idcg = RecommendationMetrics.dcg_at_k(ideal_order, relevance_scores, k)

        if idcg == 0:
            return 0.0

        return dcg / idcg

    @staticmethod
    def average_precision(
        recommended: List[str],
        expected: List[str]
    ) -> float:
        """计算 Average Precision (AP)

        AP = Σ(P@k * rel_k) / |期望的|

        Args:
            recommended: 推荐的工具列表（按分数排序）
            expected: 期望的相关工具列表

        Returns:
            AP 值，范围 [0, 1]
        """
        if not expected:
            return 1.0

        expected_set = set(expected)
        hits = 0
        sum_precision = 0.0

        for rank, tool in enumerate(recommended, start=1):
            if tool in expected_set:
                hits += 1
                precision = hits / rank
                sum_precision += precision

        return sum_precision / len(expected_set)

    @staticmethod
    def map_score(
        results: List[Tuple[List[str], List[str]]]
    ) -> float:
        """计算 Mean Average Precision (MAP)

        MAP = Σ(AP_i) / n

        Args:
            results: 列表，每项为 (推荐列表, 期望列表) 元组

        Returns:
            MAP 值，范围 [0, 1]
        """
        if not results:
            return 0.0

        total_ap = sum(
            RecommendationMetrics.average_precision(rec, exp)
            for rec, exp in results
        )

        return total_ap / len(results)

    @staticmethod
    def hit_rate(
        recommended: List[str],
        expected: List[str]
    ) -> float:
        """计算命中率 (是否有至少一个相关项被推荐)

        Args:
            recommended: 推荐的工具列表
            expected: 期望的相关工具列表

        Returns:
            1.0 如果有命中，否则 0.0
        """
        if not expected:
            return 1.0

        recommended_set = set(recommended)
        expected_set = set(expected)

        return 1.0 if (recommended_set & expected_set) else 0.0


class EvaluationResult:
    """评估结果容器"""

    def __init__(self):
        self.queries: List[Dict[str, Any]] = []
        self.summary: Dict[str, float] = {}

    def add_query_result(
        self,
        query_id: int,
        query: str,
        recommended: List[str],
        expected: List[str],
        relevance_scores: Dict[str, float],
        metrics: Dict[str, float]
    ):
        """添加单个查询的评估结果"""
        self.queries.append({
            "query_id": query_id,
            "query": query,
            "recommended": recommended,
            "expected": expected,
            "relevance_scores": relevance_scores,
            "metrics": metrics
        })

    def compute_summary(self):
        """计算汇总统计"""
        if not self.queries:
            return

        # 收集所有指标
        metric_names = set()
        for q in self.queries:
            metric_names.update(q["metrics"].keys())

        # 计算每个指标的平均值
        for metric in metric_names:
            values = [q["metrics"].get(metric, 0.0) for q in self.queries]
            self.summary[f"avg_{metric}"] = sum(values) / len(values)
            self.summary[f"min_{metric}"] = min(values)
            self.summary[f"max_{metric}"] = max(values)

        # 计算 MAP
        results = [(q["recommended"], q["expected"]) for q in self.queries]
        self.summary["map"] = RecommendationMetrics.map_score(results)

        # 计算总体命中率
        hit_rates = [q["metrics"].get("hit_rate", 0.0) for q in self.queries]
        self.summary["overall_hit_rate"] = sum(hit_rates) / len(hit_rates)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "summary": self.summary,
            "queries": self.queries,
            "total_queries": len(self.queries)
        }


def evaluate_single_query(
    recommended: List[str],
    expected: List[str],
    relevance_scores: Dict[str, float],
    k_values: List[int] = [1, 3, 5]
) -> Dict[str, float]:
    """评估单个查询的所有指标

    Args:
        recommended: 推荐的工具列表
        expected: 期望的工具列表
        relevance_scores: 相关性分数
        k_values: 要计算的 K 值列表

    Returns:
        指标字典
    """
    metrics = {}

    # 计算各个 K 值的指标
    for k in k_values:
        metrics[f"precision_at_{k}"] = RecommendationMetrics.precision_at_k(
            recommended, expected, k
        )
        metrics[f"recall_at_{k}"] = RecommendationMetrics.recall_at_k(
            recommended, expected, k
        )
        metrics[f"ndcg_at_{k}"] = RecommendationMetrics.ndcg_at_k(
            recommended, relevance_scores, k
        )

    # 计算其他指标
    metrics["mrr"] = RecommendationMetrics.mrr(recommended, expected)
    metrics["average_precision"] = RecommendationMetrics.average_precision(
        recommended, expected
    )
    metrics["hit_rate"] = RecommendationMetrics.hit_rate(recommended, expected)

    return metrics


# 便捷函数
def precision_at_1(recommended: List[str], expected: List[str]) -> float:
    """Precision@1 便捷函数"""
    return RecommendationMetrics.precision_at_k(recommended, expected, 1)


def recall_at_3(recommended: List[str], expected: List[str]) -> float:
    """Recall@3 便捷函数"""
    return RecommendationMetrics.recall_at_k(recommended, expected, 3)


def recall_at_5(recommended: List[str], expected: List[str]) -> float:
    """Recall@5 便捷函数"""
    return RecommendationMetrics.recall_at_k(recommended, expected, 5)


__all__ = [
    "RecommendationMetrics",
    "EvaluationResult",
    "evaluate_single_query",
    "precision_at_1",
    "recall_at_3",
    "recall_at_5",
]
