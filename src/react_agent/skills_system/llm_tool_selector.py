"""
LLM-based Tool Selection Module

使用 LLM 直接进行工具选择，替代传统的关键词匹配和嵌入向量检索。
采用结构化输出确保可靠性。
"""

import asyncio
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage, SystemMessage

from .wrapper import SkillWrapper
from ..utils import get_llm


# ============================================================================
# 精简版工具描述（用于减少工具选择阶段的 token 消耗）
# 每个描述控制在 50-80 字符，只保留核心功能
#
# ⚠️ 重要：此列表必须与 tools_extended.py 中 ALL_GEOPHYSICS_TOOLS 完全一致！
# 更新日期: 2024-11-28 (v8.1.2)
# ============================================================================

COMPACT_TOOL_DESCRIPTIONS = {
    # === 1. 知识查询 ===
    "query_geophysical_knowledge": "查询地球物理理论、原理、公式、方法知识（不执行计算）",

    # === 2-4. 地震工具 - NMO 工作流 ===
    "simulate_seismic_cmp_gather": "生成合成CMP道集数据（用于NMO校正测试）",
    "apply_nmo_correction": "对CMP道集执行NMO动校正",
    "visualize_seismic_gather": "可视化地震道集（原始/校正后对比）",

    # === 5-6. 地震工具 - 正演模拟（Phase 9 规范工具）===
    "velocity_model_builder": "构建层状速度模型（返回results字段供后续工具使用）",
    "seismic_forward_1d": "一维地震正演（反射系数+褶积，需先构建速度模型）",

    # === 7. 网络搜索 ===
    "search": "网络搜索（当前事件、最新信息）",

    # === 8-9. 模型构建（MODEL_BUILDER_TOOLS）===
    "density_model_builder": "从速度模型构建密度模型（Gardner关系，返回results字段）",
    "velocity_model_loader": "从文件加载速度模型（支持JSON/NPY格式）",

    # === 10-11. 波场分析（WAVEFIELD_ANALYSIS_TOOLS）===
    "seismic_trace_analyzer": "分析地震道特征（振幅、频率、相位、能量）",
    "wavefield_snapshot_analyzer": "分析波场快照（时间切片、空间分布）",

    # === 12-13. 质量控制（QUALITY_CONTROL_TOOLS）===
    "model_quality_checker": "检查速度/密度模型物理合理性（⚠️直接传递results字段，勿转换格式）",
    "simulation_quality_validator": "验证正演模拟结果质量（信噪比、频谱）",

    # === 14-15. 可视化（VISUALIZATION_TOOLS）===
    "velocity_model_plotter": "可视化速度/密度模型（⚠️直接传递builder的results字段，勿添加nx/nz）",
    "seismogram_plotter": "绘制地震记录波形图（⚠️直接传递seismic_forward_1d的results字段）",

    # === 16-18. 扩展工具（EXTENDED_TOOLS）===
    "seismic_forward_modeling": "层状介质地震波正演模拟（射线理论，简化版）",
    "gravity_field_modeling": "计算球体/柱体/棱柱体重力异常",
    "geophysical_data_processing": "通用信号处理（滤波、归一化、去趋势）",
}

# 工具名称验证（开发时使用）
_EXPECTED_TOOL_COUNT = 18  # 预期工具数量


class ToolRecommendation(BaseModel):
    """单个工具推荐"""
    tool_id: str = Field(description="工具的唯一标识符（tool.name）")
    relevance: float = Field(description="相关性分数 (0.0-1.0)", ge=0.0, le=1.0)
    reason: str = Field(description="推荐该工具的简短理由")


class ToolSelectionResult(BaseModel):
    """工具选择结果的结构化输出"""
    recommended_tools: List[ToolRecommendation] = Field(
        description="推荐的工具列表，按相关性从高到低排序"
    )
    query_intent: str = Field(
        description="用户查询的意图摘要（如：地震数据模拟、重力场计算、知识查询等）"
    )
    confidence: float = Field(
        description="推荐的置信度 (0.0-1.0)",
        ge=0.0,
        le=1.0
    )


class LLMToolSelector:
    """
    基于 LLM 的工具选择器

    使用大语言模型的语义理解能力直接选择最相关的工具，
    无需维护关键词字典或嵌入向量索引。
    """

    def __init__(
        self,
        model: str = "gpt-4o-mini",
        temperature: float = 0.0,
    ):
        """
        初始化 LLM 工具选择器

        Args:
            model: 使用的 LLM 模型名称
            temperature: LLM 温度参数（0.0 表示确定性输出）
        """
        self.model_name = model
        self.llm = get_llm(model=model, temperature=temperature)

        # 检测是否为 DeepSeek 模型（不支持 OpenAI structured output API）
        self.is_deepseek = 'deepseek' in model.lower()

        # 对于非 DeepSeek 模型，使用 structured output
        if not self.is_deepseek:
            self.structured_llm = self.llm.with_structured_output(ToolSelectionResult)
        else:
            # DeepSeek 模型使用 JSON mode
            self.structured_llm = None

    def _format_tools_catalog(self, skills: List[SkillWrapper], compact: bool = True) -> str:
        """
        格式化工具目录为 LLM 可读的文本

        Args:
            skills: 可用的技能列表
            compact: 是否使用精简描述（默认True，减少token消耗）

        Returns:
            格式化的工具目录字符串
        """
        catalog_lines = []
        for skill in skills:
            tool = skill.tool
            tool_name = tool.name

            # 获取描述：优先使用精简版，否则截取完整描述的前80字符
            if compact and tool_name in COMPACT_TOOL_DESCRIPTIONS:
                description = COMPACT_TOOL_DESCRIPTIONS[tool_name]
            elif compact:
                # 对于未定义精简描述的工具，截取前80字符
                full_desc = tool.description or ""
                # 取第一行或前80字符
                first_line = full_desc.split('\n')[0].strip()
                description = first_line[:80] + "..." if len(first_line) > 80 else first_line
            else:
                description = tool.description

            # 安全获取 category 字符串
            if skill.category:
                category_str = skill.category.value if hasattr(skill.category, 'value') else str(skill.category)
            else:
                category_str = '未分类'

            # 精简模式：只输出名称、描述、类别
            if compact:
                catalog_lines.append(f"- **{tool_name}** [{category_str}]: {description}")
            else:
                # 完整模式（保留原有格式）
                tags_str = ', '.join(skill.tags) if hasattr(skill, 'tags') and skill.tags else '无'
                use_cases_str = skill.use_cases if hasattr(skill, 'use_cases') and skill.use_cases else '通用地球物理分析'
                catalog_lines.append(f"""
## {tool_name}
- **描述**: {description}
- **类别**: {category_str}
- **标签**: {tags_str}
- **用途**: {use_cases_str}
""")

        return "\n".join(catalog_lines)

    def _format_conversation_history(self, messages: List[Any]) -> str:
        """
        格式化对话历史为简洁的文本摘要

        Args:
            messages: 对话消息列表

        Returns:
            格式化的对话历史
        """
        if not messages:
            return "（无历史对话）"

        history_lines = []
        for msg in messages[-10:]:  # 只保留最近10条消息
            role = "用户" if msg.type == "human" else "助手"
            content = msg.content[:200]  # 截断过长内容
            history_lines.append(f"[{role}]: {content}")

        return "\n".join(history_lines)

    async def select_tools(
        self,
        query: str,
        available_skills: List[SkillWrapper],
        conversation_history: Optional[List[Any]] = None,
        max_recommendations: int = 5,
    ) -> Dict[str, Any]:
        """
        使用 LLM 选择最相关的工具

        Args:
            query: 用户查询
            available_skills: 可用的技能列表
            conversation_history: 对话历史（可选）
            max_recommendations: 最多推荐的工具数量（建议值，LLM 可自主决定）

        Returns:
            包含推荐工具、意图、置信度的字典

        Raises:
            Exception: LLM 调用失败时抛出异步
        """
        # 构建工具目录
        tools_catalog = self._format_tools_catalog(available_skills)

        # 构建对话历史摘要
        history_text = self._format_conversation_history(conversation_history or [])

        # 构建 system prompt（根据模型类型调整）
        if self.is_deepseek:
            # DeepSeek: 明确要求纯 JSON 格式
            system_prompt = f"""根据用户查询选择最相关的工具。

## 工具列表
{tools_catalog}

## 规则
1. 推荐1-3个工具，relevance≥0.6
2. 知识查询（"是什么"、"原理"、"公式"）→ query_geophysical_knowledge
3. 操作任务（"计算"、"模拟"、"绘制"、有具体参数）→ 对应操作工具
4. **IMPORTANT**: 只输出JSON，不要输出任何解释文本

## 输出格式（纯JSON，无其他内容）
{{
  "recommended_tools": [
    {{"tool_id": "...", "relevance": 0.0-1.0, "reason": "..."}}
  ],
  "query_intent": "...",
  "confidence": 0.0-1.0
}}
"""
        else:
            # OpenAI: 使用 structured output
            system_prompt = f"""根据用户查询选择最相关的工具。

## 工具列表
{tools_catalog}

## 规则
1. 推荐1-3个工具，relevance≥0.6
2. 知识查询（"是什么"、"原理"、"公式"）→ query_geophysical_knowledge
3. 操作任务（"计算"、"模拟"、"绘制"、有具体参数）→ 对应操作工具
4. 输出 ToolSelectionResult JSON
"""

        # 构建 user message
        user_message = f"""## 对话历史

{history_text}

## 当前查询

{query}

---

请分析用户意图并推荐最相关的工具。"""

        # 调用 LLM
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message)
        ]

        try:
            if self.is_deepseek:
                # DeepSeek: 使用普通调用 + 手动 JSON 解析
                import json
                import re

                response = await self.llm.ainvoke(messages)
                content = response.content

                # 提取 JSON（处理可能的额外文本）
                # 尝试多种提取方式
                json_str = content.strip()

                # 方法1：直接解析
                try:
                    data = json.loads(json_str)
                except json.JSONDecodeError:
                    # 方法2：提取 JSON block（markdown代码块）
                    json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
                    if json_match:
                        json_str = json_match.group(1)
                        data = json.loads(json_str)
                    else:
                        # 方法3：提取第一个大括号块
                        json_match = re.search(r'\{.*\}', content, re.DOTALL)
                        if json_match:
                            json_str = json_match.group(0)
                            data = json.loads(json_str)
                        else:
                            raise ValueError(f"无法从响应中提取 JSON: {content[:200]}")

                # 手动验证并构建结果
                result = ToolSelectionResult(**data)

                # 转换为字典格式
                return {
                    "recommended_tools": [
                        {
                            "tool_id": rec.tool_id,
                            "relevance": rec.relevance,
                            "reason": rec.reason,
                        }
                        for rec in result.recommended_tools
                    ],
                    "query_intent": result.query_intent,
                    "confidence": result.confidence,
                }

            else:
                # OpenAI: 使用 structured output
                result: ToolSelectionResult = await self.structured_llm.ainvoke(messages)

                # 转换为字典格式
                return {
                    "recommended_tools": [
                        {
                            "tool_id": rec.tool_id,
                            "relevance": rec.relevance,
                            "reason": rec.reason,
                        }
                        for rec in result.recommended_tools
                    ],
                    "query_intent": result.query_intent,
                    "confidence": result.confidence,
                }

        except Exception as e:
            # 直接抛出异常，让上层处理
            raise Exception(f"LLM 工具选择失败: {str(e)}") from e

    async def get_recommended_tool_ids(
        self,
        query: str,
        available_skills: List[SkillWrapper],
        conversation_history: Optional[List[Any]] = None,
        min_relevance: float = 0.6,
    ) -> List[str]:
        """
        便捷方法：只返回推荐的工具 ID 列表

        Args:
            query: 用户查询
            available_skills: 可用的技能列表
            conversation_history: 对话历史
            min_relevance: 最低相关性阈值

        Returns:
            工具 ID 列表（按相关性从高到低排序）
        """
        result = await self.select_tools(
            query=query,
            available_skills=available_skills,
            conversation_history=conversation_history,
        )

        # 过滤低相关性的工具
        return [
            rec["tool_id"]
            for rec in result["recommended_tools"]
            if rec["relevance"] >= min_relevance
        ]


async def select_tools_with_llm(
    query: str,
    available_skills: List[SkillWrapper],
    conversation_history: Optional[List[Any]] = None,
    model: str = "gpt-4o-mini",
    min_relevance: float = 0.6,
) -> Dict[str, Any]:
    """
    全局便捷函数：使用 LLM 选择工具

    Args:
        query: 用户查询
        available_skills: 可用的技能列表
        conversation_history: 对话历史
        model: LLM 模型名称
        min_relevance: 最低相关性阈值

    Returns:
        包含推荐工具和元信息的字典
    """
    selector = LLMToolSelector(model=model)
    result = await selector.select_tools(
        query=query,
        available_skills=available_skills,
        conversation_history=conversation_history,
    )

    # 过滤低相关性的工具
    result["recommended_tools"] = [
        rec for rec in result["recommended_tools"]
        if rec["relevance"] >= min_relevance
    ]

    return result
