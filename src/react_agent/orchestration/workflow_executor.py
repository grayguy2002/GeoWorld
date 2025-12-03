"""
Workflow Executor - Step-by-Step Workflow Execution Engine

工作流执行器：按步骤执行预定义的工作流，
管理工具调用、数据传递和错误处理。

Key Features:
- 顺序执行工作流步骤
- 通过 Artifact Storage 进行数据传递
- 错误处理策略（询问用户）
- 进度追踪和回调

Architecture:
- WorkflowExecutor: 主执行器类
- StepResult: 单步执行结果
- WorkflowResult: 工作流执行结果
- ToolRegistry: 工具查找注册表
"""

from __future__ import annotations

import json
import sys
import traceback
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Union

from langchain_core.tools import BaseTool

from .artifact_storage import ArtifactStorage, get_artifact_storage
from .workflow_definitions import (
    WorkflowDefinition,
    WorkflowStep,
    get_workflow,
)


# =============================================================================
# Enums and Data Classes
# =============================================================================

class StepStatus(str, Enum):
    """步骤执行状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class WorkflowStatus(str, Enum):
    """工作流执行状态"""
    NOT_STARTED = "not_started"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"  # 等待用户输入


class ErrorAction(str, Enum):
    """错误处理动作"""
    ASK_USER = "ask_user"
    RETRY = "retry"
    SKIP = "skip"
    ABORT = "abort"


@dataclass
class StepResult:
    """单步执行结果"""
    step_id: str
    tool_id: str
    status: StepStatus
    artifact_id: Optional[str] = None
    summary: Optional[str] = None
    error_message: Optional[str] = None
    execution_time: float = 0.0
    input_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowResult:
    """工作流执行结果"""
    workflow_id: str
    status: WorkflowStatus
    steps_completed: int
    total_steps: int
    step_results: List[StepResult] = field(default_factory=list)
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    final_artifacts: Dict[str, str] = field(default_factory=dict)

    @property
    def is_success(self) -> bool:
        """是否成功完成"""
        return self.status == WorkflowStatus.COMPLETED

    @property
    def progress_percent(self) -> float:
        """执行进度百分比"""
        if self.total_steps == 0:
            return 0.0
        return (self.steps_completed / self.total_steps) * 100


# =============================================================================
# Tool Registry
# =============================================================================

class ToolRegistry:
    """
    工具注册表

    提供工具的注册和查找功能。
    支持从 LangChain TOOLS 列表自动注册。
    """

    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """注册单个工具"""
        self._tools[tool.name] = tool

    def register_all(self, tools: List[BaseTool]) -> None:
        """批量注册工具"""
        for tool in tools:
            self.register(tool)

    def get(self, tool_id: str) -> Optional[BaseTool]:
        """获取工具"""
        return self._tools.get(tool_id)

    def list_tools(self) -> List[str]:
        """列出所有工具名称"""
        return list(self._tools.keys())

    def has_tool(self, tool_id: str) -> bool:
        """检查工具是否存在"""
        return tool_id in self._tools


# 全局工具注册表
_GLOBAL_TOOL_REGISTRY: Optional[ToolRegistry] = None


def get_tool_registry() -> ToolRegistry:
    """获取全局工具注册表"""
    global _GLOBAL_TOOL_REGISTRY
    if _GLOBAL_TOOL_REGISTRY is None:
        _GLOBAL_TOOL_REGISTRY = ToolRegistry()
        # 自动注册 TOOLS
        try:
            from ..tools import TOOLS
            _GLOBAL_TOOL_REGISTRY.register_all(TOOLS)
        except ImportError:
            pass
    return _GLOBAL_TOOL_REGISTRY


def reset_tool_registry() -> None:
    """重置工具注册表（用于测试）"""
    global _GLOBAL_TOOL_REGISTRY
    _GLOBAL_TOOL_REGISTRY = None


# =============================================================================
# Progress Callback
# =============================================================================

ProgressCallback = Callable[[int, int, str, StepStatus], None]


def default_progress_callback(
    current_step: int,
    total_steps: int,
    step_description: str,
    status: StepStatus,
) -> None:
    """默认进度回调"""
    status_icon = {
        StepStatus.PENDING: "⏳",
        StepStatus.RUNNING: "🔄",
        StepStatus.COMPLETED: "✅",
        StepStatus.FAILED: "❌",
        StepStatus.SKIPPED: "⏭️",
    }.get(status, "❓")

    print(
        f"  {status_icon} [{current_step}/{total_steps}] {step_description}",
        file=sys.stderr,
        flush=True,
    )


# =============================================================================
# Workflow Executor
# =============================================================================

class WorkflowExecutor:
    """
    工作流执行器

    负责执行预定义的工作流，管理工具调用和数据传递。

    Usage:
        executor = WorkflowExecutor(workflow_id="seismic_forward_1d_workflow")
        result = await executor.execute(initial_params={"velocities": [2000, 3000]})
    """

    def __init__(
        self,
        workflow_id: str,
        artifact_storage: Optional[ArtifactStorage] = None,
        tool_registry: Optional[ToolRegistry] = None,
        error_action: ErrorAction = ErrorAction.ASK_USER,
        progress_callback: Optional[ProgressCallback] = None,
    ):
        """
        初始化工作流执行器

        Args:
            workflow_id: 工作流 ID
            artifact_storage: 工件存储（可选，默认使用全局实例）
            tool_registry: 工具注册表（可选，默认使用全局实例）
            error_action: 错误处理策略
            progress_callback: 进度回调函数
        """
        try:
            self.workflow = get_workflow(workflow_id)
        except KeyError:
            raise ValueError(f"Workflow not found: {workflow_id}")

        self.storage = artifact_storage or get_artifact_storage()
        self.registry = tool_registry or get_tool_registry()
        self.error_action = error_action
        self.progress_callback = progress_callback or default_progress_callback

        # 执行状态
        self.current_step_index: int = 0
        self.step_artifacts: Dict[str, str] = {}  # step_id -> artifact_id
        self.step_results: List[StepResult] = []
        self.status: WorkflowStatus = WorkflowStatus.NOT_STARTED

        # 用户输入回调（用于错误处理）
        self._user_input_callback: Optional[Callable[[str], str]] = None

    def set_user_input_callback(
        self, callback: Callable[[str], str]
    ) -> None:
        """设置用户输入回调（用于错误处理时询问用户）"""
        self._user_input_callback = callback

    async def execute(
        self,
        initial_params: Optional[Dict[str, Any]] = None,
    ) -> WorkflowResult:
        """
        执行工作流

        Args:
            initial_params: 初始参数（可被所有步骤使用作为输入值的回退）

        Returns:
            WorkflowResult 执行结果
        """
        self.status = WorkflowStatus.RUNNING
        started_at = datetime.now()
        initial_params = initial_params or {}

        # 存储初始参数作为 "initial" artifact
        if initial_params:
            initial_artifact_id = self.storage.store(
                "initial_params",
                initial_params,
                metadata={"workflow_id": self.workflow.workflow_id},
            )
            self.step_artifacts["initial"] = initial_artifact_id

        try:
            for i, step in enumerate(self.workflow.steps):
                self.current_step_index = i

                # 进度回调
                self.progress_callback(
                    i + 1,
                    len(self.workflow.steps),
                    step.description,
                    StepStatus.RUNNING,
                )

                # 执行步骤 (pass initial_params to all steps for fallback resolution)
                result = await self._execute_step(step, initial_params)
                self.step_results.append(result)

                # 进度回调（完成状态）
                self.progress_callback(
                    i + 1,
                    len(self.workflow.steps),
                    step.description,
                    result.status,
                )

                if result.status == StepStatus.FAILED:
                    # 处理错误
                    action = await self._handle_error(step, result)

                    if action == ErrorAction.ABORT:
                        self.status = WorkflowStatus.FAILED
                        return self._build_result(
                            status=WorkflowStatus.FAILED,
                            started_at=started_at,
                            error_message=result.error_message,
                        )
                    elif action == ErrorAction.SKIP:
                        continue
                    elif action == ErrorAction.RETRY:
                        # 重试一次
                        result = await self._execute_step(step, initial_params if i == 0 else {})
                        self.step_results[-1] = result
                        if result.status == StepStatus.FAILED:
                            self.status = WorkflowStatus.FAILED
                            return self._build_result(
                                status=WorkflowStatus.FAILED,
                                started_at=started_at,
                                error_message=result.error_message,
                            )

                # 存储步骤的 artifact ID
                if result.artifact_id:
                    self.step_artifacts[step.step_id] = result.artifact_id

                # ===== 新增：质量门控 =====
                # 如果是质量检查步骤，检查quality_status
                if step.tool_id == "model_quality_checker" and result.status == StepStatus.COMPLETED:
                    import sys
                    full_data = self.storage.get_full_data(result.artifact_id)
                    quality_status = full_data.get('quality_status', 'PASS')

                    if quality_status == 'FAIL':
                        issues = full_data.get('issues', [])
                        recommendation = full_data.get('recommendation', '模型存在严重问题')

                        print(f"\n⚠️ 质量检查失败：{step.description}", file=sys.stderr, flush=True)
                        print(f"检测到 {len(issues)} 个严重问题：", file=sys.stderr, flush=True)
                        for issue in issues:
                            print(f"  - {issue}", file=sys.stderr, flush=True)
                        print(f"\n建议：{recommendation}", file=sys.stderr, flush=True)

                        # 用户配置：自动中止
                        print(f"\n[ERROR_ACTION=ABORT] 质量检查失败，自动中止工作流。", file=sys.stderr, flush=True)

                        self.status = WorkflowStatus.FAILED
                        return self._build_result(
                            status=WorkflowStatus.FAILED,
                            started_at=started_at,
                            error_message=f"质量检查失败（自动中止）：{recommendation}",
                        )
                # ===== 结束质量门控 =====

            # 工作流完成
            self.status = WorkflowStatus.COMPLETED
            return self._build_result(
                status=WorkflowStatus.COMPLETED,
                started_at=started_at,
            )

        except Exception as e:
            self.status = WorkflowStatus.FAILED
            return self._build_result(
                status=WorkflowStatus.FAILED,
                started_at=started_at,
                error_message=f"Workflow execution error: {str(e)}",
            )

    async def _execute_step(
        self,
        step: WorkflowStep,
        extra_params: Dict[str, Any],
    ) -> StepResult:
        """
        执行单个步骤

        Args:
            step: 步骤定义
            extra_params: 额外参数（如初始参数）

        Returns:
            StepResult 步骤结果
        """
        start_time = datetime.now()

        # 获取工具
        tool = self.registry.get(step.tool_id)
        if tool is None:
            return StepResult(
                step_id=step.step_id,
                tool_id=step.tool_id,
                status=StepStatus.FAILED,
                error_message=f"Tool not found: {step.tool_id}",
            )

        try:
            # 解析输入参数
            input_params = self._resolve_input_mapping(step, extra_params)

            # 调用工具
            if hasattr(tool, "ainvoke"):
                raw_result = await tool.ainvoke(input_params)
            elif hasattr(tool, "invoke"):
                raw_result = tool.invoke(input_params)
            else:
                raw_result = tool.run(input_params)

            # 解析结果
            result_data = self._parse_tool_result(raw_result)

            # ===== 新增：检查工具返回的status字段 =====
            tool_status = result_data.get('status', 'success')

            if tool_status == 'error':
                # 工具报告失败
                error_message = result_data.get('error', 'Unknown error')
                error_type = result_data.get('error_type', 'ToolError')

                # 自适应错误详情
                import os
                debug_mode = os.environ.get('GEOWORLD_DEBUG', '0') == '1'

                if debug_mode:
                    # 详细模式：包含堆栈追踪
                    traceback_info = result_data.get('traceback', '')
                    full_error = f"{error_type}: {error_message}\n{traceback_info}"
                else:
                    # 简洁模式：只显示错误消息
                    full_error = f"{error_type}: {error_message}"

                return StepResult(
                    step_id=step.step_id,
                    tool_id=step.tool_id,
                    status=StepStatus.FAILED,
                    error_message=full_error,
                    execution_time=(datetime.now() - start_time).total_seconds(),
                    input_params=input_params,
                )
            # ===== 结束新增 =====

            # 存储到 artifact storage
            artifact_id = self.storage.store(
                step.tool_id,
                result_data,
                metadata={
                    "step_id": step.step_id,
                    "workflow_id": self.workflow.workflow_id,
                },
            )

            execution_time = (datetime.now() - start_time).total_seconds()

            return StepResult(
                step_id=step.step_id,
                tool_id=step.tool_id,
                status=StepStatus.COMPLETED,
                artifact_id=artifact_id,
                summary=self.storage.get_summary(artifact_id),
                execution_time=execution_time,
                input_params=input_params,
            )

        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            error_detail = f"{str(e)}\n{traceback.format_exc()}"

            return StepResult(
                step_id=step.step_id,
                tool_id=step.tool_id,
                status=StepStatus.FAILED,
                error_message=str(e),
                execution_time=execution_time,
            )

    def _resolve_input_mapping(
        self,
        step: WorkflowStep,
        extra_params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        解析输入映射

        将 input_mapping 中的引用（如 "step_1.velocities"）
        解析为实际数据。

        特殊处理：
        - 当参数名以 '_json' 结尾且值为 dict 时，自动转换为 JSON 字符串
        - 当引用 'artifact_id' 字段时，自动加载并转换完整数据

        Args:
            step: 步骤定义
            extra_params: 额外参数

        Returns:
            解析后的参数字典
        """
        resolved = {}

        for param_name, source in step.input_mapping.items():
            if "." in source:
                # 引用格式: "step_id.field"
                parts = source.split(".", 1)
                source_step_id = parts[0]
                field_name = parts[1] if len(parts) > 1 else None

                # 获取源步骤的 artifact
                artifact_id = self.step_artifacts.get(source_step_id)
                if artifact_id:
                    source_data = self.storage.get_full_data(artifact_id)

                    if field_name:
                        # 处理嵌套字段（支持多级，如 "step_1.artifact_id.data.velocities"）
                        field_parts = field_name.split(".")
                        value = source_data

                        # 特殊处理：如果第一个字段是 artifact_id，提取 results 字段
                        if field_parts[0] == "artifact_id":
                            if "results" in source_data:
                                value = source_data["results"]
                            else:
                                # 如果没有 results 字段，使用整个数据（排除 meta 字段）
                                value = {k: v for k, v in source_data.items()
                                        if k not in ["status", "interpretation", "error"]}

                            # 继续处理剩余字段（如果有）
                            field_parts = field_parts[1:]  # 跳过 "artifact_id"

                        # 遍历剩余的嵌套字段
                        for key in field_parts:
                            if isinstance(value, dict):
                                value = value.get(key)
                                if value is None:
                                    break  # 字段不存在
                            else:
                                value = None
                                break  # 不是字典，无法继续访问

                        # 如果参数名以 _json 结尾且值为 dict，转换为 JSON 字符串
                        if param_name.endswith("_json") and isinstance(value, dict):
                            value = json.dumps(value, ensure_ascii=False)

                        resolved[param_name] = value
                    else:
                        resolved[param_name] = source_data
                else:
                    # 源步骤未执行，检查 extra_params
                    if source_step_id == "initial" and param_name in extra_params:
                        resolved[param_name] = extra_params[param_name]
            else:
                # 直接值或从 extra_params 获取
                if source in extra_params:
                    resolved[param_name] = extra_params[source]
                else:
                    resolved[param_name] = source

        # 合并 parameter_defaults
        for key, value in step.parameter_defaults.items():
            if key not in resolved:
                resolved[key] = value

        # 合并 extra_params 中未映射的参数
        for key, value in extra_params.items():
            if key not in resolved:
                resolved[key] = value

        return resolved

    def _parse_tool_result(self, result: Any) -> Dict[str, Any]:
        """
        解析工具返回结果

        Args:
            result: 工具返回的原始结果

        Returns:
            标准化的字典格式
        """
        if isinstance(result, dict):
            return result
        elif isinstance(result, str):
            # 尝试解析 JSON
            try:
                return json.loads(result)
            except json.JSONDecodeError:
                return {"raw_output": result}
        elif hasattr(result, "dict"):
            return result.dict()
        elif hasattr(result, "__dict__"):
            return result.__dict__
        else:
            return {"raw_output": str(result)}

    async def _handle_error(
        self,
        step: WorkflowStep,
        result: StepResult,
    ) -> ErrorAction:
        """
        处理步骤执行错误

        Args:
            step: 失败的步骤
            result: 执行结果

        Returns:
            ErrorAction 决定如何处理
        """
        if self.error_action == ErrorAction.ASK_USER:
            if self._user_input_callback:
                prompt = (
                    f"\n步骤 '{step.description}' 执行失败。\n"
                    f"错误: {result.error_message}\n"
                    f"请选择处理方式:\n"
                    f"  [r]etry - 重试\n"
                    f"  [s]kip - 跳过此步骤\n"
                    f"  [a]bort - 中止工作流\n"
                    f"选择: "
                )
                user_choice = self._user_input_callback(prompt).strip().lower()

                if user_choice in ["r", "retry"]:
                    return ErrorAction.RETRY
                elif user_choice in ["s", "skip"]:
                    return ErrorAction.SKIP
                else:
                    return ErrorAction.ABORT
            else:
                # 没有用户输入回调，默认中止
                return ErrorAction.ABORT
        else:
            return self.error_action

    def _build_result(
        self,
        status: WorkflowStatus,
        started_at: datetime,
        error_message: Optional[str] = None,
    ) -> WorkflowResult:
        """构建工作流结果"""
        completed_steps = sum(
            1 for r in self.step_results
            if r.status == StepStatus.COMPLETED
        )

        return WorkflowResult(
            workflow_id=self.workflow.workflow_id,
            status=status,
            steps_completed=completed_steps,
            total_steps=len(self.workflow.steps),
            step_results=self.step_results,
            error_message=error_message,
            started_at=started_at,
            completed_at=datetime.now(),
            final_artifacts=self.step_artifacts.copy(),
        )

    def get_context_summary(self) -> str:
        """
        生成当前执行状态的上下文摘要

        用于传递给 LLM 作为上下文。

        Returns:
            格式化的摘要字符串
        """
        lines = [
            f"工作流: {self.workflow.name}",
            f"状态: {self.status.value}",
            f"进度: {len(self.step_results)}/{len(self.workflow.steps)}",
            "",
            "步骤摘要:",
        ]

        for result in self.step_results:
            if result.status == StepStatus.COMPLETED:
                # 双重检查：查看artifact中的status
                if result.artifact_id:
                    try:
                        full_data = self.storage.get_full_data(result.artifact_id)
                        tool_status = full_data.get('status', 'success')

                        if tool_status == 'error':
                            # 工具级错误但步骤标记为完成（不应该发生，但作为防御）
                            status_icon = "⚠️"
                            status_text = f"{result.step_id}: Tool reported error (outdated)"
                        else:
                            status_icon = "✅"
                            status_text = f"{result.step_id}: {result.summary or result.status.value}"
                    except:
                        status_icon = "✅"
                        status_text = f"{result.step_id}: {result.summary or result.status.value}"
                else:
                    status_icon = "✅"
                    status_text = f"{result.step_id}: {result.summary or result.status.value}"
            else:
                status_icon = "❌"
                status_text = f"{result.step_id}: {result.status.value}"
                if result.error_message:
                    # 自适应错误显示
                    import os
                    debug_mode = os.environ.get('GEOWORLD_DEBUG', '0') == '1'
                    if not debug_mode:
                        # 简洁模式：截取前100字符
                        error_preview = result.error_message[:100]
                        status_text += f" - {error_preview}"
                    else:
                        # 详细模式：显示完整错误
                        status_text += f"\n    {result.error_message}"

            lines.append(f"  {status_icon} {status_text}")

        return "\n".join(lines)


# =============================================================================
# Convenience Functions
# =============================================================================

async def execute_workflow(
    workflow_id: str,
    initial_params: Optional[Dict[str, Any]] = None,
    error_action: ErrorAction = ErrorAction.ASK_USER,
    progress_callback: Optional[ProgressCallback] = None,
) -> WorkflowResult:
    """
    便捷函数：执行工作流

    Args:
        workflow_id: 工作流 ID
        initial_params: 初始参数
        error_action: 错误处理策略
        progress_callback: 进度回调

    Returns:
        WorkflowResult
    """
    executor = WorkflowExecutor(
        workflow_id=workflow_id,
        error_action=error_action,
        progress_callback=progress_callback,
    )
    return await executor.execute(initial_params)


def get_workflow_context_summary(
    workflow_id: str,
    step_artifacts: Dict[str, str],
) -> str:
    """
    便捷函数：获取工作流上下文摘要

    Args:
        workflow_id: 工作流 ID
        step_artifacts: 步骤 artifact ID 映射

    Returns:
        上下文摘要字符串
    """
    workflow = get_workflow(workflow_id)
    if workflow is None:
        return f"Unknown workflow: {workflow_id}"

    storage = get_artifact_storage()
    lines = [f"工作流: {workflow.name}", ""]

    for step in workflow.steps:
        artifact_id = step_artifacts.get(step.step_id)
        if artifact_id:
            try:
                summary = storage.get_summary(artifact_id)
                lines.append(f"  ✅ {step.step_id}: {summary}")
            except KeyError:
                lines.append(f"  ⚠️ {step.step_id}: Artifact not found")
        else:
            lines.append(f"  ⏳ {step.step_id}: Pending")

    return "\n".join(lines)
