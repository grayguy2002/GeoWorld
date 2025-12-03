"""技能注册表

提供技能的注册、查询、搜索、推荐等功能。

主要组件:
- SkillRegistry: 核心注册表类
- AvailabilityStatus: 技能可用性状态
- RegistryStats: 注册表统计信息
"""

import json
import importlib.util
from pathlib import Path
from typing import List, Dict, Optional, Any, Callable
from collections import defaultdict
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

from .metadata import SkillMetadata, SkillCategory, ComputationalCost


class AvailabilityStatus(BaseModel):
    """技能可用性状态"""

    skill_id: str = Field(description="技能ID")
    available: bool = Field(description="是否可用")
    missing_deps: List[str] = Field(
        default_factory=list,
        description="缺失的依赖包"
    )
    optional_missing_deps: List[str] = Field(
        default_factory=list,
        description="缺失的可选依赖包"
    )
    error_message: Optional[str] = Field(
        default=None,
        description="错误信息"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "skill_id": "seismic_forward",
                "available": False,
                "missing_deps": ["scipy", "obspy"],
                "optional_missing_deps": ["matplotlib"],
                "error_message": "缺少必需依赖包"
            }
        }
    )


class RegistryStats(BaseModel):
    """注册表统计信息"""

    total_skills: int = Field(description="技能总数")
    by_category: Dict[str, int] = Field(
        default_factory=dict,
        description="按类别统计"
    )
    by_difficulty: Dict[int, int] = Field(
        default_factory=dict,
        description="按难度统计"
    )
    by_cost: Dict[str, int] = Field(
        default_factory=dict,
        description="按计算成本统计"
    )
    available_count: int = Field(
        default=0,
        description="可用技能数"
    )
    unavailable_count: int = Field(
        default=0,
        description="不可用技能数"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total_skills": 10,
                "by_category": {"seismic": 4, "gravity": 3},
                "by_difficulty": {1: 2, 2: 5, 3: 3},
                "by_cost": {"low": 3, "medium": 5, "high": 2},
                "available_count": 8,
                "unavailable_count": 2
            }
        }
    )


class SkillRegistry:
    """技能注册表

    提供技能的集中管理、查询、搜索和推荐功能。

    示例:
        >>> registry = SkillRegistry()
        >>> registry.register(metadata)
        >>> skill = registry.get("skill_id")
        >>> skills = registry.get_by_category(SkillCategory.SEISMIC)
    """

    def __init__(self):
        """初始化注册表"""
        self._skills: Dict[str, SkillMetadata] = {}
        self._category_index: Dict[str, List[str]] = defaultdict(list)
        self._availability_cache: Dict[str, AvailabilityStatus] = {}

    # ===================================================================
    # 基础操作
    # ===================================================================

    def register(self, metadata: SkillMetadata) -> None:
        """注册技能

        Args:
            metadata: 技能元数据

        Raises:
            ValueError: 如果技能ID已存在
        """
        if metadata.id in self._skills:
            raise ValueError(f"技能 '{metadata.id}' 已注册")

        # 存储元数据
        self._skills[metadata.id] = metadata

        # 更新类别索引
        self._category_index[metadata.category].append(metadata.id)

        # 清除可用性缓存
        if metadata.id in self._availability_cache:
            del self._availability_cache[metadata.id]

    def unregister(self, skill_id: str) -> None:
        """注销技能

        Args:
            skill_id: 技能ID

        Raises:
            KeyError: 如果技能不存在
        """
        if skill_id not in self._skills:
            raise KeyError(f"技能 '{skill_id}' 不存在")

        metadata = self._skills[skill_id]

        # 从类别索引中移除
        self._category_index[metadata.category].remove(skill_id)

        # 删除元数据
        del self._skills[skill_id]

        # 清除可用性缓存
        if skill_id in self._availability_cache:
            del self._availability_cache[skill_id]

    def get(self, skill_id: str) -> Optional[SkillMetadata]:
        """获取技能元数据

        Args:
            skill_id: 技能ID

        Returns:
            技能元数据，如果不存在则返回 None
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

    def count(self) -> int:
        """获取已注册技能总数

        Returns:
            技能总数
        """
        return len(self._skills)

    def get_all(self) -> List[SkillMetadata]:
        """获取所有已注册技能

        Returns:
            所有技能元数据列表
        """
        return list(self._skills.values())

    def clear(self) -> None:
        """清空注册表"""
        self._skills.clear()
        self._category_index.clear()
        self._availability_cache.clear()

    # ===================================================================
    # 查询操作
    # ===================================================================

    def get_by_category(self, category: SkillCategory) -> List[SkillMetadata]:
        """按类别获取技能

        Args:
            category: 技能类别

        Returns:
            该类别的所有技能
        """
        # 处理枚举或字符串
        category_value = category.value if isinstance(category, SkillCategory) else category
        skill_ids = self._category_index.get(category_value, [])
        return [self._skills[skill_id] for skill_id in skill_ids]

    def filter(self, **criteria) -> List[SkillMetadata]:
        """按条件过滤技能

        支持的条件:
        - category: 技能类别
        - difficulty_level: 难度等级
        - computational_cost: 计算成本
        - mcp_enabled: 是否启用MCP

        Args:
            **criteria: 过滤条件

        Returns:
            匹配条件的技能列表

        示例:
            >>> registry.filter(difficulty_level=2)
            >>> registry.filter(category=SkillCategory.SEISMIC, difficulty_level=1)
        """
        results = list(self._skills.values())

        for key, value in criteria.items():
            if key == "category":
                # 处理枚举
                value = value.value if isinstance(value, SkillCategory) else value
            elif key == "computational_cost":
                # 处理枚举
                value = value.value if isinstance(value, ComputationalCost) else value

            results = [
                skill for skill in results
                if getattr(skill, key, None) == value
            ]

        return results

    def search(self, query: str, fields: Optional[List[str]] = None) -> List[SkillMetadata]:
        """搜索技能

        在指定字段中搜索包含查询字符串的技能（不区分大小写）。

        Args:
            query: 搜索关键词
            fields: 搜索字段列表，默认为 ["name", "name_en", "short_description", "detailed_description"]

        Returns:
            匹配的技能列表
        """
        if fields is None:
            fields = ["name", "name_en", "short_description", "detailed_description"]

        query_lower = query.lower()
        results = []

        for skill in self._skills.values():
            for field in fields:
                value = getattr(skill, field, None)
                if value and query_lower in str(value).lower():
                    results.append(skill)
                    break  # 避免重复添加

        return results

    def search_by_tags(self, tags: List[str]) -> List[SkillMetadata]:
        """按标签搜索技能

        查找 use_cases 中包含任一标签的技能。

        Args:
            tags: 标签列表

        Returns:
            匹配的技能列表
        """
        tags_lower = [tag.lower() for tag in tags]
        results = []

        for skill in self._skills.values():
            use_cases_lower = [case.lower() for case in skill.use_cases]
            if any(tag in use_case for tag in tags_lower for use_case in use_cases_lower):
                results.append(skill)

        return results

    # ===================================================================
    # 依赖管理
    # ===================================================================

    def check_availability(self, skill_id: str, use_cache: bool = True) -> AvailabilityStatus:
        """检查技能可用性（依赖包是否已安装）

        Args:
            skill_id: 技能ID
            use_cache: 是否使用缓存

        Returns:
            可用性状态

        Raises:
            KeyError: 如果技能不存在
        """
        if skill_id not in self._skills:
            raise KeyError(f"技能 '{skill_id}' 不存在")

        # 检查缓存
        if use_cache and skill_id in self._availability_cache:
            return self._availability_cache[skill_id]

        metadata = self._skills[skill_id]
        missing_deps = []
        optional_missing = []

        # 检查必需依赖
        for dep in metadata.dependencies:
            if not self._is_package_installed(dep):
                missing_deps.append(dep)

        # 检查可选依赖
        for dep in metadata.optional_dependencies:
            if not self._is_package_installed(dep):
                optional_missing.append(dep)

        # 构建状态
        available = len(missing_deps) == 0
        error_msg = None if available else f"缺少必需依赖: {', '.join(missing_deps)}"

        status = AvailabilityStatus(
            skill_id=skill_id,
            available=available,
            missing_deps=missing_deps,
            optional_missing_deps=optional_missing,
            error_message=error_msg
        )

        # 缓存结果
        self._availability_cache[skill_id] = status

        return status

    def get_missing_dependencies(self) -> Dict[str, List[str]]:
        """获取所有技能的缺失依赖

        Returns:
            字典，key为技能ID，value为缺失的依赖包列表
        """
        result = {}

        for skill_id in self._skills.keys():
            status = self.check_availability(skill_id)
            if not status.available:
                result[skill_id] = status.missing_deps

        return result

    @staticmethod
    def _is_package_installed(package_name: str) -> bool:
        """检查包是否已安装

        Args:
            package_name: 包名

        Returns:
            是否已安装
        """
        spec = importlib.util.find_spec(package_name)
        return spec is not None

    # ===================================================================
    # 推荐系统
    # ===================================================================

    def get_related(self, skill_id: str, max_results: int = 5) -> List[SkillMetadata]:
        """获取相关技能

        基于以下因素推荐相关技能:
        1. related_skills 字段中明确指定的
        2. 同类别的技能
        3. 相似难度的技能

        Args:
            skill_id: 技能ID
            max_results: 最大返回数量

        Returns:
            相关技能列表

        Raises:
            KeyError: 如果技能不存在
        """
        if skill_id not in self._skills:
            raise KeyError(f"技能 '{skill_id}' 不存在")

        metadata = self._skills[skill_id]
        related = []

        # 1. 明确指定的相关技能
        for related_id in metadata.related_skills:
            if related_id in self._skills and related_id != skill_id:
                related.append(self._skills[related_id])

        # 2. 同类别技能
        same_category = [
            skill for skill in self.get_by_category(metadata.category)
            if skill.id != skill_id and skill not in related
        ]
        related.extend(same_category[:max_results - len(related)])

        # 3. 相似难度（如果还没达到上限）
        if len(related) < max_results:
            similar_difficulty = [
                skill for skill in self._skills.values()
                if skill.id != skill_id
                and skill not in related
                and abs(skill.difficulty_level - metadata.difficulty_level) <= 1
            ]
            related.extend(similar_difficulty[:max_results - len(related)])

        return related[:max_results]

    def recommend_for_task(
        self,
        task_description: str,
        max_difficulty: int = 5,
        max_cost: Optional[ComputationalCost] = None,
        max_results: int = 5
    ) -> List[SkillMetadata]:
        """为任务推荐合适的技能

        Args:
            task_description: 任务描述
            max_difficulty: 最大难度等级
            max_cost: 最大计算成本
            max_results: 最大返回数量

        Returns:
            推荐的技能列表
        """
        # 先搜索相关技能
        candidates = self.search(task_description)

        # 按难度过滤
        candidates = [
            skill for skill in candidates
            if skill.difficulty_level <= max_difficulty
        ]

        # 按成本过滤
        if max_cost:
            cost_order = {
                ComputationalCost.LOW: 0,
                ComputationalCost.MEDIUM: 1,
                ComputationalCost.HIGH: 2,
                ComputationalCost.VERY_HIGH: 3
            }
            max_cost_value = max_cost.value if isinstance(max_cost, ComputationalCost) else max_cost
            max_cost_level = cost_order.get(ComputationalCost(max_cost_value), 3)

            candidates = [
                skill for skill in candidates
                if cost_order.get(ComputationalCost(skill.computational_cost), 3) <= max_cost_level
            ]

        # 按难度和成本排序（优先简单和快速的）
        candidates.sort(key=lambda s: (s.difficulty_level, s.computational_cost))

        return candidates[:max_results]

    # ===================================================================
    # 持久化
    # ===================================================================

    def save(self, filepath: str) -> None:
        """保存注册表到JSON文件

        Args:
            filepath: 文件路径
        """
        data = {
            "version": "1.0.0",
            "saved_at": datetime.now().isoformat(),
            "skills": [skill.model_dump(mode='json') for skill in self._skills.values()]
        }

        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, filepath: str) -> 'SkillRegistry':
        """从JSON文件加载注册表

        Args:
            filepath: 文件路径

        Returns:
            加载的注册表实例
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)

        registry = cls()

        for skill_data in data.get("skills", []):
            metadata = SkillMetadata.model_validate(skill_data)
            registry.register(metadata)

        return registry

    # ===================================================================
    # 统计和可视化
    # ===================================================================

    def get_statistics(self) -> RegistryStats:
        """获取注册表统计信息

        Returns:
            统计信息
        """
        by_category = {}
        by_difficulty = {}
        by_cost = {}
        available = 0
        unavailable = 0

        for skill in self._skills.values():
            # 按类别统计
            by_category[skill.category] = by_category.get(skill.category, 0) + 1

            # 按难度统计
            by_difficulty[skill.difficulty_level] = by_difficulty.get(skill.difficulty_level, 0) + 1

            # 按成本统计
            by_cost[skill.computational_cost] = by_cost.get(skill.computational_cost, 0) + 1

            # 可用性统计
            status = self.check_availability(skill.id)
            if status.available:
                available += 1
            else:
                unavailable += 1

        return RegistryStats(
            total_skills=len(self._skills),
            by_category=by_category,
            by_difficulty=by_difficulty,
            by_cost=by_cost,
            available_count=available,
            unavailable_count=unavailable
        )

    def print_summary(self) -> None:
        """打印注册表摘要"""
        stats = self.get_statistics()

        print("=" * 70)
        print("📊 技能注册表统计")
        print("=" * 70)
        print(f"\n总计: {stats.total_skills} 个技能")
        print(f"可用: {stats.available_count} 个 | 不可用: {stats.unavailable_count} 个")

        print("\n📁 按类别分布:")
        for category, count in sorted(stats.by_category.items()):
            print(f"  • {category:20s}: {count:2d} 个")

        print("\n⭐ 按难度分布:")
        for level in sorted(stats.by_difficulty.keys()):
            count = stats.by_difficulty[level]
            stars = "⭐" * level
            print(f"  • {stars:10s} (Level {level}): {count:2d} 个")

        print("\n⚡ 按计算成本分布:")
        for cost, count in sorted(stats.by_cost.items()):
            print(f"  • {cost:15s}: {count:2d} 个")

        print("=" * 70)
