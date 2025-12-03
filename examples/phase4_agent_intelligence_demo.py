#!/usr/bin/env python3
"""Phase 4 演示：Agent 智能化与 CLI 增强

演示 Phase 4 的核心功能：
1. 智能技能选择与推荐
2. 上下文感知推荐
3. 依赖检查
4. CLI 技能命令系统
"""

import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from react_agent.skills_system import (
    # Phase 3 基础
    initialize_skills_system,
    get_all_skills,
    GLOBAL_SKILLS_REGISTRY,
    # Phase 4 新增
    DependencyChecker,
    ContextAwareRecommender,
    SmartToolSelector,
    prepare_tools_for_agent,
    get_recommended_tools_for_query,
    # CLI 命令
    handle_skills_command,
    cmd_skills_list,
    cmd_skills_recommend,
)


def print_section(title: str):
    """打印章节标题"""
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print('=' * 70)


def demo_1_dependency_checking():
    """演示 1: 依赖检查功能"""
    print_section("演示 1: 依赖检查")

    skills = get_all_skills()

    print("\n检查所有技能的依赖状态:\n")

    for skill in skills[:3]:  # 只检查前3个
        print(f"技能: {skill.name} ({skill.id})")
        result = DependencyChecker.check_skill_dependencies(skill)

        if result["satisfied"]:
            print(f"  ✅ 依赖满足")
        else:
            print(f"  ❌ 缺失依赖: {', '.join(result['missing'])}")

        if result["optional_missing"]:
            print(f"  ⚠️  可选依赖缺失: {', '.join(result['optional_missing'])}")

        # 显示安装命令
        if result["missing"]:
            installable = DependencyChecker.get_installable_dependencies(skill)
            if installable:
                print(f"  📦 安装命令: pip install {' '.join(installable)}")

        print()


def demo_2_context_aware_recommendation():
    """演示 2: 上下文感知推荐"""
    print_section("演示 2: 上下文感知推荐")

    test_queries = [
        "计算球体的重力异常",
        "地震波传播模拟",
        "对地震数据进行滤波处理",
        "可视化地震道集",
        "什么是NMO校正？",
    ]

    for query in test_queries:
        print(f"\n查询: \"{query}\"")
        recommendations = ContextAwareRecommender.recommend_skills_for_query(
            query, max_recommendations=3
        )

        if recommendations:
            print("推荐技能:")
            for i, rec in enumerate(recommendations, 1):
                skill = rec["skill"]
                score = rec["score"]
                reason = rec["reason"]
                stars = "⭐" * int(score * 5)
                print(f"  {i}. {skill.name} - {stars} ({score:.2f})")
                print(f"     原因: {reason}")
        else:
            print("  无推荐")


def demo_3_smart_tool_selection():
    """演示 3: 智能工具选择"""
    print_section("演示 3: 智能工具选择")

    selector = SmartToolSelector(
        max_tools=5,
        enable_dependency_check=True,
        enable_context_aware=True,
    )

    # 场景1: 根据查询选择工具
    query1 = "计算重力异常并可视化"
    print(f"\n场景 1: 根据查询选择工具")
    print(f"查询: \"{query1}\"")

    tools1 = selector.select_tools(query=query1)
    print(f"选择了 {len(tools1)} 个工具:")
    for tool in tools1:
        tool_name = getattr(tool, 'name', 'unknown')
        print(f"  • {tool_name}")

    # 场景2: 按类别筛选
    from react_agent.skills_system import SkillCategory

    print(f"\n场景 2: 按类别筛选（地震类）")
    tools2 = selector.select_tools(
        preferred_categories=[SkillCategory.SEISMIC]
    )
    print(f"选择了 {len(tools2)} 个地震类工具:")
    for tool in tools2:
        tool_name = getattr(tool, 'name', 'unknown')
        print(f"  • {tool_name}")


def demo_4_prepare_tools_for_agent():
    """演示 4: 为 Agent 准备工具"""
    print_section("演示 4: 为 Agent 准备工具")

    # 准备所有工具（带依赖检查）
    print("\n准备所有工具（自动过滤不满足依赖的）:")
    all_tools = prepare_tools_for_agent(
        include_all=True, check_dependencies=True
    )
    print(f"✅ 准备了 {len(all_tools)} 个可用工具")

    # 准备特定类别的工具
    from react_agent.skills_system import SkillCategory

    print("\n准备重力和可视化类工具:")
    filtered_tools = prepare_tools_for_agent(
        include_all=False,
        categories=[SkillCategory.GRAVITY, SkillCategory.VISUALIZATION],
        check_dependencies=True,
    )
    print(f"✅ 准备了 {len(filtered_tools)} 个工具:")
    for tool in filtered_tools:
        tool_name = getattr(tool, 'name', 'unknown')
        print(f"  • {tool_name}")


def demo_5_cli_commands():
    """演示 5: CLI 命令系统"""
    print_section("演示 5: CLI 命令系统")

    # 命令 1: 列出技能
    print("\n命令: /skills list")
    print("-" * 70)
    result = handle_skills_command(["skills", "list"])
    print(result[:500] + "..." if len(result) > 500 else result)

    # 命令 2: 搜索技能
    print("\n\n命令: /skills search 地震")
    print("-" * 70)
    result = handle_skills_command(["skills", "search", "地震"])
    print(result[:500] + "..." if len(result) > 500 else result)

    # 命令 3: 推荐技能
    print("\n\n命令: /skills recommend 计算重力异常")
    print("-" * 70)
    result = handle_skills_command(["skills", "recommend", "计算重力异常"])
    print(result[:500] + "..." if len(result) > 500 else result)

    # 命令 4: 查看技能详情
    print("\n\n命令: /skills info seismic_forward_modeling")
    print("-" * 70)
    result = handle_skills_command(["skills", "info", "seismic_forward_modeling"])
    print(result[:500] + "..." if len(result) > 500 else result)

    # 命令 5: 检查依赖
    print("\n\n命令: /skills check gravity_field_modeling")
    print("-" * 70)
    result = handle_skills_command(["skills", "check", "gravity_field_modeling"])
    print(result)


def demo_6_context_analysis():
    """演示 6: 对话上下文分析"""
    print_section("演示 6: 对话上下文分析")

    from langchain_core.messages import HumanMessage, AIMessage

    # 模拟对话历史
    conversation = [
        HumanMessage(content="我想计算地震波的传播时间"),
        AIMessage(content="好的，我可以帮您使用地震正演工具计算"),
        HumanMessage(content="还需要对道集进行NMO校正"),
        AIMessage(content="了解，我会使用NMO校正工具"),
        HumanMessage(content="最后可视化结果"),
    ]

    print("\n分析对话上下文:")
    context = ContextAwareRecommender.analyze_conversation_context(conversation)

    print(f"\n推断的类别:")
    for cat in context["inferred_categories"][:3]:
        print(f"  • {cat}")

    print(f"\n提到的技能:")
    if context["mentioned_skills"]:
        for skill_id in context["mentioned_skills"]:
            print(f"  • {skill_id}")
    else:
        print("  无")

    print(f"\n最近的主题词 (前10个):")
    for topic in context["recent_topics"][:10]:
        print(f"  • {topic}")


def demo_7_recommended_tools_for_query():
    """演示 7: 查询推荐工具"""
    print_section("演示 7: 根据查询推荐工具")

    queries = [
        ("地震数据处理流程", 5),
        ("快速查询地球物理知识", 3),
    ]

    for query, max_tools in queries:
        print(f"\n查询: \"{query}\" (最多 {max_tools} 个工具)")

        tools = get_recommended_tools_for_query(
            query, max_tools=max_tools, include_general=True
        )

        print(f"推荐了 {len(tools)} 个工具:")
        for tool in tools:
            tool_name = getattr(tool, 'name', 'unknown')
            print(f"  • {tool_name}")


def main():
    """主函数"""
    print("""
╔══════════════════════════════════════════════════════════════════╗
║           GeoWorld Phase 4 - Agent 智能化演示                   ║
║              Agent Intelligence & CLI Enhancement                ║
╚══════════════════════════════════════════════════════════════════╝
    """)

    # 初始化技能系统
    print("\n🚀 初始化技能系统...")
    from react_agent.tools_extended import ALL_GEOPHYSICS_TOOLS

    initialize_skills_system(ALL_GEOPHYSICS_TOOLS)

    # 运行所有演示
    try:
        demo_1_dependency_checking()
        demo_2_context_aware_recommendation()
        demo_3_smart_tool_selection()
        demo_4_prepare_tools_for_agent()
        demo_5_cli_commands()
        demo_6_context_analysis()
        demo_7_recommended_tools_for_query()

        print_section("✅ Phase 4 演示完成")

        print("\n关键成果:")
        print("  • 智能依赖检查 - 自动检测和提示缺失依赖")
        print("  • 上下文感知推荐 - 根据查询智能推荐技能")
        print("  • 智能工具选择 - 为 Agent 动态选择最佳工具")
        print("  • CLI 命令系统 - 8 个新命令管理技能")
        print("  • 对话上下文分析 - 从历史对话推断需求")

        print("\n下一步:")
        print("  1. 集成到 graph.py 使 Agent 使用智能选择")
        print("  2. 在 run_cli.py 中启用 /skills 命令")
        print("  3. Phase 5: 系统完善与生产就绪")
        print()

    except Exception as e:
        print(f"\n❌ 演示失败: {e}")
        import traceback

        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
