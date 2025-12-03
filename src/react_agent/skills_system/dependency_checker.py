"""依赖检查器

Phase 9.3: P0 完善 - 依赖检查与工具串联

本模块提供两类依赖检查：
1. Python 包依赖检查 (dependencies 字段)
2. 工具间依赖检查 (related_skills 字段)

设计原则：
1. 分离关注点：包依赖 vs 工具依赖
2. 清晰反馈：missing vs available
3. 自动推荐：基于依赖图推荐下一步工具
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass, field
from typing import Dict, List, Set, Optional

from .wrapper import SkillWrapper


@dataclass
class DependencyCheckResult:
    """依赖检查结果

    Attributes:
        is_satisfied: 所有依赖是否满足
        missing_packages: 缺失的 Python 包列表
        available_packages: 可用的 Python 包列表
        missing_skills: 缺失的前置技能列表
        available_skills: 可用的前置技能列表
        message: 验证消息（中文）
    """

    is_satisfied: bool
    missing_packages: List[str] = field(default_factory=list)
    available_packages: List[str] = field(default_factory=list)
    missing_skills: List[str] = field(default_factory=list)
    available_skills: List[str] = field(default_factory=list)
    message: str = ""


@dataclass
class ToolChainRecommendation:
    """工具链推荐结果

    Attributes:
        next_tools: 推荐的下一步工具ID列表
        reasons: 推荐原因字典 {tool_id: reason}
        workflow_templates: 相关的工作流模板
    """

    next_tools: List[str] = field(default_factory=list)
    reasons: Dict[str, str] = field(default_factory=dict)
    workflow_templates: List[str] = field(default_factory=list)


class DependencyChecker:
    """依赖检查器

    检查技能的 Python 包依赖和工具间依赖。

    Example:
        >>> from react_agent.skills_system.integration import GLOBAL_SKILLS_REGISTRY
        >>> checker = DependencyChecker(GLOBAL_SKILLS_REGISTRY)
        >>> skill = GLOBAL_SKILLS_REGISTRY.get("seismic_forward_1d")
        >>> result = checker.check_dependencies(skill)
        >>> if result.is_satisfied:
        ...     print("所有依赖满足")
    """

    def __init__(self, registry):
        """初始化依赖检查器

        Args:
            registry: ExecutableSkillRegistry 实例
        """
        self.registry = registry

    def check_python_dependencies(
        self,
        skill: SkillWrapper,
    ) -> DependencyCheckResult:
        """检查 Python 包依赖

        Args:
            skill: 技能包装器

        Returns:
            依赖检查结果
        """
        dependencies = skill.metadata.dependencies
        if not dependencies:
            return DependencyCheckResult(
                is_satisfied=True,
                message="✅ 无 Python 包依赖"
            )

        missing = []
        available = []

        for package_name in dependencies:
            try:
                importlib.import_module(package_name)
                available.append(package_name)
            except ImportError:
                missing.append(package_name)

        is_satisfied = len(missing) == 0

        if is_satisfied:
            message = f"✅ 所有 Python 包依赖已满足 ({len(available)}/{len(dependencies)})"
        else:
            message = (
                f"❌ Python 包依赖未满足\n"
                f"  - 缺失: {', '.join(missing)}\n"
                f"  - 可用: {', '.join(available)}"
            )

        return DependencyCheckResult(
            is_satisfied=is_satisfied,
            missing_packages=missing,
            available_packages=available,
            message=message,
        )

    def check_skill_dependencies(
        self,
        skill: SkillWrapper,
        execution_history: Optional[List[str]] = None,
    ) -> DependencyCheckResult:
        """检查工具间依赖 (related_skills)

        Args:
            skill: 技能包装器
            execution_history: 已执行的工具ID列表（用于检查前置工具是否已执行）

        Returns:
            依赖检查结果
        """
        related_skills = skill.metadata.related_skills
        if not related_skills:
            return DependencyCheckResult(
                is_satisfied=True,
                message="✅ 无工具依赖"
            )

        # 检查依赖的工具是否在注册表中
        missing = []
        available = []

        for skill_id in related_skills:
            if self.registry.get(skill_id) is not None:
                available.append(skill_id)
            else:
                missing.append(skill_id)

        # 如果提供了执行历史，检查依赖工具是否已执行
        not_executed = []
        if execution_history is not None:
            history_set = set(execution_history)
            for skill_id in available:
                if skill_id not in history_set:
                    not_executed.append(skill_id)

        is_satisfied = len(missing) == 0

        # 生成消息
        if not is_satisfied:
            message = (
                f"❌ 工具依赖未满足\n"
                f"  - 缺失工具: {', '.join(missing)}\n"
                f"  - 可用工具: {', '.join(available)}"
            )
        elif not_executed:
            message = (
                f"⚠️  前置工具未执行\n"
                f"  - 建议先执行: {', '.join(not_executed)}\n"
                f"  - 已注册但未执行: {', '.join(not_executed)}"
            )
        else:
            message = f"✅ 所有工具依赖已满足 ({len(available)}/{len(related_skills)})"

        return DependencyCheckResult(
            is_satisfied=is_satisfied,
            missing_skills=missing if not is_satisfied else not_executed,
            available_skills=available,
            message=message,
        )

    def check_dependencies(
        self,
        skill: SkillWrapper,
        execution_history: Optional[List[str]] = None,
    ) -> DependencyCheckResult:
        """综合检查所有依赖

        同时检查 Python 包依赖和工具依赖。

        Args:
            skill: 技能包装器
            execution_history: 已执行的工具ID列表

        Returns:
            综合依赖检查结果
        """
        # 检查 Python 包依赖
        pkg_result = self.check_python_dependencies(skill)

        # 检查工具依赖
        skill_result = self.check_skill_dependencies(skill, execution_history)

        # 综合判断
        is_satisfied = pkg_result.is_satisfied and skill_result.is_satisfied

        # 合并消息
        messages = []
        if pkg_result.message:
            messages.append(pkg_result.message)
        if skill_result.message:
            messages.append(skill_result.message)

        combined_message = "\n".join(messages)

        return DependencyCheckResult(
            is_satisfied=is_satisfied,
            missing_packages=pkg_result.missing_packages,
            available_packages=pkg_result.available_packages,
            missing_skills=skill_result.missing_skills,
            available_skills=skill_result.available_skills,
            message=combined_message,
        )

    def recommend_next_tools(
        self,
        current_skill_id: str,
        execution_history: Optional[List[str]] = None,
    ) -> ToolChainRecommendation:
        """推荐下一步工具

        基于当前工具的输出，推荐可能的下一步工具。

        策略：
        1. 查找依赖当前工具的工具（反向依赖）
        2. 查找当前工具的后续工具（如果有工作流定义）

        Args:
            current_skill_id: 当前工具ID
            execution_history: 已执行的工具ID列表

        Returns:
            工具链推荐结果

        Example:
            >>> checker = DependencyChecker(registry)
            >>> recommendations = checker.recommend_next_tools("velocity_model_builder")
            >>> print(recommendations.next_tools)
            ['seismic_forward_1d']
        """
        next_tools = []
        reasons = {}

        # 查找所有依赖当前工具的工具（反向依赖）
        all_skills = self.registry.get_all()

        for skill in all_skills:
            if current_skill_id in skill.metadata.related_skills:
                # 检查该工具的其他依赖是否已满足
                dep_result = self.check_skill_dependencies(skill, execution_history)

                # 如果当前工具是唯一缺失的依赖，或所有依赖都满足
                if dep_result.is_satisfied or (
                    len(dep_result.missing_skills) == 0 and
                    current_skill_id in dep_result.available_skills
                ):
                    next_tools.append(skill.id)
                    reasons[skill.id] = f"依赖 {current_skill_id} 的输出"

        return ToolChainRecommendation(
            next_tools=next_tools,
            reasons=reasons,
        )

    def build_dependency_graph(self) -> Dict[str, Set[str]]:
        """构建工具依赖图

        Returns:
            依赖图字典 {skill_id: {依赖的skill_id集合}}

        Example:
            >>> checker = DependencyChecker(registry)
            >>> graph = checker.build_dependency_graph()
            >>> print(graph["seismic_forward_1d"])
            {'velocity_model_builder'}
        """
        graph = {}

        for skill in self.registry.get_all():
            graph[skill.id] = set(skill.metadata.related_skills)

        return graph

    def find_execution_order(
        self,
        target_skill_id: str,
    ) -> Optional[List[str]]:
        """查找执行顺序（拓扑排序）

        给定目标工具，返回需要按顺序执行的工具列表。

        Args:
            target_skill_id: 目标工具ID

        Returns:
            工具执行顺序列表，如果存在循环依赖则返回 None

        Example:
            >>> checker = DependencyChecker(registry)
            >>> order = checker.find_execution_order("seismic_forward_1d")
            >>> print(order)
            ['velocity_model_builder', 'seismic_forward_1d']
        """
        graph = self.build_dependency_graph()

        # 简单的拓扑排序（DFS）
        visited = set()
        rec_stack = set()
        result = []

        def dfs(skill_id: str) -> bool:
            """DFS访问节点，返回是否存在循环"""
            if skill_id in rec_stack:
                return True  # 检测到循环

            if skill_id in visited:
                return False

            visited.add(skill_id)
            rec_stack.add(skill_id)

            # 访问依赖
            dependencies = graph.get(skill_id, set())
            for dep_id in dependencies:
                if dfs(dep_id):
                    return True  # 循环依赖

            rec_stack.remove(skill_id)
            result.append(skill_id)
            return False

        # 从目标工具开始DFS
        if dfs(target_skill_id):
            return None  # 存在循环依赖

        return result


__all__ = [
    "DependencyChecker",
    "DependencyCheckResult",
    "ToolChainRecommendation",
]
