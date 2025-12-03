"""GeoWorld 技能元数据系统

基于 claude-scientific-skills 设计理念，为每个工具提供丰富的元数据。

设计原则:
1. 自包含 - 每个技能元数据包含完整的描述信息
2. 可发现 - 支持按类别、难度、应用场景搜索
3. 可扩展 - 支持自定义字段和扩展
4. MCP 兼容 - 可通过 MCP 协议暴露

作者: GeoWorld Team
版本: 1.0.0
"""

from __future__ import annotations
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, ConfigDict
from enum import Enum
from datetime import datetime


# ============================================================================
# 枚举类型定义
# ============================================================================

class SkillCategory(str, Enum):
    """技能类别枚举

    将地球物理方法按学科分类，便于组织和检索。
    """
    SEISMIC = "seismic"                   # 地震勘探
    GRAVITY = "gravity"                   # 重力勘探
    MAGNETIC = "magnetic"                 # 磁法勘探
    ELECTROMAGNETIC = "electromagnetic"    # 电磁法
    DATA_PROCESSING = "data_processing"   # 数据处理
    VISUALIZATION = "visualization"       # 可视化
    KNOWLEDGE = "knowledge"               # 知识检索
    GENERAL = "general"                   # 通用工具


class ComputationalCost(str, Enum):
    """计算成本枚举

    估算技能执行的时间成本，帮助用户选择合适的方法。
    """
    LOW = "low"          # < 1s，适合实时交互
    MEDIUM = "medium"    # 1-10s，正常计算任务
    HIGH = "high"        # 10-60s，需要等待
    VERY_HIGH = "very_high"  # > 60s，长时间计算


# ============================================================================
# 数据模型定义
# ============================================================================

class SkillExample(BaseModel):
    """技能使用示例

    提供具体的参数示例和期望输出，帮助用户快速上手。
    """
    description: str = Field(
        description="示例描述，说明这个示例解决什么问题"
    )
    parameters: Dict[str, Any] = Field(
        description="参数示例，JSON 格式的完整参数集"
    )
    expected_output: Optional[str] = Field(
        None,
        description="期望输出描述，告诉用户应该看到什么结果"
    )
    use_case: Optional[str] = Field(
        None,
        description="应用场景，说明这个示例适用于什么情况"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "description": "三层水平层状模型正演",
                "parameters": {
                    "velocity_model": "2000,3000,4000",
                    "source_depth": 1.0,
                    "offset_range": "0,5,0.1"
                },
                "expected_output": "生成时距曲线图和合成地震记录",
                "use_case": "层状沉积盆地勘探场景"
            }
        }
    )


class SkillMetadata(BaseModel):
    """技能元数据 - 核心模型

    包含技能的完整描述信息，支持智能检索、文档生成和 MCP 暴露。

    设计参考:
    - claude-scientific-skills 的技能描述格式
    - LangChain Tool 的元数据规范
    - MCP 协议的工具定义要求
    """

    # ========================================================================
    # 基本信息
    # ========================================================================

    id: str = Field(
        description="技能唯一标识符，使用 snake_case 命名，如 'seismic_forward_modeling'"
    )
    name: str = Field(
        description="技能名称（中文），简洁明确，如 '地震波形正演模拟'"
    )
    name_en: str = Field(
        description="技能名称（英文），用于国际化和 MCP 暴露"
    )
    category: SkillCategory = Field(
        description="技能类别，用于分类和过滤"
    )

    # ========================================================================
    # 描述信息
    # ========================================================================

    short_description: str = Field(
        description="简短描述（1-2句话），用于列表展示和快速理解",
        max_length=200
    )
    detailed_description: str = Field(
        description="详细描述（多段落），包含方法原理、适用场景、主要功能等"
    )

    # ========================================================================
    # 物理/理论背景
    # ========================================================================

    physical_basis: Optional[List[str]] = Field(
        None,
        description="物理原理基础，如 ['费马原理', '波动方程', '惠更斯原理']"
    )
    mathematical_formulation: Optional[str] = Field(
        None,
        description="数学表达式，如 't(x) = sqrt(t0^2 + x^2/v^2)'，支持 LaTeX"
    )

    # ========================================================================
    # 使用信息
    # ========================================================================

    use_cases: List[str] = Field(
        description="典型应用场景列表，帮助用户判断是否适用",
        min_length=1
    )
    examples: List[SkillExample] = Field(
        description="使用示例，至少提供一个典型示例",
        min_length=1
    )

    # ========================================================================
    # 技术要求
    # ========================================================================

    dependencies: List[str] = Field(
        default_factory=list,
        description="Python 依赖包列表，如 ['numpy', 'matplotlib', 'scipy']"
    )
    optional_dependencies: List[str] = Field(
        default_factory=list,
        description="可选依赖包，用于增强功能但非必需"
    )

    # ========================================================================
    # 性能指标
    # ========================================================================

    computational_cost: ComputationalCost = Field(
        ComputationalCost.MEDIUM,
        description="计算成本估计，帮助用户预估执行时间"
    )
    difficulty_level: int = Field(
        default=3,
        ge=1,
        le=5,
        description="难度等级: 1(初学者)-5(专家)，影响推荐和排序"
    )

    # ========================================================================
    # 质量控制
    # ========================================================================

    assumptions: List[str] = Field(
        default_factory=list,
        description="方法假设条件，如 ['水平层状介质', '小炮检距假设']"
    )
    limitations: List[str] = Field(
        default_factory=list,
        description="方法局限性，如 ['不适用于复杂构造', '速度横向变化大时失效']"
    )
    quality_metrics: List[str] = Field(
        default_factory=list,
        description="质量指标，如 ['残余时差 < 4ms', 'SNR提升 > 3dB']"
    )

    # ========================================================================
    # 参考资料
    # ========================================================================

    references: List[str] = Field(
        default_factory=list,
        description="学术参考文献，格式: '作者 (年份). 书名/论文. 出版社/期刊.'"
    )
    related_skills: List[str] = Field(
        default_factory=list,
        description="相关技能 ID 列表，用于推荐和工作流组合"
    )
    related_knowledge: List[str] = Field(
        default_factory=list,
        description="关联的知识库条目 ID，支持深度学习"
    )

    # ========================================================================
    # 元信息
    # ========================================================================

    version: str = Field(
        default="1.0.0",
        description="技能版本号，遵循语义化版本规范"
    )
    author: str = Field(
        default="GeoWorld Team",
        description="技能作者或维护者"
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="创建时间"
    )
    updated_at: datetime = Field(
        default_factory=datetime.now,
        description="最后更新时间"
    )

    # ========================================================================
    # MCP 兼容字段
    # ========================================================================

    mcp_tool_name: Optional[str] = Field(
        None,
        description="MCP 工具名称，如 'geoworld_seismic_forward_modeling'"
    )
    mcp_enabled: bool = Field(
        default=True,
        description="是否通过 MCP 协议暴露给外部平台"
    )

    # ========================================================================
    # 配置
    # ========================================================================

    model_config = ConfigDict(
        use_enum_values=True,
        json_schema_extra={
            "example": {
                "id": "seismic_forward_modeling",
                "name": "地震波形正演模拟",
                "name_en": "Seismic Forward Modeling",
                "category": "seismic",
                "short_description": "基于射线理论的地震波正演计算，生成合成地震记录",
                "detailed_description": "实现层状介质中的地震波传播正演...",
                "physical_basis": ["费马原理", "射线理论", "双曲线时距关系"],
                "mathematical_formulation": "t(x) = sqrt(t₀² + x²/v²)",
                "use_cases": ["速度模型验证", "采集参数设计", "教学演示"],
                "examples": [{
                    "description": "三层模型正演",
                    "parameters": {
                        "velocity_model": "2000,3000,4000",
                        "source_depth": 1.0
                    },
                    "expected_output": "时距曲线和合成记录图",
                    "use_case": "沉积盆地勘探"
                }],
                "dependencies": ["numpy", "matplotlib"],
                "computational_cost": "medium",
                "difficulty_level": 2,
                "assumptions": ["水平层状介质", "小炮检距"],
                "limitations": ["不适用于复杂构造"],
                "references": ["Yilmaz, O. (2001). Seismic Data Analysis."],
                "version": "1.0.0"
            }
        }
    )

    # ========================================================================
    # 方法
    # ========================================================================

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return self.model_dump()

    def to_json(self, **kwargs) -> str:
        """转换为 JSON 格式"""
        return self.model_dump_json(**kwargs)

    def get_mcp_name(self) -> str:
        """获取 MCP 工具名称"""
        return self.mcp_tool_name or f"geoworld_{self.id}"

    def get_difficulty_stars(self) -> str:
        """获取难度星级表示"""
        return "⭐" * self.difficulty_level

    def validate_completeness(self) -> List[str]:
        """验证元数据完整性，返回缺失字段列表"""
        issues = []

        if not self.physical_basis:
            issues.append("建议添加 physical_basis (物理原理)")

        if not self.mathematical_formulation:
            issues.append("建议添加 mathematical_formulation (数学表达式)")

        if not self.assumptions:
            issues.append("建议添加 assumptions (方法假设)")

        if not self.limitations:
            issues.append("建议添加 limitations (方法局限性)")

        if not self.references:
            issues.append("建议添加 references (参考文献)")

        if len(self.examples) < 2:
            issues.append("建议至少提供 2 个使用示例")

        return issues


class SkillBundle(BaseModel):
    """技能包 - 一组相关技能的集合

    用于组织工作流和批量操作。
    """
    id: str = Field(description="技能包唯一标识符")
    name: str = Field(description="技能包名称")
    description: str = Field(description="技能包描述")
    skills: List[str] = Field(description="包含的技能 ID 列表")
    workflow_template: Optional[str] = Field(
        None,
        description="工作流模板，描述技能的执行顺序和依赖关系"
    )
    category: Optional[SkillCategory] = Field(
        None,
        description="技能包所属类别"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "nmo_correction_workflow",
                "name": "NMO 校正完整工作流",
                "description": "从 CMP 道集生成到 NMO 校正的完整流程",
                "skills": [
                    "simulate_seismic_cmp_gather",
                    "velocity_spectrum_analysis",
                    "apply_nmo_correction",
                    "visualize_seismic_gather"
                ],
                "workflow_template": "1. 生成/加载 CMP 道集 → 2. 速度分析 → 3. NMO 校正 → 4. 可视化对比",
                "category": "seismic"
            }
        }
    )


# ============================================================================
# 辅助函数
# ============================================================================

def create_skill_metadata(
    id: str,
    name: str,
    name_en: str,
    category: SkillCategory,
    short_description: str,
    detailed_description: str,
    use_cases: List[str],
    examples: List[Dict[str, Any]],
    **kwargs
) -> SkillMetadata:
    """快捷创建技能元数据的辅助函数

    Args:
        id: 技能 ID
        name: 中文名称
        name_en: 英文名称
        category: 技能类别
        short_description: 简短描述
        detailed_description: 详细描述
        use_cases: 应用场景列表
        examples: 示例列表（字典格式）
        **kwargs: 其他可选字段

    Returns:
        SkillMetadata 对象
    """
    # 转换示例格式
    example_objects = [
        SkillExample(**ex) if isinstance(ex, dict) else ex
        for ex in examples
    ]

    return SkillMetadata(
        id=id,
        name=name,
        name_en=name_en,
        category=category,
        short_description=short_description,
        detailed_description=detailed_description,
        use_cases=use_cases,
        examples=example_objects,
        **kwargs
    )


# ============================================================================
# 导出
# ============================================================================

__all__ = [
    # 枚举
    "SkillCategory",
    "ComputationalCost",

    # 模型
    "SkillExample",
    "SkillMetadata",
    "SkillBundle",

    # 辅助函数
    "create_skill_metadata",
]
