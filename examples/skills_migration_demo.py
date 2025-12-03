#!/usr/bin/env python3
"""技能系统迁移演示

演示如何将现有工具迁移到技能系统，以及如何使用新的技能API。
"""

import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from react_agent.skills_system import (
    initialize_skills_system,
    get_all_skills,
    get_all_tools_for_agent,
    execute_skill_by_id,
    get_skill_info,
    list_all_skills,
    print_skills_summary,
    GLOBAL_SKILLS_REGISTRY,
)

def demo_initialization():
    """演示初始化技能系统"""
    print("\n" + "=" * 70)
    print("示例 1: 初始化技能系统")
    print("=" * 70)

    # 导入现有工具
    from react_agent.tools_extended import ALL_GEOPHYSICS_TOOLS

    # 初始化技能系统（自动迁移所有工具）
    initialize_skills_system(ALL_GEOPHYSICS_TOOLS)


def demo_list_skills():
    """演示列出所有技能"""
    print("\n" + "=" * 70)
    print("示例 2: 列出所有已注册技能")
    print("=" * 70)

    skills_list = list_all_skills()
    print(f"\n已注册 {len(skills_list)} 个技能:\n")

    for i, skill_info in enumerate(skills_list, 1):
        print(f"{i}. {skill_info['name']} ({skill_info['id']})")
        print(f"   类别: {skill_info['category']}")
        print(f"   描述: {skill_info['description']}")
        print()


def demo_skill_details():
    """演示查看技能详细信息"""
    print("\n" + "=" * 70)
    print("示例 3: 查看技能详细信息")
    print("=" * 70)

    # 查看地震正演技能的详细信息
    skill_id = "seismic_forward_modeling"
    info = get_skill_info(skill_id)

    print(f"\n技能详情: {skill_id}\n")
    print(f"名称: {info['name']} ({info['name_en']})")
    print(f"类别: {info['category']}")
    print(f"描述: {info['description']}")
    print(f"难度: {info['difficulty']}")
    print(f"计算成本: {info['cost']}")
    print(f"依赖: {', '.join(info['dependencies']) if info['dependencies'] else '无'}")
    print(f"\n应用场景:")
    for use_case in info['use_cases']:
        print(f"  • {use_case}")


def demo_backward_compatibility():
    """演示向后兼容性"""
    print("\n" + "=" * 70)
    print("示例 4: 向后兼容性 - 获取LangChain工具")
    print("=" * 70)

    # 获取所有工具（用于现有Agent系统）
    tools = get_all_tools_for_agent()

    print(f"\n✅ 可以继续使用 {len(tools)} 个 LangChain 工具")
    print("\n前3个工具:")
    for i, tool in enumerate(tools[:3], 1):
        tool_name = getattr(tool, 'name', 'unknown')
        tool_desc = getattr(tool, 'description', '无描述')
        print(f"\n{i}. {tool_name}")
        print(f"   {tool_desc[:100]}...")


def demo_skill_execution():
    """演示技能执行"""
    print("\n" + "=" * 70)
    print("示例 5: 执行技能")
    print("=" * 70)

    # 执行重力场正演计算
    skill_id = "gravity_field_modeling"
    parameters = {
        "anomaly_body_type": "sphere",
        "density_contrast": 0.5,
        "body_depth": 100.0,
        "body_size": "50",
        "survey_line": "-500,500,50"
    }

    print(f"\n执行技能: {skill_id}")
    print(f"参数: {parameters}\n")

    try:
        result = execute_skill_by_id(skill_id, parameters)
        print(f"✅ 执行成功!")
        print(f"结果类型: {type(result)}")
        print(f"结果长度: {len(str(result))} 字符")

        # 解析JSON结果
        import json
        result_data = json.loads(result)
        print(f"\n计算状态: {result_data['status']}")
        print(f"异常最大值: {result_data['results']['max_anomaly']:.4f} mGal")
        print(f"异常幅度: {result_data['results']['anomaly_amplitude']:.4f} mGal")
        print(f"可视化图像: {result_data['visualization']}")

    except Exception as e:
        print(f"❌ 执行失败: {e}")


def demo_registry_summary():
    """演示注册表摘要"""
    print("\n" + "=" * 70)
    print("示例 6: 打印技能注册表摘要")
    print("=" * 70)

    print_skills_summary()


def demo_comparison():
    """演示旧方式vs新方式"""
    print("\n" + "=" * 70)
    print("示例 7: 旧方式 vs 新方式对比")
    print("=" * 70)

    print("\n【旧方式】- 直接使用工具:")
    print("""
    from react_agent.tools_extended import ALL_GEOPHYSICS_TOOLS

    # 找到工具（需要遍历）
    for tool in ALL_GEOPHYSICS_TOOLS:
        if tool.name == "seismic_forward_modeling":
            result = tool.invoke(parameters)
            break
    """)

    print("\n【新方式】- 使用技能系统:")
    print("""
    from react_agent.skills_system import execute_skill_by_id, get_skill_info

    # 查看技能信息
    info = get_skill_info("seismic_forward_modeling")

    # 直接执行
    result = execute_skill_by_id("seismic_forward_modeling", parameters)
    """)

    print("\n✨ 新方式的优势:")
    print("  • 统一的技能ID访问")
    print("  • 丰富的元数据（难度、成本、依赖等）")
    print("  • 智能推荐和搜索")
    print("  • 依赖检查")
    print("  • 更好的组织和管理")


def main():
    """主函数"""
    print("""
╔══════════════════════════════════════════════════════════════════╗
║          GeoWorld Phase 3 - 技能系统迁移演示                     ║
║           Skills System Migration Demo                           ║
╚══════════════════════════════════════════════════════════════════╝
    """)

    try:
        # 运行所有演示
        demo_initialization()
        demo_list_skills()
        demo_skill_details()
        demo_backward_compatibility()
        demo_skill_execution()
        demo_registry_summary()
        demo_comparison()

        print("\n" + "=" * 70)
        print("✅ 所有演示完成!")
        print("=" * 70)
        print("\n关键成果:")
        print("  • 8个工具成功迁移为技能")
        print("  • 保持100%向后兼容")
        print("  • 提供丰富的元数据")
        print("  • 统一的执行接口")
        print("\n下一步:")
        print("  1. Phase 4: 实现MCP服务器")
        print("  2. 让Claude自动发现和使用这些技能")
        print("  3. 实现智能技能推荐")
        print()

    except Exception as e:
        print(f"\n❌ 演示失败: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
