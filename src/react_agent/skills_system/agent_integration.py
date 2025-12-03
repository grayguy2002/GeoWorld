"""Agent 集成模块

将技能系统智能集成到 ReAct Agent 中，提供：
- 基于 LLM 的智能工具选择（Phase 8：移除关键词匹配）
- 依赖自动检查
- 参数验证
"""

import importlib.util
from typing import Any, Dict, List, Optional, Union

from langchain_core.messages import BaseMessage
from langchain_core.tools import BaseTool, StructuredTool

from .integration import get_all_skills
from .metadata import SkillCategory
from .wrapper import SkillWrapper
from .llm_tool_selector import select_tools_with_llm


# ============================================================================
# 依赖检查
# ============================================================================


class DependencyChecker:
    """依赖检查器 - 检查技能执行所需的依赖是否满足"""

    @staticmethod
    def check_package(package_name: str) -> bool:
        """检查Python包是否已安装

        Args:
            package_name: 包名

        Returns:
            是否已安装
        """
        spec = importlib.util.find_spec(package_name)
        return spec is not None

    @staticmethod
    def check_skill_dependencies(skill: SkillWrapper) -> Dict[str, Any]:
        """检查技能的所有依赖

        Args:
            skill: 技能包装器

        Returns:
            检查结果字典，包含:
            - satisfied: bool - 所有依赖是否满足
            - missing: List[str] - 缺失的依赖
            - optional_missing: List[str] - 缺失的可选依赖
            - message: str - 人类可读的消息
        """
        missing = []
        optional_missing = []

        # 检查必需依赖
        for dep in skill.metadata.dependencies:
            if not DependencyChecker.check_package(dep):
                missing.append(dep)

        # 检查可选依赖
        for dep in skill.metadata.optional_dependencies:
            if not DependencyChecker.check_package(dep):
                optional_missing.append(dep)

        satisfied = len(missing) == 0

        # 构造消息
        if satisfied and len(optional_missing) == 0:
            message = f"✅ 技能 '{skill.name}' 所有依赖已满足"
        elif satisfied:
            message = (
                f"✅ 技能 '{skill.name}' 必需依赖已满足\n"
                f"⚠️  可选依赖缺失: {', '.join(optional_missing)}"
            )
        else:
            message = (
                f"❌ 技能 '{skill.name}' 依赖不满足\n"
                f"缺失必需依赖: {', '.join(missing)}\n"
                f"请安装: pip install {' '.join(missing)}"
            )
            if optional_missing:
                message += f"\n可选依赖缺失: {', '.join(optional_missing)}"

        return {
            "satisfied": satisfied,
            "missing": missing,
            "optional_missing": optional_missing,
            "message": message,
        }

    @staticmethod
    def get_installable_dependencies(skill: SkillWrapper) -> List[str]:
        """获取可安装的依赖列表（用于生成安装命令）

        Args:
            skill: 技能包装器

        Returns:
            依赖包名称列表
        """
        result = DependencyChecker.check_skill_dependencies(skill)
        return result["missing"] + result["optional_missing"]


# ============================================================================
# Agent工具准备
# ============================================================================


def prepare_tools_for_agent(
    include_all: bool = True,
    categories: Optional[List[SkillCategory]] = None,
    skill_ids: Optional[List[str]] = None,
    check_dependencies: bool = True,
) -> List[Union[StructuredTool, BaseTool]]:
    """为Agent准备工具列表

    Args:
        include_all: 是否包含所有技能（默认True）
        categories: 指定包含的类别列表（可选）
        skill_ids: 指定包含的技能ID列表（可选）
        check_dependencies: 是否检查依赖并过滤不满足的技能（默认True）

    Returns:
        LangChain工具列表
    """
    all_skills = get_all_skills()

    # 筛选技能
    selected_skills = []

    if include_all and categories is None and skill_ids is None:
        # 包含所有
        selected_skills = all_skills
    else:
        # 按条件筛选
        for skill in all_skills:
            # 按类别筛选
            if categories and skill.category not in categories:
                continue
            # 按ID筛选
            if skill_ids and skill.id not in skill_ids:
                continue
            selected_skills.append(skill)

    # 依赖检查
    if check_dependencies:
        valid_skills = []
        for skill in selected_skills:
            result = DependencyChecker.check_skill_dependencies(skill)
            if result["satisfied"]:
                valid_skills.append(skill)
            else:
                print(f"⚠️  跳过技能 '{skill.name}': {result['message']}")
        selected_skills = valid_skills

    # 获取LangChain工具
    tools = []
    for skill in selected_skills:
        tools.append(skill.tool)

    return tools


# ============================================================================
# Phase 8: LLM 工具选择接口（替代关键词匹配）
# ============================================================================


async def select_tools_for_query(
    query: str,
    conversation_history: Optional[List[BaseMessage]] = None,
    model: str = "gpt-4o-mini",
    min_relevance: float = 0.6,
    check_dependencies: bool = True,
) -> Dict[str, Any]:
    """
    使用 LLM 为查询选择最相关的工具（Phase 8 新接口）

    Args:
        query: 用户查询
        conversation_history: 对话历史
        model: LLM 模型名称
        min_relevance: 最低相关性阈值
        check_dependencies: 是否检查依赖

    Returns:
        包含以下字段的字典:
        - tools: List[BaseTool] - 推荐的工具列表
        - recommendations: List[Dict] - 详细的推荐信息
        - query_intent: str - 用户意图摘要
        - confidence: float - 推荐置信度

    Raises:
        Exception: LLM 调用失败时直接抛出异常
    """
    all_skills = get_all_skills()

    # 依赖检查
    if check_dependencies:
        valid_skills = []
        for skill in all_skills:
            result = DependencyChecker.check_skill_dependencies(skill)
            if result["satisfied"]:
                valid_skills.append(skill)
        available_skills = valid_skills
    else:
        available_skills = all_skills

    # 使用 LLM 选择工具（异步调用）
    result = await select_tools_with_llm(
        query=query,
        available_skills=available_skills,
        conversation_history=conversation_history,
        model=model,
        min_relevance=min_relevance,
    )

    # 将工具 ID 转换为实际的工具对象
    skill_map = {skill.tool.name: skill for skill in available_skills}
    selected_tools = []

    for rec in result["recommended_tools"]:
        tool_id = rec["tool_id"]
        if tool_id in skill_map:
            selected_tools.append(skill_map[tool_id].tool)

    return {
        "tools": selected_tools,
        "recommendations": result["recommended_tools"],
        "query_intent": result["query_intent"],
        "confidence": result["confidence"],
    }


async def get_tools_for_query(
    query: str,
    conversation_history: Optional[List[BaseMessage]] = None,
    model: str = "gpt-4o-mini",
    min_relevance: float = 0.6,
) -> List[Union[StructuredTool, BaseTool]]:
    """
    便捷方法：只返回工具列表（Phase 8）

    Args:
        query: 用户查询
        conversation_history: 对话历史
        model: LLM 模型名称
        min_relevance: 最低相关性阈值

    Returns:
        推荐的工具列表
    """
    result = await select_tools_for_query(
        query=query,
        conversation_history=conversation_history,
        model=model,
        min_relevance=min_relevance,
    )
    return result["tools"]


__all__ = [
    "DependencyChecker",
    "prepare_tools_for_agent",
    # Phase 8: LLM 工具选择
    "select_tools_for_query",
    "get_tools_for_query",
]
