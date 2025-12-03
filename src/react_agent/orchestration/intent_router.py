"""
Intent Router - LLM-based Task Classification

LLM 意图路由器：将用户查询分类到预定义的任务大类，
并提取相关参数用于工作流执行。

Key Features:
- 基于 LLM 的语义理解进行任务分类
- 结构化输出确保可靠解析
- 参数提取用于工作流初始化
- 支持对话历史上下文
"""

from __future__ import annotations

import asyncio
import sys
from typing import Any, Dict, List, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from .workflow_definitions import (
    TaskCategory,
    WORKFLOW_REGISTRY,
    get_workflow_by_category,
)
from ..utils import get_llm


# =============================================================================
# 结构化输出 Schema
# =============================================================================

class IntentClassificationResult(BaseModel):
    """意图分类结果"""
    task_category: TaskCategory = Field(
        description="任务大类分类"
    )
    workflow_id: Optional[str] = Field(
        default=None,
        description="对应的工作流 ID（如果是工作流任务）"
    )
    confidence: float = Field(
        ge=0.0, le=1.0,
        description="分类置信度 (0.0-1.0)"
    )
    extracted_params: Dict[str, Any] = Field(
        default_factory=dict,
        description="从查询中提取的参数"
    )
    reasoning: str = Field(
        description="分类理由的简短说明"
    )


# =============================================================================
# 任务大类描述（用于 LLM 提示）
# =============================================================================

TASK_CATEGORY_DESCRIPTIONS = {
    TaskCategory.SEISMIC_FORWARD_1D: {
        "name": "一维地震正演",
        "description": "构建速度/密度模型并进行地震波正演模拟",
        "keywords": ["速度模型", "正演", "地震模拟", "反射系数", "合成地震记录",
                     "层状模型", "Gardner", "密度模型", "可视化模型"],
        "typical_queries": [
            "创建三层速度模型并进行正演",
            "生成合成地震记录",
            "构建层状速度模型",
        ],
    },
    TaskCategory.NMO_CORRECTION: {
        "name": "NMO 动校正",
        "description": "CMP 道集生成和 NMO 动校正处理",
        "keywords": ["NMO", "动校正", "CMP", "道集", "速度谱", "拉伸"],
        "typical_queries": [
            "对 CMP 道集进行 NMO 校正",
            "生成 CMP 道集并校正",
        ],
    },
    TaskCategory.GRAVITY_MODELING: {
        "name": "重力建模",
        "description": "重力异常计算和建模",
        "keywords": ["重力", "异常", "布格", "密度", "球体", "柱体"],
        "typical_queries": [
            "计算球体的重力异常",
            "重力场正演模拟",
        ],
    },
    TaskCategory.KNOWLEDGE_QUERY: {
        "name": "知识查询",
        "description": "地球物理理论、原理、公式的查询（不执行计算）",
        "keywords": ["是什么", "原理", "公式", "理论", "解释", "定义", "方法"],
        "typical_queries": [
            "什么是 NMO 校正",
            "地震波传播的原理是什么",
            "Gardner 公式是什么",
        ],
    },
    TaskCategory.GENERAL_TOOL_USE: {
        "name": "单工具调用",
        "description": "单个工具的直接调用，不构成完整工作流",
        "keywords": [],
        "typical_queries": [
            "绘制这个地震记录",
            "分析这个地震道",
        ],
    },
    TaskCategory.AMBIGUOUS: {
        "name": "需要澄清",
        "description": "查询意图不明确，需要用户进一步说明",
        "keywords": [],
        "typical_queries": [
            "帮我处理数据",
            "做一些地震分析",
        ],
    },
}


# =============================================================================
# Intent Router 类
# =============================================================================

class IntentRouter:
    """
    LLM 意图路由器

    使用 LLM 将用户查询分类到预定义的任务大类，
    并提取用于工作流初始化的参数。
    """

    def __init__(
        self,
        model: str = "gpt-4o-mini",
        temperature: float = 0.0,
    ):
        """
        初始化意图路由器

        Args:
            model: LLM 模型名称（默认 gpt-4o-mini，可通过环境变量 OPENAI_MODEL 覆盖）
            temperature: 温度参数（0.0 表示确定性输出）
        """
        self.model_name = model
        self.llm = get_llm(model=model, temperature=temperature)

        # 检测是否为 DeepSeek 模型（不支持 OpenAI structured output API）
        self.is_deepseek = 'deepseek' in model.lower()

        # 对于非 DeepSeek 模型，使用 structured output
        if not self.is_deepseek:
            self.structured_llm = self.llm.with_structured_output(IntentClassificationResult)
        else:
            # DeepSeek 模型使用 JSON mode
            self.structured_llm = None

    def _build_system_prompt(self) -> str:
        """构建系统提示"""
        # 构建任务类别描述
        category_descriptions = []
        for category, info in TASK_CATEGORY_DESCRIPTIONS.items():
            keywords = ", ".join(info["keywords"][:5]) if info["keywords"] else "无特定关键词"
            examples = "; ".join(info["typical_queries"][:2]) if info["typical_queries"] else "无"
            category_descriptions.append(
                f"- **{category.value}** ({info['name']}): {info['description']}\n"
                f"  关键词: {keywords}\n"
                f"  示例: {examples}"
            )

        categories_text = "\n".join(category_descriptions)

        # 构建工作流列表
        workflow_list = []
        for wf_id, wf in WORKFLOW_REGISTRY.items():
            workflow_list.append(f"- {wf_id}: {wf.name} ({len(wf.steps)} 步)")
        workflows_text = "\n".join(workflow_list)

        return f"""You are an intent classifier for a geophysical analysis system.
Your task is to classify user queries into predefined task categories.

## Task Categories

{categories_text}

## Available Workflows

{workflows_text}

## Classification Rules

1. **SEISMIC_FORWARD_1D**: User wants to build velocity/density models AND run forward modeling
   - Must involve model building + simulation
   - Keywords: velocity model, forward, seismic simulation, synthetic seismogram

2. **NMO_CORRECTION**: User wants NMO correction on CMP gathers
   - Keywords: NMO, moveout, CMP gather

3. **GRAVITY_MODELING**: User wants gravity anomaly calculations
   - Keywords: gravity, anomaly, Bouguer

4. **KNOWLEDGE_QUERY**: User is asking about theory/concepts (not requesting computation)
   - Questions starting with "what is", "explain", "how does X work"
   - No specific parameters or data mentioned

5. **GENERAL_TOOL_USE**: User wants a single tool, not a complete workflow
   - Direct tool requests without multi-step workflow

6. **AMBIGUOUS**: Query is unclear or could match multiple categories
   - Set confidence < 0.5

## Parameter Extraction

For SEISMIC_FORWARD_1D, extract:
- layer_velocities: list of layer velocities (m/s)
- layer_thicknesses: list of layer thicknesses (m)
- source_frequency: source wavelet frequency (Hz)
- n_receivers: number of receivers
- record_length: recording time (s)

## Output Format

Return a JSON with:
- task_category: one of the category values
- workflow_id: corresponding workflow ID (or null)
- confidence: 0.0-1.0
- extracted_params: dict of extracted parameters
- reasoning: brief explanation (in Chinese)
"""

    def _build_user_prompt(
        self,
        query: str,
        conversation_history: Optional[List[Any]] = None,
    ) -> str:
        """构建用户提示"""
        # 格式化对话历史
        history_text = ""
        if conversation_history:
            history_lines = []
            for msg in conversation_history[-5:]:  # 只保留最近 5 条
                role = "User" if msg.type == "human" else "Assistant"
                content = str(msg.content)[:200]  # 截断
                history_lines.append(f"[{role}]: {content}")
            history_text = "\n".join(history_lines)

        prompt = f"""## Current Query

{query}
"""

        if history_text:
            prompt = f"""## Conversation History

{history_text}

{prompt}"""

        prompt += """
## Task

Classify this query and extract any relevant parameters.
Return the classification result as JSON."""

        return prompt

    async def classify(
        self,
        query: str,
        conversation_history: Optional[List[Any]] = None,
        max_retries: int = 3,
    ) -> IntentClassificationResult:
        """
        对用户查询进行意图分类

        Args:
            query: 用户查询
            conversation_history: 对话历史（可选）
            max_retries: 最大重试次数

        Returns:
            IntentClassificationResult 分类结果

        Raises:
            Exception: LLM 调用失败
        """
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(query, conversation_history)

        # 对于 DeepSeek，在系统提示中强调 JSON 格式
        if self.is_deepseek:
            system_prompt += "\n\n**IMPORTANT**: 只输出纯 JSON，不要输出任何解释文本。"

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]

        # 调用 LLM
        try:
            if self.is_deepseek:
                # DeepSeek: 使用普通调用 + 手动 JSON 解析
                import json
                import re

                response = await self.llm.ainvoke(messages)
                content = response.content

                # 提取 JSON（处理可能的额外文本）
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
                result = IntentClassificationResult(**data)

            else:
                # OpenAI: 使用 structured output
                result: IntentClassificationResult = await self.structured_llm.ainvoke(messages)

            # 自动填充 workflow_id
            if result.workflow_id is None and result.task_category not in [
                TaskCategory.KNOWLEDGE_QUERY,
                TaskCategory.GENERAL_TOOL_USE,
                TaskCategory.AMBIGUOUS,
            ]:
                workflow = get_workflow_by_category(result.task_category)
                if workflow:
                    result.workflow_id = workflow.workflow_id

            return result

        except Exception as e:
            # 直接抛出异常，让上层处理（之前的行为）
            raise Exception(f"Intent classification failed: {e}") from e

    def is_workflow_task(self, result: IntentClassificationResult) -> bool:
        """
        判断分类结果是否为工作流任务

        Args:
            result: 分类结果

        Returns:
            True 如果应该使用工作流执行
        """
        return (
            result.workflow_id is not None
            and result.confidence >= 0.6
            and result.task_category not in [
                TaskCategory.KNOWLEDGE_QUERY,
                TaskCategory.GENERAL_TOOL_USE,
                TaskCategory.AMBIGUOUS,
            ]
        )


# =============================================================================
# 便捷函数
# =============================================================================

async def classify_intent(
    query: str,
    conversation_history: Optional[List[Any]] = None,
    model: Optional[str] = None,
) -> IntentClassificationResult:
    """
    便捷函数：对用户查询进行意图分类

    Args:
        query: 用户查询
        conversation_history: 对话历史
        model: LLM 模型（默认 None，使用 IntentRouter 的默认值）

    Returns:
        IntentClassificationResult
    """
    router = IntentRouter(model=model) if model else IntentRouter()
    return await router.classify(query, conversation_history)


async def should_use_workflow(
    query: str,
    conversation_history: Optional[List[Any]] = None,
    model: Optional[str] = None,
) -> tuple[bool, Optional[str], Dict[str, Any]]:
    """
    便捷函数：判断是否应该使用工作流

    Args:
        query: 用户查询
        conversation_history: 对话历史
        model: LLM 模型（默认 None，使用 IntentRouter 的默认值）

    Returns:
        (should_use_workflow, workflow_id, extracted_params)
    """
    router = IntentRouter(model=model) if model else IntentRouter()
    result = await router.classify(query, conversation_history)

    if router.is_workflow_task(result):
        return True, result.workflow_id, result.extracted_params
    else:
        return False, None, {}
