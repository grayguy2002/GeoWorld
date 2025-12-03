"""
Orchestration Module for GeoWorld V2

Workflow orchestration module: provides task routing, workflow definitions,
and execution engine.

Components:
- artifact_storage: Artifact storage system
- workflow_definitions: Workflow definitions and schemas
- intent_router: Task intent classifier (Phase 2)
- workflow_executor: Workflow execution engine (Phase 3)
"""

from .artifact_storage import (
    Artifact,
    ArtifactStorage,
    get_artifact_storage,
    reset_artifact_storage,
)
from .intent_router import (
    IntentClassificationResult,
    IntentRouter,
    TASK_CATEGORY_DESCRIPTIONS,
    classify_intent,
    should_use_workflow,
)
from .workflow_definitions import (
    # Enums
    TaskCategory,
    # Schema base class
    StepDataSchema,
    # Output schemas
    VelocityModelOutput,
    DensityModelOutput,
    SeismogramOutput,
    QualityCheckOutput,
    VisualizationOutput,
    TraceAnalysisOutput,
    SimulationValidationOutput,
    # Workflow definitions
    WorkflowStep,
    WorkflowDefinition,
    # Predefined workflows
    SEISMIC_FORWARD_1D_WORKFLOW,
    NMO_CORRECTION_WORKFLOW,
    # Registry functions
    WORKFLOW_REGISTRY,
    get_workflow,
    get_workflow_by_category,
    list_workflows,
    register_workflow,
    # Schema mapping
    SCHEMA_TYPE_MAP,
    get_schema_class,
)
from .workflow_executor import (
    # Enums
    StepStatus,
    WorkflowStatus,
    ErrorAction,
    # Data classes
    StepResult,
    WorkflowResult,
    # Tool registry
    ToolRegistry,
    get_tool_registry,
    reset_tool_registry,
    # Executor
    WorkflowExecutor,
    # Convenience functions
    execute_workflow,
    get_workflow_context_summary,
    # Callback type
    ProgressCallback,
    default_progress_callback,
)

__all__ = [
    # Artifact Storage
    "Artifact",
    "ArtifactStorage",
    "get_artifact_storage",
    "reset_artifact_storage",
    # Intent Router
    "IntentClassificationResult",
    "IntentRouter",
    "TASK_CATEGORY_DESCRIPTIONS",
    "classify_intent",
    "should_use_workflow",
    # Task Category
    "TaskCategory",
    # Schema
    "StepDataSchema",
    "VelocityModelOutput",
    "DensityModelOutput",
    "SeismogramOutput",
    "QualityCheckOutput",
    "VisualizationOutput",
    "TraceAnalysisOutput",
    "SimulationValidationOutput",
    # Workflow Definitions
    "WorkflowStep",
    "WorkflowDefinition",
    "SEISMIC_FORWARD_1D_WORKFLOW",
    "NMO_CORRECTION_WORKFLOW",
    "WORKFLOW_REGISTRY",
    "get_workflow",
    "get_workflow_by_category",
    "list_workflows",
    "register_workflow",
    "SCHEMA_TYPE_MAP",
    "get_schema_class",
    # Workflow Executor
    "StepStatus",
    "WorkflowStatus",
    "ErrorAction",
    "StepResult",
    "WorkflowResult",
    "ToolRegistry",
    "get_tool_registry",
    "reset_tool_registry",
    "WorkflowExecutor",
    "execute_workflow",
    "get_workflow_context_summary",
    "ProgressCallback",
    "default_progress_callback",
]
