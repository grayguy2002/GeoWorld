"""Define the state structures for the agent."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence

from langchain_core.messages import AnyMessage
from langgraph.graph import add_messages
from langgraph.managed import IsLastStep
from typing_extensions import Annotated


@dataclass
class InputState:
    """Defines the input state for the agent, representing a narrower interface to the outside world.

    This class is used to define the initial state and structure of incoming data.
    """

    messages: Annotated[Sequence[AnyMessage], add_messages] = field(
        default_factory=list
    )
    """
    Messages tracking the primary execution state of the agent.

    Typically accumulates a pattern of:
    1. HumanMessage - user input
    2. AIMessage with .tool_calls - agent picking tool(s) to use to collect information
    3. ToolMessage(s) - the responses (or errors) from the executed tools
    4. AIMessage without .tool_calls - agent responding in unstructured format to the user
    5. HumanMessage - user responds with the next conversational turn

    Steps 2-5 may repeat as needed.

    The `add_messages` annotation ensures that new messages are merged with existing ones,
    updating by ID to maintain an "append-only" state unless a message with the same ID is provided.
    """


@dataclass
class State(InputState):
    """Represents the complete state of the agent, extending InputState with additional attributes.

    This class can be used to store any information needed throughout the agent's lifecycle.
    """

    is_last_step: IsLastStep = field(default=False)
    """
    Indicates whether the current step is the last one before the graph raises an error.

    This is a 'managed' variable, controlled by the state machine rather than user code.
    It is set to 'True' when the step count reaches recursion_limit - 1.
    """

    # ========================================================================
    # Phase 6.1: 智能化扩展字段
    # ========================================================================

    selected_tools: List[str] = field(default_factory=list)
    """
    智能选择的工具名称列表（Phase 8）

    记录当前对话轮次中被动态选择的工具。这些工具是基于用户查询内容和
    对话历史，通过专门的LLM（LLMToolSelector）智能推荐的。

    示例: ["gravity_field_modeling", "visualize_seismic_gather"]
    """

    performance_metrics: Dict[str, Any] = field(default_factory=dict)
    """
    性能指标追踪

    记录Agent执行过程中的性能数据，用于监控、优化和向用户展示。

    典型字段:
    - last_response_time: float - 最近一次响应的时间（秒）
    - total_tokens: int - 使用的token总数
    - selected_tools_count: int - 选择的工具数量
    - tools_invoked: int - 实际调用的工具数量
    - timestamp: str - 记录时间戳

    示例: {"last_response_time": 1.23, "total_tokens": 456, "tools_invoked": 2}
    """

    tool_selection_reason: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    """
    工具选择原因和相关度分数

    记录每个被选择工具的推荐理由和相关度评分，用于向用户解释
    为什么选择了这些工具，提高系统透明度。

    结构: {tool_name: {"score": 0.95, "reason": "匹配类别: GRAVITY"}}

    示例: {
        "gravity_field_modeling": {
            "score": 0.95,
            "reason": "查询包含关键词'重力'和'异常'，匹配GRAVITY类别"
        }
    }
    """

    # ========================================================================
    # Phase 9.4: 工具链推荐支持
    # ========================================================================

    executed_tool_ids: List[str] = field(default_factory=list)
    """
    已执行工具ID历史记录（Phase 9.4）

    用于工作流依赖检查和工具链推荐。记录执行过的工具ID，按时间顺序。

    示例: ["velocity_model_builder", "seismic_forward_1d"]
    """

    # ========================================================================
    # 工作流编排支持（Workflow Orchestration）
    # ========================================================================

    current_workflow_id: str = field(default="")
    """
    当前执行的工作流 ID

    当用户请求被识别为预定义工作流时，记录正在执行的工作流标识符。
    空字符串表示当前不在工作流模式。

    示例: "seismic_forward_1d_workflow"
    """

    workflow_artifacts: Dict[str, str] = field(default_factory=dict)
    """
    工作流步骤的 Artifact 映射

    记录每个工作流步骤产生的 Artifact ID，用于步骤间数据传递。
    Key 是步骤 ID，Value 是 Artifact ID。

    示例: {
        "step_1_velocity": "velocity_model_builder_20251130_120000_abc123",
        "step_2_density": "density_model_builder_20251130_120001_def456"
    }
    """

    context_summaries: List[str] = field(default_factory=list)
    """
    上下文摘要列表

    存储每个工作流步骤的简短摘要，用于生成精简的对话上下文。
    替代完整的工具输出，大幅减少 Token 消耗。

    示例: [
        "步骤1: 3层速度模型 (2000-4000 m/s)",
        "步骤2: 密度模型 (2.1-2.5 g/cm³)",
        "步骤3: 质量检查 PASS"
    ]
    """

    workflow_current_step: int = field(default=0)
    """
    当前工作流步骤索引

    记录工作流执行到哪一步，从 0 开始。
    用于进度显示和错误恢复。
    """

    workflow_error_action: str = field(default="")
    """
    工作流错误时用户选择的操作

    当工作流步骤失败时，记录用户选择的操作：
    - "continue": 继续执行
    - "abort": 中止工作流
    - "retry": 重试当前步骤
    - "": 等待用户决定
    """

    workflow_extracted_params: Dict[str, Any] = field(default_factory=dict)
    """
    从用户查询中提取的工作流参数

    由 intent_router 通过 LLM 智能提取的参数，传递给工作流执行器。
    相比正则表达式提取，LLM 提取更准确且能理解语义。

    示例: {
        "layer_velocities": [2000, 3000, 4000],
        "layer_thicknesses": [100, 200, 300],
        "source_frequency": 30,
        "n_receivers": 5
    }
    """

    # Additional attributes can be added here as needed.
    # Common examples include:
    # retrieved_documents: List[Document] = field(default_factory=list)
    # extracted_entities: Dict[str, Any] = field(default_factory=dict)
    # api_connections: Dict[str, Any] = field(default_factory=dict)
