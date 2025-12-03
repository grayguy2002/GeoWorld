"""技能包装器

将现有的 LangChain 工具包装为技能对象，关联元数据和实际执行代码。
"""

from typing import Any, Dict, Optional, Callable, Union
from langchain_core.tools import StructuredTool, BaseTool
from pydantic import BaseModel, Field, ConfigDict

from .metadata import SkillMetadata


class SkillWrapper(BaseModel):
    """技能包装器

    将 LangChain 工具和技能元数据结合，提供统一的技能接口。

    示例:
        >>> metadata = create_skill_metadata(...)
        >>> tool = StructuredTool.from_function(...)
        >>> skill = SkillWrapper(metadata=metadata, tool=tool)
        >>> result = skill.execute(parameters={...})
    """

    metadata: SkillMetadata = Field(description="技能元数据")
    tool: Union[StructuredTool, BaseTool, Callable] = Field(description="LangChain 工具或可调用对象")

    model_config = ConfigDict(
        arbitrary_types_allowed=True,  # 允许 LangChain 工具类型
        json_schema_extra={
            "example": {
                "metadata": {"id": "seismic_forward", "name": "地震正演"},
                "tool": "StructuredTool(...)"
            }
        }
    )

    @property
    def id(self) -> str:
        """获取技能ID"""
        return self.metadata.id

    @property
    def name(self) -> str:
        """获取技能名称"""
        return self.metadata.name

    @property
    def name_en(self) -> str:
        """获取技能英文名称"""
        return self.metadata.name_en

    @property
    def category(self) -> str:
        """获取技能类别"""
        return self.metadata.category

    @property
    def description(self) -> str:
        """获取技能描述"""
        return self.metadata.short_description

    def execute(self, parameters: Dict[str, Any]) -> Any:
        """执行技能

        Args:
            parameters: 执行参数

        Returns:
            执行结果

        Raises:
            RuntimeError: 执行失败时
        """
        try:
            # 处理不同类型的工具
            if isinstance(self.tool, (StructuredTool, BaseTool)):
                # LangChain 工具
                return self.tool.invoke(parameters)
            elif callable(self.tool):
                # 普通可调用对象
                return self.tool(**parameters)
            else:
                raise TypeError(f"不支持的工具类型: {type(self.tool)}")

        except Exception as e:
            raise RuntimeError(f"技能 '{self.id}' 执行失败: {str(e)}") from e

    def get_langchain_tool(self) -> Union[StructuredTool, BaseTool]:
        """获取 LangChain 工具对象

        Returns:
            LangChain 工具对象

        Raises:
            TypeError: 如果工具不是 LangChain 工具类型
        """
        if isinstance(self.tool, (StructuredTool, BaseTool)):
            return self.tool
        else:
            raise TypeError(f"工具不是 LangChain 工具类型: {type(self.tool)}")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典（仅包含元数据）

        Returns:
            包含元数据的字典
        """
        return {
            "id": self.id,
            "metadata": self.metadata.model_dump(),
            "tool_type": type(self.tool).__name__
        }

    def __repr__(self) -> str:
        """字符串表示"""
        return f"SkillWrapper(id='{self.id}', name='{self.name}', category='{self.category}')"

    def __str__(self) -> str:
        """友好的字符串表示"""
        return f"技能: {self.name} ({self.name_en}) - {self.description}"


class ExecutableSkillRegistry:
    """可执行技能注册表

    在 SkillRegistry 基础上增加执行能力，管理 SkillWrapper 对象。
    """

    def __init__(self):
        """初始化注册表"""
        self._skills: Dict[str, SkillWrapper] = {}

    def register(self, skill: SkillWrapper) -> None:
        """注册可执行技能

        Args:
            skill: 技能包装器

        Raises:
            ValueError: 如果技能ID已存在
        """
        if skill.id in self._skills:
            raise ValueError(f"技能 '{skill.id}' 已注册")

        self._skills[skill.id] = skill

    def unregister(self, skill_id: str) -> None:
        """注销技能

        Args:
            skill_id: 技能ID

        Raises:
            KeyError: 如果技能不存在
        """
        if skill_id not in self._skills:
            raise KeyError(f"技能 '{skill_id}' 不存在")

        del self._skills[skill_id]

    def get(self, skill_id: str) -> Optional[SkillWrapper]:
        """获取技能

        Args:
            skill_id: 技能ID

        Returns:
            技能包装器，如果不存在则返回 None
        """
        return self._skills.get(skill_id)

    def exists(self, skill_id: str) -> bool:
        """检查技能是否存在

        Args:
            skill_id: 技能ID

        Returns:
            是否存在
        """
        return skill_id in self._skills

    def get_all(self) -> list[SkillWrapper]:
        """获取所有技能

        Returns:
            所有技能包装器列表
        """
        return list(self._skills.values())

    def execute(self, skill_id: str, parameters: Dict[str, Any]) -> Any:
        """执行技能

        Args:
            skill_id: 技能ID
            parameters: 执行参数

        Returns:
            执行结果

        Raises:
            KeyError: 如果技能不存在
            RuntimeError: 如果执行失败
        """
        skill = self.get(skill_id)
        if skill is None:
            raise KeyError(f"技能 '{skill_id}' 不存在")

        return skill.execute(parameters)

    def get_all_langchain_tools(self) -> list[Union[StructuredTool, BaseTool]]:
        """获取所有 LangChain 工具

        用于与现有 Agent 系统集成，保持向后兼容。

        Returns:
            所有 LangChain 工具列表
        """
        tools = []
        for skill in self._skills.values():
            try:
                tool = skill.get_langchain_tool()
                tools.append(tool)
            except TypeError:
                # 跳过非 LangChain 工具
                pass
        return tools

    def count(self) -> int:
        """获取技能数量

        Returns:
            技能数量
        """
        return len(self._skills)

    def print_summary(self) -> None:
        """打印注册表摘要"""
        print("=" * 70)
        print("📦 可执行技能注册表")
        print("=" * 70)
        print(f"\n总计: {self.count()} 个可执行技能")

        if self._skills:
            print("\n技能列表:")
            for i, skill in enumerate(self._skills.values(), 1):
                print(f"{i:2d}. {skill.name} ({skill.id})")
                print(f"    类别: {skill.category}")
                print(f"    描述: {skill.description}")
                print(f"    难度: {skill.metadata.get_difficulty_stars()}")
                print()

        print("=" * 70)
