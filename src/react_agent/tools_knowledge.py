"""GeoWorld 知识库工具

将知识库封装为 LangChain Tool，让 LLM 可以主动查询专业知识。
"""

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field
from typing import Optional
import json

# 全局知识库实例（延迟初始化）
_kb_instance = None


def get_knowledge_base():
    """获取全局知识库实例"""
    global _kb_instance
    if _kb_instance is None:
        from react_agent.knowledge_base import setup_geoworld_knowledge_base
        _kb_instance = setup_geoworld_knowledge_base()
    return _kb_instance


class KnowledgeQueryInput(BaseModel):
    """知识库查询输入参数"""
    query: str = Field(
        description="查询的问题或主题，例如：'NMO校正原理'、'地震波传播理论'、'重力异常计算方法'"
    )
    domain: str = Field(
        description="地球物理领域：seismic(地震)、gravity(重力)、magnetic(磁法)、electromagnetic(电磁)、general(通用)",
        default="general"
    )
    knowledge_type: str = Field(
        description="知识类型：theory(理论)、algorithm(算法)、case_study(案例)、code_template(代码模板)、best_practice(最佳实践)",
        default="theory"
    )


async def query_geophysical_knowledge(
    query: str,
    domain: str = "general",
    knowledge_type: str = "theory"
) -> str:
    """
    查询地球物理专业知识库

    这个工具提供来自专业知识库的理论、方法、案例和代码模板。

    **适用场景**：
    1. 用户询问理论问题：
       - "什么是 NMO 校正？"
       - "地震波传播遵循什么原理？"
       - "如何理解重力异常？"

    2. 需要选择方法时：
       - "应该用哪种算法？"
       - "有什么计算方法？"
       - "最佳实践是什么？"

    3. 寻找案例参考：
       - "有类似的勘探案例吗？"
       - "实际应用效果如何？"

    4. 需要代码帮助：
       - "如何用 Python 实现？"
       - "有示例代码吗？"

    **不要用于**：
    - 直接的数值计算（应使用计算工具如 seismic_forward_modeling）
    - 数据处理操作（应使用 geophysical_data_processing）

    Args:
        query: 查询问题
        domain: 地球物理领域
        knowledge_type: 知识类型

    Returns:
        JSON格式的知识检索结果
    """
    try:
        kb = get_knowledge_base()

        # 构建查询上下文
        context = {
            'task_description': query,
            'method_type': domain,
            'user_experience_level': 3
        }

        # 执行知识检索
        knowledge_content = await kb.query_for_agent(query, context)

        # 格式化返回结果
        result = {
            "status": "success",
            "query": query,
            "domain": domain,
            "knowledge_type": knowledge_type,
            "knowledge_content": knowledge_content,
            "source": "GeoWorld Knowledge Base",
            "interpretation": f"从知识库检索到关于 '{query}' 的专业知识。建议仔细阅读理论基础和实施建议。"
        }

        return json.dumps(result, ensure_ascii=False, indent=2)

    except Exception as e:
        error_result = {
            "status": "error",
            "error_type": "knowledge_retrieval_error",
            "error_message": str(e),
            "query": query,
            "suggestions": [
                "尝试使用更具体的查询关键词",
                "检查领域 (domain) 和知识类型 (knowledge_type) 是否正确",
                "查阅专业文献或咨询领域专家",
                "使用不同的关键词重新查询"
            ]
        }
        return json.dumps(error_result, ensure_ascii=False, indent=2)


# 注册为 LangChain StructuredTool
KNOWLEDGE_TOOL = StructuredTool.from_function(
    func=query_geophysical_knowledge,
    name="query_geophysical_knowledge",
    description="""查询地球物理专业知识库，获取理论原理、计算方法、应用案例和代码模板。

⚠️ **这是纯知识查询工具，不执行任何计算或数据处理操作！**

**何时使用此工具**（询问概念、原理、知识）：
• 询问定义和概念："什么是..."、"如何理解..."、"...的定义"、"...是什么"
• 询问原理和理论："...的基本原理是什么"、"工作原理"、"为什么..."、"...原理"
• 询问"如何做"的方法和步骤："如何进行..."、"怎么做..."、"如何分析..."、"...的步骤"
• 询问计算公式："...是怎么计算的"、"计算公式"、"计算方法"（注意：询问公式本身，而非执行计算）
• 询问方法分类："...的常用方法有哪些"、"有哪些技术"、"分类"
• 询问特征和性质："...的特征"、"...的特点"、"性质"
• 需要选择方法："用哪种算法好？"、"有什么推荐方法？"
• 寻找实际案例："有没有类似案例？"、"实际效果如何？"
• 需要代码示例："如何实现？"、"有示例代码吗？"
• 询问最佳实践："应该注意什么？"、"常见问题是什么？"

**典型知识查询示例**：
• "布格重力异常是怎么计算的？" ✅ 使用此工具（询问公式）
• "重力勘探的基本原理是什么？" ✅ 使用此工具
• "地球物理数据处理的常用方法有哪些？" ✅ 使用此工具
• "层状介质的波场特征是什么？" ✅ 使用此工具
• "NMO校正的原理是什么？" ✅ 使用此工具
• "如何进行速度分析？" ✅ 使用此工具（询问方法步骤）
• "如何理解重力异常？" ✅ 使用此工具
• "怎么做NMO校正？" ✅ 使用此工具（询问步骤）
• "速度分析的流程是什么？" ✅ 使用此工具

**不要用于**（执行操作）：
• 执行实际的数值计算："计算一个重力场" ❌ 使用 gravity_field_modeling
• 执行数据处理："对数据做滤波" ❌ 使用 geophysical_data_processing
• 执行模拟："模拟地震道集" ❌ 使用 simulate_seismic_cmp_gather

此工具返回权威的专业知识，帮助理解地球物理概念和方法。""",
    args_schema=KnowledgeQueryInput,
    coroutine=query_geophysical_knowledge  # 支持异步调用
)


# 导出
__all__ = ['KNOWLEDGE_TOOL', 'query_geophysical_knowledge', 'get_knowledge_base']
