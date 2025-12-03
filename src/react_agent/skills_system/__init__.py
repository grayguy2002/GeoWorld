"""GeoWorld 技能系统

基于 claude-scientific-skills 设计理念的模块化技能管理系统。

主要组件:
- metadata: 技能元数据模型
- registry: 技能注册和发现
- wrapper: 技能包装器
- migration: 工具迁移辅助

版本: 3.0.0
"""

from .metadata import (
    SkillCategory,
    ComputationalCost,
    SkillExample,
    SkillMetadata,
    SkillBundle,
    create_skill_metadata,
)

from .registry import (
    SkillRegistry,
    AvailabilityStatus,
    RegistryStats,
)

from .wrapper import (
    SkillWrapper,
    ExecutableSkillRegistry,
)

from .migration import (
    MigrationHelper,
    quick_migrate,
)

from .integration import (
    GLOBAL_SKILLS_REGISTRY,
    initialize_skills_system,
    get_all_skills,
    get_all_tools_for_agent,
    execute_skill_by_id,
    get_skill_info,
    list_all_skills,
    print_skills_summary,
)

from .agent_integration import (
    DependencyChecker,
    prepare_tools_for_agent,
    select_tools_for_query,
    get_tools_for_query,
)

from .llm_tool_selector import (
    LLMToolSelector,
    select_tools_with_llm,
)

from .cli_skills_commands import (
    handle_skills_command,
    cmd_skills_list,
    cmd_skills_search,
    cmd_skills_info,
    cmd_skills_check,
    cmd_skills_recommend,
    cmd_skills_categories,
    cmd_skills_help,
)

from .recommender_v2 import (
    ImprovedRecommender,
)

# Backward compatibility alias for run_cli.py
ContextAwareRecommender = ImprovedRecommender

__version__ = "8.0.0"  # Phase 8: LLM Tool Selection
__all__ = [
    # Metadata
    "SkillCategory",
    "ComputationalCost",
    "SkillExample",
    "SkillMetadata",
    "SkillBundle",
    "create_skill_metadata",
    # Registry
    "SkillRegistry",
    "AvailabilityStatus",
    "RegistryStats",
    # Wrapper
    "SkillWrapper",
    "ExecutableSkillRegistry",
    # Migration
    "MigrationHelper",
    "quick_migrate",
    # Integration
    "GLOBAL_SKILLS_REGISTRY",
    "initialize_skills_system",
    "get_all_skills",
    "get_all_tools_for_agent",
    "execute_skill_by_id",
    "get_skill_info",
    "list_all_skills",
    "print_skills_summary",
    # Agent Integration (Phase 8)
    "DependencyChecker",
    "prepare_tools_for_agent",
    "select_tools_for_query",
    "get_tools_for_query",
    # Phase 8: LLM Tool Selection
    "LLMToolSelector",
    "select_tools_with_llm",
    # CLI Skills Commands (Phase 4)
    "handle_skills_command",
    "cmd_skills_list",
    "cmd_skills_search",
    "cmd_skills_info",
    "cmd_skills_check",
    "cmd_skills_recommend",
    "cmd_skills_categories",
    "cmd_skills_help",
    # Recommender System (Phase 6.2)
    "ImprovedRecommender",
    "ContextAwareRecommender",  # Alias for backward compatibility
]
