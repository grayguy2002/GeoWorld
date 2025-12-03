"""地震正演工作流演示脚本

演示 Phase 9.1-9.3 的完整功能：
- 参数验证
- 依赖检查
- 工具执行
- 工具链推荐

用法:
    python3 examples/demo_seismic_forward_workflow.py
"""

import json
import sys
from pathlib import Path

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from react_agent.tools_extended import ALL_GEOPHYSICS_TOOLS
from react_agent.skills_system.integration import (
    GLOBAL_SKILLS_REGISTRY,
    initialize_skills_system,
)
from react_agent.skills_system.parameter_validator import ParameterValidator
from react_agent.skills_system.dependency_checker import DependencyChecker


def print_header(title: str):
    """打印标题"""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


def print_section(title: str):
    """打印小节标题"""
    print(f"\n{'─' * 80}")
    print(f"📋 {title}")
    print("─" * 80)


def main():
    """主函数"""
    print_header("🌍 GeoWorld - 地震正演工作流演示")

    # ========================================================================
    # 初始化
    # ========================================================================
    print_section("步骤 1: 初始化技能系统")

    initialize_skills_system(ALL_GEOPHYSICS_TOOLS)
    validator = ParameterValidator()
    checker = DependencyChecker(GLOBAL_SKILLS_REGISTRY)
    execution_history = []

    print(f"✅ 已注册 {GLOBAL_SKILLS_REGISTRY.count()} 个技能")
    print(f"✅ 参数验证器已就绪")
    print(f"✅ 依赖检查器已就绪")

    # ========================================================================
    # 第一个工具: velocity_model_builder
    # ========================================================================
    print_section("步骤 2: 构建速度模型")

    skill_1 = GLOBAL_SKILLS_REGISTRY.get("velocity_model_builder")
    print(f"\n🔧 工具: {skill_1.name} ({skill_1.id})")
    print(f"   分类: {skill_1.category}")
    print(f"   描述: {skill_1.description}")

    # 准备参数
    params_1 = {
        "layer_velocities": [2000, 3000, 4000],
        "layer_thicknesses": [500, 800, 1000],
        "model_type": "constant"
    }
    print(f"\n📝 输入参数:")
    print(f"   - 层速度: {params_1['layer_velocities']} m/s")
    print(f"   - 层厚度: {params_1['layer_thicknesses']} m")
    print(f"   - 模型类型: {params_1['model_type']}")

    # 参数验证
    print(f"\n🔍 参数验证:")
    validation_result = validator.validate(skill_1, params_1)
    print(f"   {validation_result.message}")

    if not validation_result.is_valid:
        print("   ❌ 参数验证失败，无法继续")
        return

    # 依赖检查
    print(f"\n🔗 依赖检查:")
    dep_result = checker.check_dependencies(skill_1, execution_history)
    for line in dep_result.message.split('\n'):
        print(f"   {line}")

    if not dep_result.is_satisfied:
        print("   ❌ 依赖检查失败，无法继续")
        return

    # 执行工具
    print(f"\n⚙️  执行工具...")
    result_str_1 = GLOBAL_SKILLS_REGISTRY.execute("velocity_model_builder", params_1)
    result_1 = json.loads(result_str_1)

    print(f"\n📊 执行结果:")
    if result_1["status"] == "success":
        print(f"   ✅ 状态: {result_1['status']}")
        print(f"   📈 层数: {result_1['results']['num_layers']}")
        print(f"   📏 总深度: {result_1['results']['total_depth']} m")
        print(f"   🎯 速度范围: {result_1['results']['velocity_range'][0]:.0f} - {result_1['results']['velocity_range'][1]:.0f} m/s")

        # 记录执行历史
        execution_history.append("velocity_model_builder")
        velocity_model_result = result_1["results"]
    else:
        print(f"   ❌ 执行失败: {result_1.get('error', 'Unknown error')}")
        return

    # ========================================================================
    # 工具链推荐
    # ========================================================================
    print_section("步骤 3: 推荐下一步工具")

    recommendations = checker.recommend_next_tools(
        "velocity_model_builder",
        execution_history
    )

    print(f"\n💡 推荐系统:")
    print(f"   当前已执行: {execution_history}")
    print(f"   推荐下一步工具:")
    for tool_id in recommendations.next_tools:
        reason = recommendations.reasons.get(tool_id, "")
        skill = GLOBAL_SKILLS_REGISTRY.get(tool_id)
        print(f"     ├─ {skill.name} ({tool_id})")
        print(f"     │  理由: {reason}")

    if not recommendations.next_tools:
        print("     └─ 暂无推荐")
        return

    # ========================================================================
    # 第二个工具: seismic_forward_1d
    # ========================================================================
    print_section("步骤 4: 执行一维地震正演")

    skill_2 = GLOBAL_SKILLS_REGISTRY.get("seismic_forward_1d")
    print(f"\n🔧 工具: {skill_2.name} ({skill_2.id})")
    print(f"   分类: {skill_2.category}")
    print(f"   描述: {skill_2.description}")

    # 准备参数
    params_2 = {
        "velocity_model_json": json.dumps(velocity_model_result),
        "source_frequency": 30.0,
        "receiver_offsets": [0, 500, 1000, 1500, 2000],
        "time_length": 2.0,
        "dt": 0.002
    }
    print(f"\n📝 输入参数:")
    print(f"   - 速度模型: {velocity_model_result['num_layers']} 层")
    print(f"   - 震源频率: {params_2['source_frequency']} Hz")
    print(f"   - 炮检距: {params_2['receiver_offsets']} m")
    print(f"   - 记录长度: {params_2['time_length']} s")
    print(f"   - 采样间隔: {params_2['dt']} s")

    # 参数验证
    print(f"\n🔍 参数验证:")
    validation_result = validator.validate(skill_2, params_2)
    print(f"   {validation_result.message}")

    if not validation_result.is_valid:
        print("   ❌ 参数验证失败，无法继续")
        return

    # 依赖检查
    print(f"\n🔗 依赖检查:")
    dep_result = checker.check_dependencies(skill_2, execution_history)
    for line in dep_result.message.split('\n'):
        print(f"   {line}")

    if not dep_result.is_satisfied:
        print("   ❌ 依赖检查失败，无法继续")
        return

    # 执行工具
    print(f"\n⚙️  执行工具...")
    result_str_2 = GLOBAL_SKILLS_REGISTRY.execute("seismic_forward_1d", params_2)
    result_2 = json.loads(result_str_2)

    print(f"\n📊 执行结果:")
    if result_2["status"] == "success":
        print(f"   ✅ 状态: {result_2['status']}")
        print(f"   📈 接收器数量: {result_2['results']['n_receivers']}")
        print(f"   📏 时间采样点: {result_2['results']['n_samples']}")
        print(f"   🎯 记录长度: {result_2['results']['duration']:.3f} s")
        print(f"   📊 最大振幅: {result_2['results']['max_amplitude']:.4f}")

        execution_history.append("seismic_forward_1d")
    else:
        print(f"   ❌ 执行失败: {result_2.get('error', 'Unknown error')}")
        return

    # ========================================================================
    # 执行顺序验证
    # ========================================================================
    print_section("步骤 5: 验证执行顺序")

    order = checker.find_execution_order("seismic_forward_1d")

    print(f"\n📋 执行顺序分析:")
    print(f"   正确的执行顺序: {' → '.join(order)}")
    print(f"   实际执行历史: {' → '.join(execution_history)}")

    if order == execution_history:
        print(f"   ✅ 执行顺序正确")
    else:
        print(f"   ⚠️  执行顺序不一致")

    # ========================================================================
    # 总结
    # ========================================================================
    print_header("✅ 工作流完成")

    print("\n📊 执行统计:")
    print(f"   - 已执行工具数: {len(execution_history)}")
    print(f"   - 工具链: {' → '.join(execution_history)}")

    print("\n🎯 系统功能演示:")
    print("   ✅ 参数验证（assumptions/limitations检查）")
    print("   ✅ 依赖检查（Python包 + 工具依赖）")
    print("   ✅ 工具执行（完整的工作流）")
    print("   ✅ 工具链推荐（智能推荐下一步）")
    print("   ✅ 执行顺序验证（拓扑排序）")

    print("\n" + "=" * 80)
    print("  感谢使用 GeoWorld 地震正演工作流系统！")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断")
    except Exception as e:
        print(f"\n\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
