#!/usr/bin/env python3
"""技能注册表使用示例

演示如何使用 SkillRegistry 管理技能。
"""

import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from react_agent.skills_system import (
    SkillRegistry,
    SkillMetadata,
    SkillExample,
    SkillCategory,
    ComputationalCost,
    create_skill_metadata,
)


def demo_basic_registration():
    """演示基础注册"""
    print("=" * 70)
    print("示例 1: 基础技能注册")
    print("=" * 70)

    # 创建注册表
    registry = SkillRegistry()

    # 创建几个技能
    seismic_forward = create_skill_metadata(
        id="seismic_forward",
        name="地震正演",
        name_en="Seismic Forward",
        category=SkillCategory.SEISMIC,
        short_description="地震波形正演计算",
        detailed_description="基于射线理论的地震波形正演",
        use_cases=["速度模型验证", "教学演示"],
        examples=[{"description": "三层模型", "parameters": {"velocity": "2000,3000,4000"}}],
        dependencies=["numpy", "matplotlib"],
        difficulty_level=2,
        computational_cost=ComputationalCost.MEDIUM
    )

    gravity_anomaly = create_skill_metadata(
        id="gravity_anomaly",
        name="重力异常",
        name_en="Gravity Anomaly",
        category=SkillCategory.GRAVITY,
        short_description="计算重力异常",
        detailed_description="计算任意形体的重力异常响应",
        use_cases=["异常解释", "正演建模"],
        examples=[{"description": "球体模型", "parameters": {"depth": 100}}],
        dependencies=["numpy", "scipy"],
        difficulty_level=3
    )

    magnetic_inversion = create_skill_metadata(
        id="magnetic_inversion",
        name="磁法反演",
        name_en="Magnetic Inversion",
        category=SkillCategory.MAGNETIC,
        short_description="磁异常反演",
        detailed_description="从磁异常数据反演磁性体参数",
        use_cases=["磁性体定位", "参数估计"],
        examples=[{"description": "棱柱体反演", "parameters": {"method": "gradient"}}],
        dependencies=["numpy", "scipy"],
        difficulty_level=4,
        computational_cost=ComputationalCost.HIGH
    )

    # 注册技能
    registry.register(seismic_forward)
    registry.register(gravity_anomaly)
    registry.register(magnetic_inversion)

    print(f"✅ 已注册 {registry.count()} 个技能")
    print()

    return registry


def demo_query_operations(registry):
    """演示查询操作"""
    print("=" * 70)
    print("示例 2: 查询操作")
    print("=" * 70)

    # 1. 按类别查询
    print("\n📁 按类别查询:")
    seismic_skills = registry.get_by_category(SkillCategory.SEISMIC)
    print(f"  地震类技能: {len(seismic_skills)} 个")
    for skill in seismic_skills:
        print(f"    - {skill.name} ({skill.name_en})")

    # 2. 按难度过滤
    print("\n⭐ 按难度过滤 (难度 <= 3):")
    easy_skills = registry.filter(difficulty_level=2)
    for skill in easy_skills:
        print(f"    - {skill.name}: {skill.get_difficulty_stars()}")

    # 3. 文本搜索
    print("\n🔍 文本搜索 ('异常'):")
    results = registry.search("异常")
    for skill in results:
        print(f"    - {skill.name}: {skill.short_description}")

    # 4. 标签搜索
    print("\n🏷️  标签搜索 ('教学'):")
    tagged = registry.search_by_tags(["教学"])
    for skill in tagged:
        print(f"    - {skill.name}: {', '.join(skill.use_cases)}")

    print()


def demo_dependency_check(registry):
    """演示依赖检查"""
    print("=" * 70)
    print("示例 3: 依赖检查")
    print("=" * 70)

    print("\n📦 检查技能依赖:")
    for skill_id in ["seismic_forward", "gravity_anomaly", "magnetic_inversion"]:
        status = registry.check_availability(skill_id)
        skill = registry.get(skill_id)

        if status.available:
            print(f"  ✅ {skill.name} - 可用")
        else:
            print(f"  ❌ {skill.name} - 不可用")
            print(f"     缺少依赖: {', '.join(status.missing_deps)}")

    print("\n📋 所有缺失依赖:")
    missing = registry.get_missing_dependencies()
    if missing:
        for skill_id, deps in missing.items():
            skill = registry.get(skill_id)
            print(f"  • {skill.name}: {', '.join(deps)}")
    else:
        print("  ✅ 所有技能依赖均已满足")

    print()


def demo_recommendations(registry):
    """演示推荐系统"""
    print("=" * 70)
    print("示例 4: 智能推荐")
    print("=" * 70)

    # 1. 相关技能推荐
    print("\n🔗 相关技能推荐:")
    skill_id = "seismic_forward"
    related = registry.get_related(skill_id, max_results=3)
    skill = registry.get(skill_id)
    print(f"  '{skill.name}' 的相关技能:")
    for r in related:
        print(f"    - {r.name} ({r.category})")

    # 2. 任务推荐
    print("\n💡 为任务推荐技能:")
    task = "地震数据处理"
    recommendations = registry.recommend_for_task(
        task,
        max_difficulty=3,
        max_cost=ComputationalCost.MEDIUM,
        max_results=3
    )
    print(f"  任务: '{task}'")
    print(f"  条件: 难度≤3, 成本≤MEDIUM")
    print(f"  推荐:")
    for skill in recommendations:
        print(f"    - {skill.name} (难度:{skill.get_difficulty_stars()}, 成本:{skill.computational_cost})")

    print()


def demo_persistence(registry):
    """演示持久化"""
    print("=" * 70)
    print("示例 5: 持久化存储")
    print("=" * 70)

    # 保存
    import tempfile
    import os

    tmpdir = tempfile.mkdtemp()
    filepath = os.path.join(tmpdir, "skills_registry.json")

    print(f"\n💾 保存注册表到: {filepath}")
    registry.save(filepath)
    print(f"  ✅ 已保存 {registry.count()} 个技能")

    # 加载
    print(f"\n📂 从文件加载注册表:")
    new_registry = SkillRegistry.load(filepath)
    print(f"  ✅ 已加载 {new_registry.count()} 个技能")

    # 验证
    print(f"\n✓ 数据一致性检查:")
    for skill_id in ["seismic_forward", "gravity_anomaly", "magnetic_inversion"]:
        original = registry.get(skill_id)
        loaded = new_registry.get(skill_id)
        match = original.id == loaded.id and original.name == loaded.name
        print(f"  {'✅' if match else '❌'} {original.name}")

    # 清理
    os.remove(filepath)
    os.rmdir(tmpdir)

    print()


def demo_statistics(registry):
    """演示统计信息"""
    print("=" * 70)
    print("示例 6: 统计信息")
    print("=" * 70)

    # 获取统计
    stats = registry.get_statistics()

    print(f"\n📊 详细统计:")
    print(f"  总技能数: {stats.total_skills}")
    print(f"  可用: {stats.available_count} | 不可用: {stats.unavailable_count}")

    print(f"\n  按类别分布:")
    for category, count in stats.by_category.items():
        print(f"    • {category}: {count} 个")

    print(f"\n  按难度分布:")
    for level in sorted(stats.by_difficulty.keys()):
        count = stats.by_difficulty[level]
        stars = "⭐" * level
        print(f"    • {stars} (Level {level}): {count} 个")

    print(f"\n  按计算成本分布:")
    for cost, count in stats.by_cost.items():
        print(f"    • {cost}: {count} 个")

    print("\n" + "=" * 70)
    print("📋 注册表摘要:")
    print("=" * 70)
    registry.print_summary()


def demo_advanced_operations(registry):
    """演示高级操作"""
    print("\n" + "=" * 70)
    print("示例 7: 高级操作")
    print("=" * 70)

    # 1. 组合查询
    print("\n🔍 组合查询 (地震类 + 难度≤3):")
    results = registry.filter(
        category=SkillCategory.SEISMIC,
        difficulty_level=2
    )
    for skill in results:
        print(f"  • {skill.name}: {skill.short_description}")

    # 2. 动态注册和注销
    print("\n➕ 动态添加新技能:")
    new_skill = create_skill_metadata(
        id="data_visualization",
        name="数据可视化",
        name_en="Data Visualization",
        category=SkillCategory.VISUALIZATION,
        short_description="地球物理数据可视化",
        detailed_description="创建各类地球物理数据的图表",
        use_cases=["数据展示", "报告生成"],
        examples=[{"description": "剖面图", "parameters": {"type": "profile"}}],
        difficulty_level=1
    )
    registry.register(new_skill)
    print(f"  ✅ 新增 '{new_skill.name}'")
    print(f"  当前总数: {registry.count()} 个技能")

    print("\n➖ 注销技能:")
    registry.unregister("data_visualization")
    print(f"  ✅ 已注销 '{new_skill.name}'")
    print(f"  当前总数: {registry.count()} 个技能")

    print()


def main():
    """主函数"""
    print("""
╔══════════════════════════════════════════════════════════════════╗
║             GeoWorld 技能注册表使用示例                          ║
║                  Skill Registry Demo                             ║
╚══════════════════════════════════════════════════════════════════╝
    """)

    try:
        # 创建并填充注册表
        registry = demo_basic_registration()

        # 各种操作演示
        demo_query_operations(registry)
        demo_dependency_check(registry)
        demo_recommendations(registry)
        demo_persistence(registry)
        demo_statistics(registry)
        demo_advanced_operations(registry)

        print("=" * 70)
        print("✅ 所有示例运行成功！")
        print("=" * 70)
        print()
        print("下一步:")
        print("1. 查看 src/react_agent/skills_system/registry.py 了解完整 API")
        print("2. 查看 tests/unit_tests/test_skill_registry.py 了解使用模式")
        print("3. 开始为现有工具创建元数据并注册")
        print()

    except Exception as e:
        print(f"❌ 示例运行失败: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
