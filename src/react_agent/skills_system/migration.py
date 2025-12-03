"""工具迁移辅助

提供工具从旧系统迁移到技能系统的辅助功能。
"""

from typing import Any, Dict, List, Optional, Union, Callable
from langchain_core.tools import StructuredTool, BaseTool
from pydantic import BaseModel

from .metadata import (
    SkillMetadata,
    SkillExample,
    SkillCategory,
    ComputationalCost,
    create_skill_metadata,
)
from .wrapper import SkillWrapper


class MigrationHelper:
    """工具迁移辅助类

    提供从现有 LangChain 工具自动生成元数据并迁移到技能系统的功能。
    """

    @staticmethod
    def create_skill_from_tool(
        tool: Union[StructuredTool, BaseTool, Callable],
        metadata: SkillMetadata
    ) -> SkillWrapper:
        """从工具和元数据创建技能

        Args:
            tool: LangChain 工具或可调用对象
            metadata: 技能元数据

        Returns:
            技能包装器
        """
        return SkillWrapper(metadata=metadata, tool=tool)

    @staticmethod
    def infer_metadata_from_tool(
        tool: Union[StructuredTool, BaseTool],
        skill_id: Optional[str] = None,
        category: SkillCategory = SkillCategory.GENERAL,
        **additional_fields
    ) -> SkillMetadata:
        """从工具推断元数据

        尝试从 LangChain 工具的属性自动生成基础元数据。

        Args:
            tool: LangChain 工具
            skill_id: 技能ID，如果不指定则使用工具名称
            category: 技能类别
            **additional_fields: 额外的元数据字段

        Returns:
            推断的技能元数据
        """
        # 提取工具基本信息
        tool_name = getattr(tool, 'name', 'unknown_tool')
        tool_description = getattr(tool, 'description', '无描述')

        # 生成 ID
        if skill_id is None:
            skill_id = tool_name

        # 生成名称（如果没有提供）
        name = additional_fields.get('name', tool_name.replace('_', ' ').title())
        name_en = additional_fields.get('name_en', tool_name.replace('_', ' ').title())

        # 创建基础示例
        examples = additional_fields.get('examples', [
            {"description": "基础使用示例", "parameters": {}}
        ])

        # 推断依赖（基于工具代码检查）
        dependencies = additional_fields.get('dependencies', [])
        dependencies = MigrationHelper._infer_dependencies(tool, dependencies)

        # 创建元数据
        return create_skill_metadata(
            id=skill_id,
            name=name,
            name_en=name_en,
            category=category,
            short_description=tool_description[:200],
            detailed_description=additional_fields.get('detailed_description', tool_description),
            use_cases=additional_fields.get('use_cases', ["通用应用"]),
            examples=examples,
            dependencies=dependencies,
            **{k: v for k, v in additional_fields.items()
               if k not in ['name', 'name_en', 'examples', 'use_cases', 'dependencies', 'detailed_description']}
        )

    @staticmethod
    def _infer_dependencies(tool: Union[StructuredTool, BaseTool], base_deps: List[str]) -> List[str]:
        """推断工具的依赖包

        Args:
            tool: 工具对象
            base_deps: 基础依赖列表

        Returns:
            完整的依赖列表
        """
        deps = set(base_deps)

        # 检查工具函数源代码中的导入（简化版）
        try:
            if hasattr(tool, 'func'):
                func = tool.func
                if hasattr(func, '__code__'):
                    # 这里可以进一步分析代码的导入语句
                    # 目前返回基础依赖
                    pass
        except:
            pass

        return list(deps) if deps else []

    @staticmethod
    def migrate_tool_list(
        tools: List[Union[StructuredTool, BaseTool]],
        metadata_map: Dict[str, SkillMetadata]
    ) -> List[SkillWrapper]:
        """批量迁移工具列表

        Args:
            tools: 工具列表
            metadata_map: 工具名称到元数据的映射

        Returns:
            技能包装器列表
        """
        skills = []

        for tool in tools:
            tool_name = getattr(tool, 'name', None)
            if tool_name is None:
                print(f"警告: 跳过无名称的工具: {tool}")
                continue

            # 获取或生成元数据
            if tool_name in metadata_map:
                metadata = metadata_map[tool_name]
            else:
                print(f"警告: 工具 '{tool_name}' 没有预定义元数据，使用自动推断")
                metadata = MigrationHelper.infer_metadata_from_tool(tool)

            # 创建技能
            skill = MigrationHelper.create_skill_from_tool(tool, metadata)
            skills.append(skill)

        return skills

    @staticmethod
    def create_metadata_template(
        skill_id: str,
        name: str,
        name_en: str,
        category: SkillCategory,
        description: str
    ) -> str:
        """生成元数据模板代码

        为手动创建元数据提供代码模板。

        Args:
            skill_id: 技能ID
            name: 中文名称
            name_en: 英文名称
            category: 技能类别
            description: 描述

        Returns:
            Python 代码字符串
        """
        template = f'''
create_skill_metadata(
    id="{skill_id}",
    name="{name}",
    name_en="{name_en}",
    category=SkillCategory.{category.name},
    short_description="{description}",
    detailed_description=\"""
    详细说明...
    \""",
    use_cases=[
        "应用场景1",
        "应用场景2"
    ],
    examples=[
        {{
            "description": "示例1",
            "parameters": {{
                "param1": "value1"
            }},
            "expected_output": "预期输出",
            "use_case": "应用场景1"
        }}
    ],
    # 可选字段
    physical_basis=["物理原理1", "物理原理2"],
    mathematical_formulation="数学公式",
    dependencies=["numpy", "scipy"],
    difficulty_level=3,
    computational_cost=ComputationalCost.MEDIUM,
    assumptions=["假设1", "假设2"],
    limitations=["局限性1"],
    references=["参考文献1"]
)
'''
        return template.strip()

    @staticmethod
    def validate_migration(
        original_tools: List[Union[StructuredTool, BaseTool]],
        migrated_skills: List[SkillWrapper]
    ) -> Dict[str, Any]:
        """验证迁移结果

        Args:
            original_tools: 原始工具列表
            migrated_skills: 迁移后的技能列表

        Returns:
            验证结果字典
        """
        results = {
            "total_tools": len(original_tools),
            "total_skills": len(migrated_skills),
            "success_count": 0,
            "failed_tools": [],
            "missing_metadata": [],
            "validation_errors": []
        }

        # 创建技能 ID 集合
        skill_ids = {skill.id for skill in migrated_skills}

        # 检查每个工具
        for tool in original_tools:
            tool_name = getattr(tool, 'name', None)
            if tool_name is None:
                results["failed_tools"].append("unnamed_tool")
                continue

            if tool_name in skill_ids:
                results["success_count"] += 1
            else:
                results["missing_metadata"].append(tool_name)

        # 验证元数据完整性
        for skill in migrated_skills:
            issues = skill.metadata.validate_completeness()
            if issues:
                results["validation_errors"].append({
                    "skill_id": skill.id,
                    "issues": issues
                })

        return results

    @staticmethod
    def print_migration_report(validation_results: Dict[str, Any]) -> None:
        """打印迁移报告

        Args:
            validation_results: 验证结果
        """
        print("=" * 70)
        print("📊 工具迁移报告")
        print("=" * 70)

        print(f"\n原始工具数: {validation_results['total_tools']}")
        print(f"成功迁移: {validation_results['success_count']}")
        print(f"迁移技能数: {validation_results['total_skills']}")

        if validation_results['failed_tools']:
            print(f"\n❌ 失败的工具 ({len(validation_results['failed_tools'])} 个):")
            for tool in validation_results['failed_tools']:
                print(f"  - {tool}")

        if validation_results['missing_metadata']:
            print(f"\n⚠️  缺少元数据的工具 ({len(validation_results['missing_metadata'])} 个):")
            for tool in validation_results['missing_metadata']:
                print(f"  - {tool}")

        if validation_results['validation_errors']:
            print(f"\n💡 元数据完整性建议:")
            for error in validation_results['validation_errors']:
                print(f"\n  技能: {error['skill_id']}")
                for issue in error['issues']:
                    print(f"    - {issue}")

        if validation_results['success_count'] == validation_results['total_tools']:
            print("\n✅ 所有工具成功迁移！")

        print("=" * 70)


def quick_migrate(
    tool: Union[StructuredTool, BaseTool],
    name: str,
    name_en: str,
    category: SkillCategory,
    description: str,
    **kwargs
) -> SkillWrapper:
    """快速迁移单个工具

    便捷函数，用于快速创建技能。

    Args:
        tool: LangChain 工具
        name: 中文名称
        name_en: 英文名称
        category: 技能类别
        description: 描述
        **kwargs: 其他元数据字段

    Returns:
        技能包装器

    示例:
        >>> skill = quick_migrate(
        ...     tool=my_tool,
        ...     name="我的技能",
        ...     name_en="My Skill",
        ...     category=SkillCategory.SEISMIC,
        ...     description="简短描述"
        ... )
    """
    tool_name = getattr(tool, 'name', 'unknown')

    metadata = create_skill_metadata(
        id=kwargs.get('id', tool_name),
        name=name,
        name_en=name_en,
        category=category,
        short_description=description,
        detailed_description=kwargs.get('detailed_description', description),
        use_cases=kwargs.get('use_cases', ["通用应用"]),
        examples=kwargs.get('examples', [{"description": "基础示例", "parameters": {}}]),
        **{k: v for k, v in kwargs.items()
           if k not in ['id', 'detailed_description', 'use_cases', 'examples']}
    )

    return SkillWrapper(metadata=metadata, tool=tool)
