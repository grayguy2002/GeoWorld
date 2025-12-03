#!/usr/bin/env python3
"""技能元数据系统使用示例

演示如何创建和使用技能元数据。
"""

import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from react_agent.skills_system import (
    SkillMetadata,
    SkillExample,
    SkillCategory,
    ComputationalCost,
    create_skill_metadata,
)


def demo_basic_creation():
    """演示基本创建"""
    print("=" * 60)
    print("示例 1: 基本技能元数据创建")
    print("=" * 60)

    metadata = SkillMetadata(
        id="demo_skill",
        name="演示技能",
        name_en="Demo Skill",
        category=SkillCategory.SEISMIC,
        short_description="这是一个演示技能",
        detailed_description="详细说明演示技能的功能和用途。",
        use_cases=["演示场景1", "演示场景2"],
        examples=[
            SkillExample(
                description="基础示例",
                parameters={"param1": "value1"}
            )
        ]
    )

    print(f"技能 ID: {metadata.id}")
    print(f"技能名称: {metadata.name} ({metadata.name_en})")
    print(f"类别: {metadata.category}")
    print(f"难度: {metadata.get_difficulty_stars()}")
    print(f"MCP 名称: {metadata.get_mcp_name()}")
    print()


def demo_complete_creation():
    """演示完整创建"""
    print("=" * 60)
    print("示例 2: 完整技能元数据创建")
    print("=" * 60)

    metadata = create_skill_metadata(
        id="seismic_forward_demo",
        name="地震正演演示",
        name_en="Seismic Forward Demo",
        category=SkillCategory.SEISMIC,
        short_description="演示地震波形正演计算",
        detailed_description="""
        这个演示展示了如何创建完整的技能元数据，包括:
        - 物理原理
        - 数学表达
        - 应用场景
        - 使用示例
        """,
        use_cases=[
            "速度模型验证",
            "教学演示",
            "参数测试"
        ],
        examples=[
            {
                "description": "简单三层模型",
                "parameters": {
                    "velocity_model": "2000,3000,4000",
                    "source_depth": 1.0
                },
                "expected_output": "合成地震记录",
                "use_case": "教学"
            }
        ],
        # 可选字段
        physical_basis=["射线理论", "双曲线时距"],
        mathematical_formulation="t(x) = sqrt(t0^2 + x^2/v^2)",
        dependencies=["numpy", "matplotlib"],
        computational_cost=ComputationalCost.MEDIUM,
        difficulty_level=2,
        assumptions=["水平层状", "小炮检距"],
        limitations=["不适用复杂构造"],
        references=["Yilmaz, O. (2001). Seismic Data Analysis."]
    )

    print(f"✅ 创建成功: {metadata.name}")
    print(f"   物理基础: {', '.join(metadata.physical_basis or [])}")
    print(f"   数学公式: {metadata.mathematical_formulation}")
    print(f"   依赖包: {', '.join(metadata.dependencies)}")
    print(f"   计算成本: {metadata.computational_cost}")
    print()


def demo_validation():
    """演示完整性验证"""
    print("=" * 60)
    print("示例 3: 完整性验证")
    print("=" * 60)

    # 创建一个最小化元数据
    minimal = SkillMetadata(
        id="minimal_skill",
        name="最小化技能",
        name_en="Minimal Skill",
        category=SkillCategory.GENERAL,
        short_description="测试",
        detailed_description="测试",
        use_cases=["测试"],
        examples=[SkillExample(description="测试", parameters={})]
    )

    issues = minimal.validate_completeness()
    print(f"最小化元数据的改进建议 ({len(issues)} 项):")
    for i, issue in enumerate(issues, 1):
        print(f"  {i}. {issue}")
    print()

    # 创建一个完整元数据
    complete = create_skill_metadata(
        id="complete_skill",
        name="完整技能",
        name_en="Complete Skill",
        category=SkillCategory.SEISMIC,
        short_description="完整示例",
        detailed_description="包含所有推荐字段",
        use_cases=["场景1", "场景2"],
        examples=[
            {"description": "示例1", "parameters": {}},
            {"description": "示例2", "parameters": {}}
        ],
        physical_basis=["原理1"],
        mathematical_formulation="公式",
        assumptions=["假设1"],
        limitations=["限制1"],
        references=["参考1"]
    )

    issues = complete.validate_completeness()
    print(f"完整元数据的改进建议 ({len(issues)} 项):")
    if issues:
        for issue in issues:
            print(f"  - {issue}")
    else:
        print("  无建议，元数据已完整！✅")
    print()


def demo_serialization():
    """演示序列化"""
    print("=" * 60)
    print("示例 4: JSON 序列化")
    print("=" * 60)

    metadata = SkillMetadata(
        id="json_demo",
        name="JSON 演示",
        name_en="JSON Demo",
        category=SkillCategory.DATA_PROCESSING,
        short_description="演示 JSON 序列化",
        detailed_description="测试序列化功能",
        use_cases=["测试"],
        examples=[SkillExample(description="测试", parameters={"test": "值"})]
    )

    # 转换为 JSON
    json_str = metadata.to_json(indent=2)
    print("JSON 输出 (前 500 字符):")
    print(json_str[:500])
    print("...")
    print()

    # 从 JSON 恢复
    restored = SkillMetadata.model_validate_json(json_str)
    print(f"✅ 从 JSON 恢复成功: {restored.name}")
    print(f"   数据一致性: {'✅ 通过' if restored.id == metadata.id else '❌ 失败'}")
    print()


def demo_unicode_support():
    """演示 Unicode 支持"""
    print("=" * 60)
    print("示例 5: Unicode 和特殊字符支持")
    print("=" * 60)

    metadata = SkillMetadata(
        id="unicode_demo",
        name="地震波形正演 🌊",
        name_en="Seismic Forward 🔬",
        category=SkillCategory.SEISMIC,
        short_description="支持中文、emoji 和数学符号: α β γ Δ",
        detailed_description="数学符号测试: ∑ ∫ √ ∞ ≈ ≠",
        use_cases=["场景 ①", "场景 ②"],
        examples=[
            SkillExample(
                description="示例 🎯",
                parameters={"参数": "值", "velocity": "速度"}
            )
        ],
        mathematical_formulation="t(x) = √(t₀² + x²/v²)"
    )

    print(f"名称: {metadata.name}")
    print(f"简介: {metadata.short_description}")
    print(f"公式: {metadata.mathematical_formulation}")
    print(f"场景: {', '.join(metadata.use_cases)}")
    print()

    # 验证可以正常序列化
    json_str = metadata.to_json()
    print("✅ Unicode 内容可以正常序列化为 JSON")
    print()


def main():
    """主函数"""
    print("""
╔══════════════════════════════════════════════════════════╗
║       GeoWorld 技能元数据系统使用示例                    ║
╚══════════════════════════════════════════════════════════╝
    """)

    try:
        demo_basic_creation()
        demo_complete_creation()
        demo_validation()
        demo_serialization()
        demo_unicode_support()

        print("=" * 60)
        print("✅ 所有示例运行成功！")
        print("=" * 60)
        print()
        print("下一步:")
        print("1. 查看 src/react_agent/skills_system/metadata.py 了解完整 API")
        print("2. 查看 tests/unit_tests/test_skill_metadata.py 了解使用模式")
        print("3. 开始为现有工具创建元数据")
        print()

    except Exception as e:
        print(f"❌ 示例运行失败: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
