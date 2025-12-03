"""技能系统集成

将技能系统集成到现有的 GeoWorld Agent 系统中。
提供全局技能注册表和向后兼容的工具列表。
"""

from typing import List, Union
from langchain_core.tools import StructuredTool, BaseTool

from .wrapper import SkillWrapper, ExecutableSkillRegistry
from .migration import MigrationHelper
from .tool_metadatas import TOOL_METADATA_MAP


# ============================================================================
# 全局技能注册表
# ============================================================================

# 创建全局可执行技能注册表实例
GLOBAL_SKILLS_REGISTRY = ExecutableSkillRegistry()


# ============================================================================
# 工具迁移和注册
# ============================================================================

def migrate_and_register_tools(tools: List[Union[StructuredTool, BaseTool]]) -> List[SkillWrapper]:
    """迁移并注册工具到全局注册表

    Args:
        tools: 原始工具列表

    Returns:
        迁移后的技能列表
    """
    skills = []

    for tool in tools:
        tool_name = getattr(tool, 'name', None)
        if tool_name is None:
            print(f"警告: 跳过无名称工具")
            continue

        # 获取元数据
        if tool_name in TOOL_METADATA_MAP:
            metadata = TOOL_METADATA_MAP[tool_name]
        else:
            print(f"警告: 工具 '{tool_name}' 没有预定义元数据，跳过")
            continue

        # 创建技能
        skill = SkillWrapper(metadata=metadata, tool=tool)

        # 注册到全局注册表
        try:
            GLOBAL_SKILLS_REGISTRY.register(skill)
            skills.append(skill)
            print(f"✅ 已注册技能: {skill.name} ({skill.id})")
        except ValueError as e:
            print(f"警告: {e}")

    return skills


def get_all_skills() -> List[SkillWrapper]:
    """获取所有已注册的技能

    Returns:
        技能列表
    """
    return GLOBAL_SKILLS_REGISTRY.get_all()


def get_all_tools_for_agent() -> List[Union[StructuredTool, BaseTool]]:
    """获取所有工具用于 Agent

    提供向后兼容的工具列表，可直接用于现有的 ReAct Agent。

    Returns:
        LangChain 工具列表
    """
    return GLOBAL_SKILLS_REGISTRY.get_all_langchain_tools()


def execute_skill_by_id(skill_id: str, parameters: dict):
    """通过技能ID执行技能

    Args:
        skill_id: 技能ID
        parameters: 执行参数

    Returns:
        执行结果
    """
    return GLOBAL_SKILLS_REGISTRY.execute(skill_id, parameters)


# ============================================================================
# 初始化钩子
# ============================================================================

def initialize_skills_system(tools: List[Union[StructuredTool, BaseTool]]) -> None:
    """初始化技能系统

    应在系统启动时调用，迁移并注册所有工具。

    Args:
        tools: 原始工具列表
    """
    print("=" * 70)
    print("🚀 初始化技能系统")
    print("=" * 70)

    # 迁移和注册
    migrated_skills = migrate_and_register_tools(tools)

    # 打印摘要
    print(f"\n📊 迁移摘要:")
    print(f"  原始工具数: {len(tools)}")
    print(f"  成功迁移: {len(migrated_skills)}")
    print(f"  已注册技能: {GLOBAL_SKILLS_REGISTRY.count()}")

    if GLOBAL_SKILLS_REGISTRY.count() > 0:
        print(f"\n✅ 技能系统初始化成功！")
    else:
        print(f"\n⚠️  警告: 没有技能被注册")

    print("=" * 70)


# ============================================================================
# 便捷函数
# ============================================================================

def get_skill_info(skill_id: str) -> dict:
    """获取技能信息

    Args:
        skill_id: 技能ID

    Returns:
        技能信息字典
    """
    skill = GLOBAL_SKILLS_REGISTRY.get(skill_id)
    if skill is None:
        return {"error": f"技能 '{skill_id}' 不存在"}

    return {
        "id": skill.id,
        "name": skill.name,
        "name_en": skill.name_en,
        "category": skill.category,
        "description": skill.description,
        "difficulty": skill.metadata.get_difficulty_stars(),
        "cost": skill.metadata.computational_cost,
        "dependencies": skill.metadata.dependencies,
        "use_cases": skill.metadata.use_cases,
    }


def list_all_skills() -> List[dict]:
    """列出所有技能的基本信息

    Returns:
        技能信息列表
    """
    return [
        {
            "id": skill.id,
            "name": skill.name,
            "category": skill.category,
            "description": skill.description,
        }
        for skill in GLOBAL_SKILLS_REGISTRY.get_all()
    ]


def print_skills_summary() -> None:
    """打印技能摘要"""
    GLOBAL_SKILLS_REGISTRY.print_summary()


__all__ = [
    "GLOBAL_SKILLS_REGISTRY",
    "migrate_and_register_tools",
    "get_all_skills",
    "get_all_tools_for_agent",
    "execute_skill_by_id",
    "initialize_skills_system",
    "get_skill_info",
    "list_all_skills",
    "print_skills_summary",
]
