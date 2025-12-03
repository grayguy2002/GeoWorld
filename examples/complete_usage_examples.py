#!/usr/bin/env python3
"""GeoWorld V2 完整使用示例

这个文件展示了如何使用GeoWorld V2进行各种地球物理计算任务，
包括工具调用、知识库查询和Agent交互的完整工作流程。
"""

import asyncio
import json
from pathlib import Path
import sys

# 添加项目路径
v2_root = Path(__file__).parent.parent
sys.path.insert(0, str(v2_root / "src"))
sys.path.insert(0, str(v2_root))  # 添加v2根目录用于utils.py导入

from react_agent import graph, Context
from react_agent.tools_extended import (
    seismic_forward_modeling,
    gravity_field_modeling,
    geophysical_data_processing,
    ALL_GEOPHYSICS_TOOLS
)
from react_agent.knowledge_base import setup_geoworld_knowledge_base

# ============================================================================
# 示例1: 直接工具调用
# ============================================================================

def example_1_direct_tool_usage():
    """示例1: 直接使用地球物理工具"""
    print("=" * 60)
    print("示例1: 直接工具调用")
    print("=" * 60)

    # 1.1 地震正演模拟
    print("\\n1.1 地震正演模拟")
    print("-" * 30)

    seismic_result = seismic_forward_modeling(
        velocity_model="2000,3000,4000",  # 三层速度模型
        source_depth=1.0,                 # 震源深度1km
        offset_range="0,5,0.2",          # 炮检距0-5km，间隔0.2km
        dominant_frequency=25.0,          # 主频25Hz
        time_length=2.0                  # 记录长度2秒
    )

    result_dict = json.loads(seismic_result)
    if result_dict["status"] == "success":
        print(f"✅ 地震正演计算成功")
        print(f"   最大走时: {max(result_dict['results']['travel_times']):.3f} s")
        print(f"   可视化文件: {result_dict['visualization']}")
        print(f"   解释: {result_dict['interpretation'][:100]}...")
    else:
        print(f"❌ 计算失败: {result_dict['error_message']}")

    # 1.2 重力场建模
    print("\\n1.2 重力场建模")
    print("-" * 30)

    gravity_result = gravity_field_modeling(
        anomaly_body_type="sphere",       # 球体异常
        density_contrast=0.5,             # 密度差0.5 g/cm³
        body_depth=100.0,                # 埋深100m
        body_size="50",                  # 半径50m
        survey_line="-500,500,20"        # 测线-500到500m，间隔20m
    )

    result_dict = json.loads(gravity_result)
    if result_dict["status"] == "success":
        print(f"✅ 重力建模成功")
        print(f"   最大异常: {result_dict['results']['max_anomaly']:.3f} mGal")
        print(f"   异常幅度: {result_dict['results']['anomaly_amplitude']:.3f} mGal")
        print(f"   可视化文件: {result_dict['visualization']}")
    else:
        print(f"❌ 计算失败: {result_dict['error_message']}")

    # 1.3 数据处理
    print("\\n1.3 数据处理")
    print("-" * 30)

    processing_result = geophysical_data_processing(
        processing_type="filter",         # 滤波处理
        data_description="sine:10,1000",  # 10Hz正弦信号，1000个样点
        filter_params="lowpass:20"       # 低通滤波，截止频率20Hz
    )

    result_dict = json.loads(processing_result)
    if result_dict["status"] == "success":
        print(f"✅ 数据处理成功")
        print(f"   处理类型: {result_dict['processing_type']}")
        print(f"   处理效果: {result_dict['results']['processing_effectiveness']}")
        print(f"   可视化文件: {result_dict['visualization']}")
    else:
        print(f"❌ 处理失败: {result_dict['error_message']}")

# ============================================================================
# 示例2: 知识库查询
# ============================================================================

async def example_2_knowledge_base_usage():
    """示例2: 知识库查询和检索"""
    print("\\n" + "=" * 60)
    print("示例2: 知识库查询")
    print("=" * 60)

    # 初始化知识库
    knowledge_interface = setup_geoworld_knowledge_base()

    # 2.1 专业知识查询
    print("\\n2.1 专业知识查询")
    print("-" * 30)

    theory_query = await knowledge_interface.query_for_agent(
        "地震波传播理论",
        {'method_type': 'seismic', 'task_description': '地震正演建模'}
    )

    print(f"理论知识查询结果:")
    print(f"{theory_query[:300]}...")

    # 2.2 算法建议查询
    print("\\n2.2 算法建议查询")
    print("-" * 30)

    algorithm_query = await knowledge_interface.query_for_agent(
        "重力异常反演算法",
        {'method_type': 'gravity', 'task_description': '重力数据反演'}
    )

    print(f"算法建议查询结果:")
    print(f"{algorithm_query[:300]}...")

    # 2.3 案例研究查询
    print("\\n2.3 案例研究查询")
    print("-" * 30)

    case_query = await knowledge_interface.query_for_agent(
        "铁矿勘探案例",
        {'method_type': 'gravity', 'task_description': '矿产勘探'}
    )

    print(f"案例研究查询结果:")
    print(f"{case_query[:300]}...")

# ============================================================================
# 示例3: Agent智能对话
# ============================================================================

async def example_3_agent_conversation():
    """示例3: 与Agent进行智能对话"""
    print("\\n" + "=" * 60)
    print("示例3: Agent智能对话")
    print("=" * 60)

    context = Context(
        system_prompt="""你是一位专业的地球物理专家，具备深厚的理论基础和丰富的实践经验。
        在回答问题时，请：
        1. 基于物理原理进行分析
        2. 提供具体的计算建议
        3. 解释结果的地质意义
        4. 给出质量控制建议"""
    )

    # 3.1 地震勘探咨询
    print("\\n3.1 地震勘探咨询")
    print("-" * 30)

    seismic_question = """
    我需要进行地震勘探设计，目标是勘探深度2km的沉积层结构。
    已知地表为松散沉积物（速度约1800m/s），基岩速度约3500m/s。
    请建议合适的采集参数和数据处理流程。
    """

    result = await graph.ainvoke(
        {"messages": [("user", seismic_question)]},
        context=context
    )

    response = result["messages"][-1].content
    print(f"专家回答:\\n{response}")

    # 3.2 重力异常解释
    print("\\n\\n3.2 重力异常解释")
    print("-" * 30)

    gravity_question = """
    在重力测量中观测到一个椭圆形正异常，幅度约8mGal，
    长轴方向NE-SW，长轴约2km，短轴约1km。
    该区域地质背景为花岗岩基底上覆沉积岩。
    请分析可能的地质原因并建议进一步工作。
    """

    result = await graph.ainvoke(
        {"messages": [("user", gravity_question)]},
        context=context
    )

    response = result["messages"][-1].content
    print(f"专家回答:\\n{response}")

    # 3.3 计算任务执行
    print("\\n\\n3.3 计算任务执行")
    print("-" * 30)

    computation_request = """
    请帮我进行地震正演计算：
    - 三层速度模型：上层2000m/s（厚度500m），中层3000m/s（厚度800m），下层4500m/s
    - 震源深度：50m
    - 接收器：沿测线0-3km，间隔100m
    - 主频：40Hz

    计算完成后，请解释结果的物理意义。
    """

    result = await graph.ainvoke(
        {"messages": [("user", computation_request)]},
        context=context
    )

    response = result["messages"][-1].content
    print(f"Agent响应:\\n{response}")

# ============================================================================
# 示例4: 复杂工作流程
# ============================================================================

async def example_4_complex_workflow():
    """示例4: 复杂的地球物理勘探工作流程"""
    print("\\n" + "=" * 60)
    print("示例4: 复杂工作流程 - 综合地球物理勘探")
    print("=" * 60)

    context = Context()

    # 4.1 项目规划阶段
    print("\\n4.1 项目规划阶段")
    print("-" * 30)

    planning_request = """
    我需要设计一个综合地球物理勘探项目，目标是勘探一个可能的铜矿床。
    已知信息：
    - 研究区域：5km × 3km
    - 地质背景：火山岩区，有侵入岩体
    - 目标深度：200-800m
    - 预期矿体：黄铜矿化带，密度和磁化率较高

    请建议采用哪些地球物理方法，以及大致的工作量估算。
    """

    result = await graph.ainvoke(
        {"messages": [("user", planning_request)]},
        context=context
    )

    print(f"规划建议: {result['messages'][-1].content[:400]}...")

    # 4.2 重力勘探模拟
    print("\\n\\n4.2 重力勘探数值模拟")
    print("-" * 30)

    gravity_modeling_request = """
    基于上述项目，请进行重力异常模拟：
    - 假设矿体为棱柱体：长1000m，宽200m，厚100m
    - 埋深300m，密度差+0.8 g/cm³
    - 测线范围：-2000到2000m，间隔50m

    请计算重力异常并分析结果特征。
    """

    result = await graph.ainvoke(
        {"messages": result["messages"] + [("user", gravity_modeling_request)]},
        context=context
    )

    print(f"重力建模结果: {result['messages'][-1].content[:400]}...")

    # 4.3 数据处理建议
    print("\\n\\n4.3 数据处理和解释建议")
    print("-" * 30)

    processing_request = """
    对于获得的重力数据，请建议详细的数据处理流程，
    包括：
    1. 数据质量控制方法
    2. 各种改正计算
    3. 异常分离技术
    4. 反演方法选择
    5. 解释和验证策略
    """

    result = await graph.ainvoke(
        {"messages": result["messages"] + [("user", processing_request)]},
        context=context
    )

    print(f"处理建议: {result['messages'][-1].content[:400]}...")

    # 4.4 综合解释
    print("\\n\\n4.4 综合解释和建议")
    print("-" * 30)

    interpretation_request = """
    基于以上分析，请给出：
    1. 该勘探项目的可行性评估
    2. 主要技术风险和对策
    3. 下一步工作建议
    4. 预期成果和精度估计
    """

    result = await graph.ainvoke(
        {"messages": result["messages"] + [("user", interpretation_request)]},
        context=context
    )

    print(f"综合解释: {result['messages'][-1].content}")

# ============================================================================
# 示例5: 教学和培训场景
# ============================================================================

async def example_5_educational_scenario():
    """示例5: 教学和培训场景"""
    print("\\n" + "=" * 60)
    print("示例5: 教学培训场景")
    print("=" * 60)

    context = Context(
        system_prompt="""你是一位地球物理学教授，擅长用通俗易懂的方式解释复杂的概念。
        在教学时请：
        1. 由浅入深地解释概念
        2. 提供具体的数值例子
        3. 联系实际应用场景
        4. 设计练习题帮助理解"""
    )

    # 5.1 理论概念教学
    print("\\n5.1 理论概念教学")
    print("-" * 30)

    theory_question = """
    请为初学者解释"地震波"的概念，包括：
    - 什么是地震波？
    - 地震波的分类和特点
    - 地震波在地球内部的传播规律
    - 在勘探中的应用原理

    请用简单易懂的语言，最好有比喻或类比。
    """

    result = await graph.ainvoke(
        {"messages": [("user", theory_question)]},
        context=context
    )

    print(f"理论教学: {result['messages'][-1].content[:500]}...")

    # 5.2 计算练习
    print("\\n\\n5.2 实践计算练习")
    print("-" * 30)

    practice_request = """
    设计一个地震勘探的计算练习题：
    给出一个简单的二层地质模型，让学生计算反射波的走时。
    请包括：
    1. 题目条件设置
    2. 解题思路指导
    3. 具体计算过程
    4. 结果物理意义解释
    """

    result = await graph.ainvoke(
        {"messages": result["messages"] + [("user", practice_request)]},
        context=context
    )

    print(f"练习设计: {result['messages'][-1].content[:500]}...")

    # 5.3 软件操作指导
    print("\\n\\n5.3 软件使用指导")
    print("-" * 30)

    software_guidance = """
    一位学生问："如何使用Python进行地震数据的基础处理？"
    请提供：
    1. 必要的软件包介绍
    2. 基本代码框架
    3. 常见问题和解决方案
    4. 进一步学习资源推荐
    """

    result = await graph.ainvoke(
        {"messages": result["messages"] + [("user", software_guidance)]},
        context=context
    )

    print(f"软件指导: {result['messages'][-1].content[:500]}...")

# ============================================================================
# 主程序
# ============================================================================

async def main():
    """运行所有示例"""
    print("GeoWorld V2 完整使用示例")
    print("这些示例展示了系统的各种功能和应用场景\\n")

    # 运行示例1: 直接工具调用
    example_1_direct_tool_usage()

    # 运行示例2: 知识库查询
    await example_2_knowledge_base_usage()

    # 运行示例3: Agent对话
    await example_3_agent_conversation()

    # 运行示例4: 复杂工作流程
    await example_4_complex_workflow()

    # 运行示例5: 教学培训
    await example_5_educational_scenario()

    print("\\n" + "=" * 60)
    print("所有示例运行完成！")
    print("=" * 60)
    print("""
接下来你可以：
1. 查看生成的图像文件（在临时目录中）
2. 运行 python run_cli.py 进入交互模式
3. 使用专业命令如 /geo-compute, /geo-knowledge
4. 浏览知识库内容和工具文档
""")

def quick_demo():
    """快速演示模式 - 仅运行核心功能"""
    print("GeoWorld V2 快速演示\\n")

    try:
        # 快速工具测试
        print("🔧 测试地震正演工具...")
        result = seismic_forward_modeling(
            velocity_model="2000,3000",
            offset_range="0,3,0.5"
        )
        status = json.loads(result)["status"]
        print(f"   结果: {'✅ 成功' if status == 'success' else '❌ 失败'}")
    except Exception as e:
        print(f"   ❌ 失败: {e}")

    try:
        print("\\n🔧 测试重力建模工具...")
        result = gravity_field_modeling(
            anomaly_body_type="sphere",
            survey_line="-200,200,50"
        )
        status = json.loads(result)["status"]
        print(f"   结果: {'✅ 成功' if status == 'success' else '❌ 失败'}")
    except Exception as e:
        print(f"   ❌ 失败: {e}")

    try:
        print("\\n🔧 测试数据处理工具...")
        result = geophysical_data_processing(
            processing_type="normalize",
            data_description="random:100"
        )
        status = json.loads(result)["status"]
        print(f"   结果: {'✅ 成功' if status == 'success' else '❌ 失败'}")
    except Exception as e:
        print(f"   ❌ 失败: {e}")

    print("\\n✅ 快速演示完成！")

def test_imports_only():
    """仅测试导入功能"""
    print("GeoWorld V2 导入测试\\n")

    try:
        from react_agent.tools_extended import seismic_forward_modeling
        print("✅ 工具库导入成功")
    except Exception as e:
        print(f"❌ 工具库导入失败: {e}")
        return

    try:
        import utils
        print("✅ utils模块导入成功")
    except Exception as e:
        print(f"❌ utils模块导入失败: {e}")

    try:
        from react_agent import Context
        print("✅ Context导入成功")
    except Exception as e:
        print(f"❌ Context导入失败: {e}")

    print("\\n导入测试完成！")

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        # 快速演示模式
        quick_demo()
    elif len(sys.argv) > 1 and sys.argv[1] == "--test-imports":
        # 仅测试导入
        test_imports_only()
    else:
        # 完整示例模式
        try:
            asyncio.run(main())
        except Exception as e:
            print(f"完整示例运行失败: {e}")
            print("建议先运行: python complete_usage_examples.py --test-imports")