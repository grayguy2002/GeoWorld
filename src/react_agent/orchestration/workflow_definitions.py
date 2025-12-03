"""
Workflow Definitions and Schemas for GeoWorld V2

工作流定义模块：定义预设的地球物理工作流和数据传输 Schema。
每个工作流是一系列工具调用的有序序列，带有明确的输入输出格式。

Key Features:
- 类型化的数据传输 Schema（Pydantic）
- 预定义的工作流模板
- 工具间依赖映射
- 默认参数配置
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional, Type

from pydantic import BaseModel, Field


# =============================================================================
# 任务大类枚举
# =============================================================================

class TaskCategory(str, Enum):
    """任务大类分类"""
    SEISMIC_FORWARD_1D = "seismic_forward_1d"  # 一维地震正演
    NMO_CORRECTION = "nmo_correction"          # NMO 校正工作流
    GRAVITY_MODELING = "gravity_modeling"      # 重力建模
    KNOWLEDGE_QUERY = "knowledge_query"        # 知识查询（无工作流）
    GENERAL_TOOL_USE = "general_tool_use"      # 单工具调用
    AMBIGUOUS = "ambiguous"                    # 需要用户澄清


# =============================================================================
# 阶段间数据传输 Schema
# =============================================================================

class StepDataSchema(BaseModel):
    """工作流步骤数据 Schema 基类"""

    class Config:
        extra = "allow"  # 允许额外字段


class VelocityModelOutput(StepDataSchema):
    """速度模型输出 Schema"""
    velocities: List[float] = Field(description="各层速度 (m/s)")
    thicknesses: List[float] = Field(description="各层厚度 (m)")
    depths: List[float] = Field(description="各层顶深度 (m)")
    num_layers: int = Field(description="层数")
    artifact_id: str = Field(description="Artifact 存储引用")

    # 可选字段
    total_depth: Optional[float] = Field(default=None, description="总深度 (m)")
    grid_nx: Optional[int] = Field(default=None, description="横向网格数")
    grid_nz: Optional[int] = Field(default=None, description="纵向网格数")


class DensityModelOutput(StepDataSchema):
    """密度模型输出 Schema"""
    densities: List[float] = Field(description="各层密度 (g/cm³)")
    artifact_id: str = Field(description="Artifact 存储引用")

    # 继承速度模型信息
    velocities: Optional[List[float]] = Field(default=None, description="对应速度")
    thicknesses: Optional[List[float]] = Field(default=None, description="各层厚度")
    depths: Optional[List[float]] = Field(default=None, description="各层顶深度")


class SeismogramOutput(StepDataSchema):
    """地震记录输出 Schema"""
    time_samples: int = Field(description="时间采样点数")
    dt: float = Field(description="采样间隔 (s)")
    num_traces: int = Field(description="道数")
    artifact_id: str = Field(description="Artifact 存储引用")

    # 可选统计信息
    record_length: Optional[float] = Field(default=None, description="记录长度 (s)")
    dominant_frequency: Optional[float] = Field(default=None, description="主频 (Hz)")


class QualityCheckOutput(StepDataSchema):
    """质量检查输出 Schema"""
    status: str = Field(description="检查状态: PASS | WARNING | FAIL")
    issues: List[str] = Field(default_factory=list, description="问题列表")
    artifact_id: str = Field(description="Artifact 存储引用")

    # 详细指标
    velocity_range_ok: Optional[bool] = Field(default=None, description="速度范围是否合理")
    gradient_ok: Optional[bool] = Field(default=None, description="梯度是否合理")


class VisualizationOutput(StepDataSchema):
    """可视化输出 Schema"""
    image_path: str = Field(description="图像文件路径")
    artifact_id: str = Field(description="Artifact 存储引用")

    # 可选信息
    title: Optional[str] = Field(default=None, description="图像标题")
    colormap: Optional[str] = Field(default=None, description="使用的 colormap")


class TraceAnalysisOutput(StepDataSchema):
    """地震道分析输出 Schema"""
    first_arrival: Optional[float] = Field(default=None, description="初至时间 (s)")
    dominant_frequency: Optional[float] = Field(default=None, description="主频 (Hz)")
    max_amplitude: Optional[float] = Field(default=None, description="最大振幅")
    artifact_id: str = Field(description="Artifact 存储引用")


class SimulationValidationOutput(StepDataSchema):
    """模拟验证输出 Schema"""
    is_valid: bool = Field(description="是否有效")
    snr: Optional[float] = Field(default=None, description="信噪比")
    stability_score: Optional[float] = Field(default=None, description="稳定性评分")
    artifact_id: str = Field(description="Artifact 存储引用")


# =============================================================================
# 工作流步骤定义
# =============================================================================

class WorkflowStep(BaseModel):
    """工作流单步定义"""
    step_id: str = Field(description="步骤唯一标识")
    tool_id: str = Field(description="对应的工具 ID（skill_id）")
    description: str = Field(description="步骤描述（中文）")

    # Schema 定义
    input_schema: Optional[str] = Field(
        default=None,
        description="输入 Schema 类名（从上一步获取）"
    )
    output_schema: str = Field(description="输出 Schema 类名")

    # 输入映射：从哪个步骤获取输入
    input_mapping: Dict[str, str] = Field(
        default_factory=dict,
        description="输入参数映射: {param_name: 'step_id.field' 或 'initial.field'}"
    )

    # 默认参数
    parameter_defaults: Dict[str, Any] = Field(
        default_factory=dict,
        description="默认参数值"
    )

    # 是否可选
    optional: bool = Field(default=False, description="是否为可选步骤")


class WorkflowDefinition(BaseModel):
    """完整工作流定义"""
    workflow_id: str = Field(description="工作流唯一标识")
    name: str = Field(description="工作流名称（中文）")
    name_en: str = Field(description="工作流名称（英文）")
    description: str = Field(description="工作流描述")
    category: TaskCategory = Field(description="所属任务大类")

    # 步骤序列
    steps: List[WorkflowStep] = Field(description="工作流步骤列表")

    # 错误处理策略
    error_handling: str = Field(
        default="ask_user",
        description="错误处理: ask_user | retry_abort | skip_continue"
    )

    # 元信息
    estimated_time: str = Field(default="< 30 seconds", description="预计执行时间")
    version: str = Field(default="1.0.0", description="工作流版本")


# =============================================================================
# Schema 类型映射（用于动态解析）
# =============================================================================

SCHEMA_TYPE_MAP: Dict[str, Type[StepDataSchema]] = {
    "VelocityModelOutput": VelocityModelOutput,
    "DensityModelOutput": DensityModelOutput,
    "SeismogramOutput": SeismogramOutput,
    "QualityCheckOutput": QualityCheckOutput,
    "VisualizationOutput": VisualizationOutput,
    "TraceAnalysisOutput": TraceAnalysisOutput,
    "SimulationValidationOutput": SimulationValidationOutput,
}


def get_schema_class(schema_name: str) -> Type[StepDataSchema]:
    """根据名称获取 Schema 类"""
    if schema_name not in SCHEMA_TYPE_MAP:
        raise ValueError(f"Unknown schema: {schema_name}")
    return SCHEMA_TYPE_MAP[schema_name]


# =============================================================================
# 预定义工作流：一维地震正演（6 步标准版）
# =============================================================================

SEISMIC_FORWARD_1D_WORKFLOW = WorkflowDefinition(
    workflow_id="seismic_forward_1d_workflow",
    name="一维地震正演工作流",
    name_en="1D Seismic Forward Modeling Workflow",
    description="完整的一维地震正演分析流程：速度模型构建 → 密度模型 → 质量检查 → 可视化 → 正演模拟 → 地震道分析 → 模拟验证 → 地震记录可视化",
    category=TaskCategory.SEISMIC_FORWARD_1D,
    error_handling="ask_user",
    estimated_time="< 60 seconds",
    version="2.0.0",
    steps=[
        # Step 1: 速度模型构建
        WorkflowStep(
            step_id="step_1_velocity",
            tool_id="velocity_model_builder",
            description="创建层状速度模型",
            output_schema="VelocityModelOutput",
            input_mapping={
                "layer_velocities": "initial.layer_velocities",
                "layer_thicknesses": "initial.layer_thicknesses",
            },
            parameter_defaults={
                "layer_velocities": [2000, 3000, 4000],
                "layer_thicknesses": [100, 200, 300],
            },
        ),

        # Step 2: 密度模型构建
        WorkflowStep(
            step_id="step_2_density",
            tool_id="density_model_builder",
            description="使用 Gardner 关系生成密度模型",
            input_schema="VelocityModelOutput",
            output_schema="DensityModelOutput",
            input_mapping={
                "velocity_model_json": "step_1_velocity.artifact_id",
            },
            parameter_defaults={},
        ),

        # Step 3: 质量检查（速度和密度模型）
        WorkflowStep(
            step_id="step_3_quality",
            tool_id="model_quality_checker",
            description="检查速度和密度模型质量",
            input_schema="VelocityModelOutput",
            output_schema="QualityCheckOutput",
            input_mapping={
                "velocity_model_json": "step_1_velocity.artifact_id",
                "density_model_json": "step_2_density.artifact_id",
            },
            parameter_defaults={},
        ),

        # Step 4: 速度模型可视化
        WorkflowStep(
            step_id="step_4_viz_velocity",
            tool_id="velocity_model_plotter",
            description="可视化速度模型（jet colormap）",
            input_schema="VelocityModelOutput",
            output_schema="VisualizationOutput",
            input_mapping={
                "model_json": "step_1_velocity.artifact_id",
            },
            parameter_defaults={
                "colormap": "jet",
                "title": "速度模型",
            },
        ),

        # Step 5: 密度模型可视化
        WorkflowStep(
            step_id="step_5_viz_density",
            tool_id="velocity_model_plotter",
            description="可视化密度模型（viridis colormap）",
            input_schema="DensityModelOutput",
            output_schema="VisualizationOutput",
            input_mapping={
                "model_json": "step_2_density.artifact_id",
            },
            parameter_defaults={
                "colormap": "viridis",
                "title": "密度模型",
            },
        ),

        # Step 6: 地震正演模拟
        WorkflowStep(
            step_id="step_6_forward",
            tool_id="seismic_forward_1d",
            description="执行一维地震正演模拟",
            input_schema="VelocityModelOutput",
            output_schema="SeismogramOutput",
            input_mapping={
                "velocity_model_json": "step_1_velocity.artifact_id",
            },
            parameter_defaults={
                "source_frequency": 30,
                "n_receivers": 5,
                "record_length": 2.0,
            },
        ),

        # Step 7: 地震道特征分析
        WorkflowStep(
            step_id="step_7_trace_analysis",
            tool_id="seismic_trace_analyzer",
            description="分析第一道地震记录特征（初至时间、主频、振幅统计）",
            input_schema="SeismogramOutput",
            output_schema="TraceAnalysisOutput",
            input_mapping={
                "trace_data": "step_6_forward.artifact_id.first_trace",
                "dt": "step_6_forward.artifact_id.time_axis_dt",
            },
            parameter_defaults={
                "threshold_factor": 3.0,
            },
        ),

        # Step 8: 模拟结果验证
        WorkflowStep(
            step_id="step_8_validation",
            tool_id="simulation_quality_validator",
            description="验证模拟结果的数值稳定性和物理合理性",
            input_schema="SeismogramOutput",
            output_schema="SimulationValidationOutput",
            input_mapping={
                "simulation_result_json": "step_6_forward.artifact_id",
            },
            parameter_defaults={},
        ),

        # Step 9: 地震记录可视化
        WorkflowStep(
            step_id="step_9_viz_seismogram",
            tool_id="seismogram_plotter",
            description="可视化地震记录（wiggle图）",
            input_schema="SeismogramOutput",
            output_schema="VisualizationOutput",
            input_mapping={
                "seismogram_json": "step_6_forward.artifact_id",
            },
            parameter_defaults={
                "plot_type": "wiggle",
                "title": "合成地震记录",
            },
        ),
    ],
)


# =============================================================================
# 预定义工作流：NMO 校正
# =============================================================================

NMO_CORRECTION_WORKFLOW = WorkflowDefinition(
    workflow_id="nmo_correction_workflow",
    name="NMO 校正工作流",
    name_en="NMO Correction Workflow",
    description="NMO 动校正完整流程：CMP 道集生成 → NMO 校正 → 结果可视化",
    category=TaskCategory.NMO_CORRECTION,
    error_handling="ask_user",
    estimated_time="< 20 seconds",
    version="1.0.0",
    steps=[
        WorkflowStep(
            step_id="step_1_cmp",
            tool_id="simulate_seismic_cmp_gather",
            description="生成合成 CMP 道集",
            output_schema="SeismogramOutput",
            parameter_defaults={
                "num_traces": 24,
                "record_length": 2.0,
            },
        ),
        WorkflowStep(
            step_id="step_2_nmo",
            tool_id="apply_nmo_correction",
            description="执行 NMO 动校正",
            input_schema="SeismogramOutput",
            output_schema="SeismogramOutput",
            input_mapping={
                "cmp_gather_json": "step_1_cmp.artifact_id",
            },
            parameter_defaults={},
        ),
        WorkflowStep(
            step_id="step_3_viz",
            tool_id="visualize_seismic_gather",
            description="可视化校正前后对比",
            output_schema="VisualizationOutput",
            input_mapping={
                "original_gather": "step_1_cmp.artifact_id",
                "corrected_gather": "step_2_nmo.artifact_id",
            },
            parameter_defaults={},
        ),
    ],
)


# =============================================================================
# 工作流注册表
# =============================================================================

WORKFLOW_REGISTRY: Dict[str, WorkflowDefinition] = {
    "seismic_forward_1d_workflow": SEISMIC_FORWARD_1D_WORKFLOW,
    "nmo_correction_workflow": NMO_CORRECTION_WORKFLOW,
}


def get_workflow(workflow_id: str) -> WorkflowDefinition:
    """
    根据 ID 获取工作流定义

    Args:
        workflow_id: 工作流标识符

    Returns:
        WorkflowDefinition 对象

    Raises:
        KeyError: 工作流不存在
    """
    if workflow_id not in WORKFLOW_REGISTRY:
        raise KeyError(f"Workflow not found: {workflow_id}")
    return WORKFLOW_REGISTRY[workflow_id]


def get_workflow_by_category(category: TaskCategory) -> Optional[WorkflowDefinition]:
    """
    根据任务类别获取对应的工作流

    Args:
        category: 任务大类

    Returns:
        WorkflowDefinition 对象，如果没有对应工作流则返回 None
    """
    for workflow in WORKFLOW_REGISTRY.values():
        if workflow.category == category:
            return workflow
    return None


def list_workflows() -> List[str]:
    """列出所有可用的工作流 ID"""
    return list(WORKFLOW_REGISTRY.keys())


def register_workflow(workflow: WorkflowDefinition) -> None:
    """
    注册新的工作流

    Args:
        workflow: 要注册的工作流定义
    """
    WORKFLOW_REGISTRY[workflow.workflow_id] = workflow
