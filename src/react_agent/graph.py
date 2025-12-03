"""Define a custom Reasoning and Action agent.

Works with a chat model with tool calling support.

Enhanced with Workflow Orchestration (Phase 4):
- Intent classification for automatic workflow detection
- Predefined workflow execution with artifact storage
- Reduced context overhead via summaries
"""

import sys
import time
from datetime import UTC, datetime
from typing import Dict, List, Literal, Optional, cast

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.graph import StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime

from react_agent.context import Context
from react_agent.state import InputState, State
from react_agent.tools_extended import ALL_GEOPHYSICS_TOOLS as TOOLS
from react_agent.utils import load_chat_model

# Phase 9.6: 导入速率限制器
from react_agent.rate_limiter import get_rate_limiter

# Phase 8: 导入 LLM 工具选择器
try:
    from react_agent.skills_system import select_tools_for_query
except ImportError:
    # Fallback if skills system not available
    select_tools_for_query = None

# Phase 9.2: 导入参数验证器
try:
    from react_agent.skills_system.integration import GLOBAL_SKILLS_REGISTRY
    from react_agent.skills_system.parameter_validator import ParameterValidator
    from react_agent.skills_system.dependency_checker import DependencyChecker
    PARAMETER_VALIDATOR = ParameterValidator()
    DEPENDENCY_CHECKER = DependencyChecker(GLOBAL_SKILLS_REGISTRY)
    ENABLE_PARAMETER_VALIDATION = True
except ImportError:
    GLOBAL_SKILLS_REGISTRY = None
    PARAMETER_VALIDATOR = None
    DEPENDENCY_CHECKER = None
    ENABLE_PARAMETER_VALIDATION = False

# Phase 4: 导入工作流编排模块
try:
    from react_agent.orchestration import (
        IntentRouter,
        WorkflowExecutor,
        TaskCategory,
        WorkflowStatus,
        StepStatus,
        ErrorAction,
        get_artifact_storage,
        get_tool_registry,
        reset_artifact_storage,
    )
    ENABLE_WORKFLOW_ORCHESTRATION = True
except ImportError as e:
    print(f"  [Warning] Workflow orchestration not available: {e}", file=sys.stderr)
    ENABLE_WORKFLOW_ORCHESTRATION = False
    IntentRouter = None
    WorkflowExecutor = None
    TaskCategory = None

# =============================================================================
# Phase 4: 意图路由节点
# =============================================================================

async def intent_router_node(
    state: State, runtime: Runtime[Context]
) -> Dict[str, any]:
    """
    意图分类节点 - 检测用户查询是否匹配预定义工作流

    在处理用户消息前首先运行，根据分类结果决定：
    1. 如果匹配工作流且置信度高：设置 current_workflow_id
    2. 如果不匹配：保持空，继续传统 ReAct 流程

    Args:
        state: 当前对话状态
        runtime: 运行时上下文

    Returns:
        更新 workflow_id 和分类结果的状态字典
    """
    if not ENABLE_WORKFLOW_ORCHESTRATION:
        return {}

    # 获取用户最新查询
    user_query = ""
    for msg in reversed(state.messages):
        if isinstance(msg, HumanMessage) and msg.content:
            user_query = str(msg.content)
            break

    if not user_query:
        return {}

    # 检查是否启用工作流检测（可在 context 中配置）
    enable_workflow = getattr(runtime.context, 'enable_workflow_detection', True)
    if not enable_workflow:
        return {}

    try:
        # 使用 IntentRouter 分类
        router = IntentRouter(
            model=getattr(runtime.context, 'intent_router_model', 'gpt-4o-mini'),
            temperature=0.0,
        )

        # Phase 9.6: 速率限制 - 在 LLM 调用前获取许可
        if getattr(runtime.context, 'enable_rate_limiting', True):
            limiter = get_rate_limiter(
                max_calls_per_minute=getattr(runtime.context, 'max_calls_per_minute', 20),
                min_interval=getattr(runtime.context, 'min_call_interval', 0.5)
            )
            await limiter.acquire("IntentRouter")

        result = await router.classify(user_query, state.messages)

        # 判断是否应该使用工作流
        if router.is_workflow_task(result):
            print(
                f"\n  🔄 检测到工作流任务: {result.task_category.value}",
                file=sys.stderr,
                flush=True,
            )
            print(
                f"     工作流: {result.workflow_id}",
                file=sys.stderr,
                flush=True,
            )
            print(
                f"     置信度: {result.confidence:.0%}",
                file=sys.stderr,
                flush=True,
            )

            return {
                "current_workflow_id": result.workflow_id,
                "workflow_current_step": 0,
                "workflow_artifacts": {},
                "context_summaries": [],
                "workflow_extracted_params": result.extracted_params,
            }
        else:
            # 非工作流任务，记录分类结果但不设置 workflow_id
            if result.task_category == TaskCategory.KNOWLEDGE_QUERY:
                print(
                    f"\n  📚 知识查询模式",
                    file=sys.stderr,
                    flush=True,
                )
            return {
                "current_workflow_id": "",
            }

    except Exception as e:
        # 分类失败时静默回退到传统模式
        print(
            f"\n  ⚠️ 意图分类失败，使用传统模式: {str(e)[:50]}",
            file=sys.stderr,
            flush=True,
        )
        return {"current_workflow_id": ""}


# =============================================================================
# Phase 4: 工作流执行节点
# =============================================================================

async def workflow_executor_node(
    state: State, runtime: Runtime[Context]
) -> Dict[str, any]:
    """
    工作流执行节点 - 执行预定义工作流

    当 current_workflow_id 被设置时调用，按步骤执行工作流。

    Args:
        state: 当前对话状态
        runtime: 运行时上下文

    Returns:
        包含执行结果和摘要的状态字典
    """
    if not ENABLE_WORKFLOW_ORCHESTRATION:
        return {"messages": [AIMessage(content="工作流系统不可用")]}

    workflow_id = state.current_workflow_id
    if not workflow_id:
        return {"messages": [AIMessage(content="未指定工作流")]}

    # 获取初始参数（从意图分类中提取）
    # 使用 LLM 智能提取的参数（来自 intent_router）
    initial_params = state.workflow_extracted_params if state.workflow_extracted_params else {}

    print(
        f"\n  ▶️ 开始执行工作流: {workflow_id}",
        file=sys.stderr,
        flush=True,
    )

    def progress_callback(current: int, total: int, desc: str, status: StepStatus):
        """工作流进度回调"""
        icons = {
            StepStatus.PENDING: "⏳",
            StepStatus.RUNNING: "🔄",
            StepStatus.COMPLETED: "✅",
            StepStatus.FAILED: "❌",
            StepStatus.SKIPPED: "⏭️",
        }
        icon = icons.get(status, "❓")
        print(
            f"     {icon} [{current}/{total}] {desc}",
            file=sys.stderr,
            flush=True,
        )

    try:
        # 初始化工具注册表
        tool_registry = get_tool_registry()
        tool_registry.register_all(TOOLS)

        # 创建执行器
        executor = WorkflowExecutor(
            workflow_id=workflow_id,
            error_action=ErrorAction.ABORT,  # 或 ASK_USER
            progress_callback=progress_callback,
        )

        # 执行工作流
        result = await executor.execute(initial_params=initial_params)

        # 构建结果消息
        if result.is_success:
            # 生成上下文摘要
            summaries = []
            for step_result in result.step_results:
                if step_result.summary:
                    summaries.append(f"✅ {step_result.step_id}: {step_result.summary}")

            summary_text = "\n".join(summaries)
            response_text = (
                f"工作流执行完成！\n\n"
                f"**工作流**: {workflow_id}\n"
                f"**完成步骤**: {result.steps_completed}/{result.total_steps}\n\n"
                f"**执行摘要**:\n{summary_text}\n\n"
                f"如需查看详细数据或进行进一步分析，请告诉我。"
            )

            return {
                "messages": [AIMessage(content=response_text)],
                "workflow_artifacts": result.final_artifacts,
                "context_summaries": summaries,
                "current_workflow_id": "",  # 清除工作流状态
                "workflow_current_step": result.steps_completed,
            }
        else:
            # 工作流失败
            error_text = (
                f"工作流执行失败。\n\n"
                f"**工作流**: {workflow_id}\n"
                f"**完成步骤**: {result.steps_completed}/{result.total_steps}\n"
                f"**错误**: {result.error_message}\n\n"
                f"请检查参数或尝试手动执行各步骤。"
            )

            return {
                "messages": [AIMessage(content=error_text)],
                "current_workflow_id": "",
            }

    except Exception as e:
        error_text = f"工作流执行出错: {str(e)}"
        print(f"\n  ❌ {error_text}", file=sys.stderr, flush=True)

        return {
            "messages": [AIMessage(content=error_text)],
            "current_workflow_id": "",
        }


# =============================================================================
# Phase 4: 路由函数
# =============================================================================

def route_after_intent(state: State) -> Literal["workflow_executor", "call_model"]:
    """
    意图分类后的路由决策

    检查 current_workflow_id 是否被设置：
    - 如果设置：路由到工作流执行器
    - 如果未设置：路由到传统 ReAct 模型

    Args:
        state: 当前状态

    Returns:
        下一个节点名称
    """
    if state.current_workflow_id:
        return "workflow_executor"
    return "call_model"


# Define the function that calls the model


async def call_model(
    state: State, runtime: Runtime[Context]
) -> Dict[str, List[AIMessage]]:
    """Call the LLM powering our "agent".

    This function prepares the prompt, initializes the model, and processes the response.

    Phase 6.1 Enhancement: Now includes intelligent tool selection and performance tracking.

    Args:
        state (State): The current state of the conversation.
        runtime (Runtime[Context]): Runtime context with configuration.

    Returns:
        dict: A dictionary containing the model's response message, selected tools, and performance metrics.
    """
    # Phase 6.1: 开始性能计时
    start_time = time.time()

    # Phase 8: LLM 智能工具选择 + 缓存优化
    # ========================================================================
    # 使用专门的 LLM 根据用户查询和对话历史选择最相关的工具。
    # 优化：在同一用户查询的 ReAct 循环中复用工具选择结果，减少 LLM 调用。
    # ========================================================================

    # 获取用户最新查询（从消息历史中提取）
    user_query = ""
    if state.messages:
        for msg in reversed(state.messages):
            if hasattr(msg, 'content') and isinstance(msg.content, str) and msg.content.strip():
                user_query = msg.content
                break

    # 判断是否是新的用户查询（需要重新选择工具）
    # 检查最后一条消息：如果是 HumanMessage，说明是新查询；否则是 ReAct 循环的后续迭代
    is_new_query = False
    if state.messages:
        last_msg = state.messages[-1]
        # HumanMessage 表示新的用户输入
        is_new_query = last_msg.__class__.__name__ == 'HumanMessage'

    # 检查是否启用动态工具选择
    if not runtime.context.enable_dynamic_tools:
        # 配置禁用动态工具选择，使用所有工具（传统行为）
        selected_tool_names = []
        for t in TOOLS:
            if hasattr(t, 'name'):
                selected_tool_names.append(t.name)
            elif callable(t) and hasattr(t, '__name__'):
                selected_tool_names.append(t.__name__)
        tool_selection_reasons = {}
    else:
        # 启用动态工具选择：使用 LLM 推荐系统
        if not user_query or not select_tools_for_query:
            # 没有查询或系统不可用，使用所有工具
            selected_tool_names = []
            for t in TOOLS:
                if hasattr(t, 'name'):
                    selected_tool_names.append(t.name)
                elif callable(t) and hasattr(t, '__name__'):
                    selected_tool_names.append(t.__name__)
            tool_selection_reasons = {}
        else:
            # 缓存优化：检查是否可以复用之前的工具选择结果
            if is_new_query or not state.selected_tools:
                # 新查询或缓存为空，调用 LLM 选择工具
                try:
                    import sys
                    if is_new_query:
                        print("  🔍 新查询，调用 LLM 选择工具...", file=sys.stderr, flush=True)
                    else:
                        print("  🔍 缓存为空，调用 LLM 选择工具...", file=sys.stderr, flush=True)

                    # Phase 9.6: 速率限制 - 在 LLM 调用前获取许可
                    if getattr(runtime.context, 'enable_rate_limiting', True):
                        limiter = get_rate_limiter(
                            max_calls_per_minute=getattr(runtime.context, 'max_calls_per_minute', 20),
                            min_interval=getattr(runtime.context, 'min_call_interval', 0.5)
                        )
                        await limiter.acquire("ToolSelector")

                    # Phase 8: 使用纯 LLM 工具选择（异步调用）
                    result = await select_tools_for_query(
                        query=user_query,
                        conversation_history=state.messages,
                        model=runtime.context.tool_selector_model,
                        min_relevance=runtime.context.min_tool_relevance,
                    )

                    # 提取工具名称和选择原因
                    selected_tool_names = [tool.name for tool in result["tools"]]

                    tool_selection_reasons = {
                        rec["tool_id"]: {
                            "relevance": rec["relevance"],
                            "reason": rec["reason"],
                        }
                        for rec in result["recommendations"]
                    }

                except Exception as e:
                    # LLM 选择失败时直接抛出异常（不再使用 fallback）
                    raise RuntimeError(f"LLM 工具选择失败: {str(e)}") from e
            else:
                # ReAct 循环的后续迭代，复用缓存的工具列表
                import sys
                print(f"  ♻️  复用缓存的工具列表 ({len(state.selected_tools)} 个工具)", file=sys.stderr, flush=True)
                selected_tool_names = state.selected_tools
                tool_selection_reasons = state.tool_selection_reason

    # 从全局工具列表中获取实际的工具对象
    # 注意：TOOLS中可能包含StructuredTool对象和原始函数
    tool_map = {}
    for t in TOOLS:
        if hasattr(t, 'name'):
            # StructuredTool对象
            tool_map[t.name] = t
        elif callable(t) and hasattr(t, '__name__'):
            # 原始函数（如search）
            tool_map[t.__name__] = t

    selected_tools = [
        tool_map[name] for name in selected_tool_names
        if name in tool_map
    ]

    # 如果没有匹配到任何工具（不应该发生），fallback到所有工具
    if not selected_tools:
        selected_tools = TOOLS
        # 提取工具名称，兼容StructuredTool和原始函数
        selected_tool_names = []
        for t in TOOLS:
            if hasattr(t, 'name'):
                selected_tool_names.append(t.name)
            elif callable(t) and hasattr(t, '__name__'):
                selected_tool_names.append(t.__name__)

    # Phase 6.1: 动态绑定选定的工具（而不是静态的TOOLS）
    model = load_chat_model(runtime.context.model).bind_tools(selected_tools)

    # Format the system prompt. Customize this to change the agent's behavior.
    system_message = runtime.context.system_prompt.format(
        system_time=datetime.now(tz=UTC).isoformat()
    )

    # Get the model's response (with retry for connection/server errors)
    import asyncio
    import sys
    from openai import APIConnectionError, APIStatusError, InternalServerError, RateLimitError

    max_retries = 3
    retry_delay = 2.0

    for attempt in range(max_retries):
        try:
            if attempt > 0:
                # 显示重试信息给用户
                wait_time = retry_delay * attempt
                print(f"  ⚠️  连接失败，{wait_time:.1f}秒后重试 ({attempt}/{max_retries})...",
                      file=sys.stderr, flush=True)
                await asyncio.sleep(wait_time)  # Exponential backoff

            # Phase 9.6: 速率限制 - 在 LLM 调用前获取许可
            if getattr(runtime.context, 'enable_rate_limiting', True):
                limiter = get_rate_limiter(
                    max_calls_per_minute=getattr(runtime.context, 'max_calls_per_minute', 20),
                    min_interval=getattr(runtime.context, 'min_call_interval', 0.5)
                )
                await limiter.acquire("ModelInference")

            response = cast( # type: ignore[redundant-cast]
                AIMessage,
                await model.ainvoke(
                    [{"role": "system", "content": system_message}, *state.messages]
                ),
            )

            if attempt > 0:
                # 重试成功后通知用户
                print(f"  ✅ 重试成功！", file=sys.stderr, flush=True)
            break  # Success

        except (APIConnectionError, InternalServerError, RateLimitError) as e:
            error_type = type(e).__name__
            if attempt == max_retries - 1:
                print(f"  ❌ {error_type}: 重试 {max_retries} 次后仍失败",
                      file=sys.stderr, flush=True)
                raise
            # Will retry (message shown at start of next iteration)

        except APIStatusError as e:
            if e.status_code >= 500 and attempt < max_retries - 1:
                print(f"  ⚠️  服务器错误 ({e.status_code})，准备重试...",
                      file=sys.stderr, flush=True)
                continue  # Retry server errors
            raise

        except Exception:
            raise

    # Phase 6.1: 计算性能指标
    # ========================================================================
    elapsed_time = time.time() - start_time

    # 提取token使用信息（如果LLM响应中包含）
    token_usage = {}
    if hasattr(response, 'usage_metadata'):
        token_usage = response.usage_metadata or {}
    elif hasattr(response, 'response_metadata'):
        # 兼容不同的LLM响应格式
        metadata = response.response_metadata or {}
        if 'token_usage' in metadata:
            token_usage = metadata['token_usage']

    # Phase 6.2: 准确统计工具调用次数
    # 统计整个对话中的工具调用（从messages历史中统计ToolMessage数量）
    from langchain_core.messages import ToolMessage
    tools_invoked_total = sum(1 for msg in state.messages if isinstance(msg, ToolMessage))

    # 加上当前响应中的tool_calls（如果有）
    current_tool_calls = len(response.tool_calls) if response.tool_calls else 0
    total_tool_invocations = tools_invoked_total + current_tool_calls

    # 构建性能指标字典
    performance_update = {
        "last_response_time": elapsed_time,
        "total_tokens": token_usage.get('total_tokens', 0),
        "prompt_tokens": token_usage.get('prompt_tokens', 0),
        "completion_tokens": token_usage.get('completion_tokens', 0),
        "selected_tools_count": len(selected_tools),
        "tools_invoked": total_tool_invocations,
        "timestamp": datetime.now(tz=UTC).isoformat()
    }

    # Handle the case when it's the last step and the model still wants to use a tool
    if state.is_last_step and response.tool_calls:
        return {
            "messages": [
                AIMessage(
                    id=response.id,
                    content="Sorry, I could not find an answer to your question in the specified number of steps.",
                )
            ],
            "performance_metrics": performance_update
        }

    # Phase 6.1: 返回响应消息 + 智能选择的工具 + 性能指标
    return {
        "messages": [response],
        "selected_tools": selected_tool_names,
        "tool_selection_reason": tool_selection_reasons,
        "performance_metrics": performance_update
    }


# Phase 9.2/9.4: 带参数验证和工具链推荐的工具执行节点
async def call_tools_with_validation(
    state: State, runtime: Runtime[Context]
) -> Dict[str, List[ToolMessage]]:
    """执行工具调用，并在执行前进行参数验证，执行后推荐下一步工具

    Phase 9.2 Enhancement: 在工具执行前，使用 ParameterValidator 验证参数。
    Phase 9.4 Enhancement: 在工具执行后，使用 DependencyChecker 推荐下一步工具。

    Args:
        state: 当前对话状态
        runtime: 运行时上下文

    Returns:
        包含工具执行结果和推荐的字典
    """
    # 获取最后一条消息（应该是AIMessage with tool_calls）
    last_message = state.messages[-1]
    if not isinstance(last_message, AIMessage):
        raise ValueError(
            f"Expected AIMessage in tools node, but got {type(last_message).__name__}"
        )

    if not last_message.tool_calls:
        raise ValueError("No tool calls found in the last message")

    # 处理每个工具调用
    tool_messages = []

    for tool_call in last_message.tool_calls:
        tool_name = tool_call.get("name")
        tool_args = tool_call.get("args", {})
        tool_call_id = tool_call.get("id", "")

        # Phase 9.2: 参数验证（如果启用）
        validation_result = None
        warnings_text = ""

        if ENABLE_PARAMETER_VALIDATION and GLOBAL_SKILLS_REGISTRY:
            # 从注册表获取技能
            skill = GLOBAL_SKILLS_REGISTRY.get(tool_name)

            if skill is not None:
                # 执行参数验证
                validation_result = PARAMETER_VALIDATOR.validate(skill, tool_args)

                # 如果验证失败，返回错误消息而不执行工具
                if not validation_result.is_valid:
                    error_content = f"参数验证失败:\n{validation_result.message}"
                    tool_messages.append(
                        ToolMessage(
                            content=error_content,
                            name=tool_name,
                            tool_call_id=tool_call_id,
                        )
                    )
                    continue  # 跳过工具执行

                # 如果有自动填充的参数，合并到工具参数中
                if validation_result.auto_filled:
                    tool_args.update(validation_result.auto_filled)

                # 如果有警告，准备在结果中包含警告信息
                if validation_result.warnings:
                    warnings_text = "\n\n" + validation_result.message

        # 执行工具（验证通过或验证未启用）
        # 查找对应的工具对象
        tool_obj = None
        for t in TOOLS:
            if hasattr(t, 'name') and t.name == tool_name:
                tool_obj = t
                break
            elif callable(t) and hasattr(t, '__name__') and t.__name__ == tool_name:
                tool_obj = t
                break

        if tool_obj is None:
            # 工具未找到
            tool_messages.append(
                ToolMessage(
                    content=f"Error: Tool '{tool_name}' not found",
                    name=tool_name,
                    tool_call_id=tool_call_id,
                )
            )
            continue

        # 执行工具
        try:
            # 使用工具的invoke方法（StructuredTool支持）
            if hasattr(tool_obj, 'invoke'):
                result = tool_obj.invoke(tool_args)
            elif callable(tool_obj):
                result = tool_obj(**tool_args)
            else:
                result = f"Error: Tool '{tool_name}' is not callable"

            # 将验证警告附加到结果中（如果有）
            if ENABLE_PARAMETER_VALIDATION and validation_result and validation_result.warnings:
                result = f"{result}{warnings_text}"

            tool_messages.append(
                ToolMessage(
                    content=str(result),
                    name=tool_name,
                    tool_call_id=tool_call_id,
                )
            )

        except Exception as e:
            # 工具执行失败
            import traceback
            print(f"\n[ERROR] Tool execution failed: {tool_name}", file=sys.stderr, flush=True)
            print(f"[ERROR] Exception type: {type(e).__name__}", file=sys.stderr, flush=True)
            print(f"[ERROR] Exception message: {str(e)}", file=sys.stderr, flush=True)
            print(f"[ERROR] Tool args: {tool_args}", file=sys.stderr, flush=True)
            print("\n[ERROR] Full traceback:", file=sys.stderr, flush=True)
            traceback.print_exception(type(e), e, e.__traceback__, file=sys.stderr)
            print("-" * 80, file=sys.stderr, flush=True)

            tool_messages.append(
                ToolMessage(
                    content=f"Error executing tool '{tool_name}': {str(e)}",
                    name=tool_name,
                    tool_call_id=tool_call_id,
                )
            )

    # Phase 9.4: 工具执行后的推荐系统
    # ========================================================================
    # 在工具执行成功后,推荐用户下一步可以执行的工具
    # ========================================================================

    executed_tool_names = [tc.get("name") for tc in last_message.tool_calls if tc.get("name")]

    if ENABLE_PARAMETER_VALIDATION and DEPENDENCY_CHECKER and executed_tool_names:
        # 获取已执行的工具历史(从state中提取)
        execution_history = getattr(state, "executed_tool_ids", [])

        # 添加刚执行的工具到历史记录
        execution_history_with_current = execution_history + executed_tool_names

        # 为每个刚执行的工具获取推荐
        all_recommendations = []
        for tool_name in executed_tool_names:
            try:
                recommendations = DEPENDENCY_CHECKER.recommend_next_tools(
                    tool_name,
                    execution_history_with_current
                )

                if recommendations.next_tools:
                    # 构建推荐信息
                    recommendation_text = f"\n\n💡 **推荐下一步工具**:\n"
                    for next_tool_id in recommendations.next_tools[:3]:  # 最多推荐3个
                        skill = GLOBAL_SKILLS_REGISTRY.get(next_tool_id)
                        if skill:
                            reason = recommendations.reasons.get(next_tool_id, "")
                            recommendation_text += f"\n  ├─ **{skill.name}** (`{next_tool_id}`)\n"
                            recommendation_text += f"  │  理由: {reason}\n"

                    all_recommendations.append(recommendation_text)

            except Exception as e:
                # 推荐失败不应该影响主流程
                pass

        # 如果有推荐,添加到最后一个工具消息中
        if all_recommendations and tool_messages:
            last_tool_msg = tool_messages[-1]
            enhanced_content = last_tool_msg.content + "".join(all_recommendations)
            tool_messages[-1] = ToolMessage(
                content=enhanced_content,
                name=last_tool_msg.name,
                tool_call_id=last_tool_msg.tool_call_id,
            )

    return {
        "messages": tool_messages,
        "executed_tool_ids": executed_tool_names  # 更新执行历史
    }


# Define a new graph

builder = StateGraph(State, input_schema=InputState, context_schema=Context)

# =============================================================================
# Phase 4: 添加工作流编排节点
# =============================================================================

# 意图路由节点（入口点）
if ENABLE_WORKFLOW_ORCHESTRATION:
    builder.add_node("intent_router", intent_router_node)
    builder.add_node("workflow_executor", workflow_executor_node)

# Define the two nodes we will cycle between
builder.add_node(call_model)

# Phase 9.2: 使用带参数验证的工具节点（如果启用）
if ENABLE_PARAMETER_VALIDATION:
    builder.add_node("tools", call_tools_with_validation)
else:
    # Fallback to standard ToolNode if validation not available
    builder.add_node("tools", ToolNode(TOOLS))

# =============================================================================
# 设置边和路由
# =============================================================================

if ENABLE_WORKFLOW_ORCHESTRATION:
    # Phase 4: 从 START 到 intent_router
    builder.add_edge("__start__", "intent_router")

    # Phase 4: intent_router 后的条件路由
    builder.add_conditional_edges(
        "intent_router",
        route_after_intent,
        {
            "workflow_executor": "workflow_executor",
            "call_model": "call_model",
        }
    )

    # Phase 4: workflow_executor 完成后结束
    builder.add_edge("workflow_executor", "__end__")
else:
    # 传统模式：直接从 START 到 call_model
    builder.add_edge("__start__", "call_model")


def route_model_output(state: State) -> Literal["__end__", "tools"]:
    """Determine the next node based on the model's output.

    This function checks if the model's last message contains tool calls.

    Args:
        state (State): The current state of the conversation.

    Returns:
        str: The name of the next node to call ("__end__" or "tools").
    """
    last_message = state.messages[-1]
    if not isinstance(last_message, AIMessage):
        raise ValueError(
            f"Expected AIMessage in output edges, but got {type(last_message).__name__}"
        )
    # If there is no tool call, then we finish
    if not last_message.tool_calls:
        return "__end__"
    # Otherwise we execute the requested actions
    return "tools"


# Add a conditional edge to determine the next step after `call_model`
builder.add_conditional_edges(
    "call_model",
    # After call_model finishes running, the next node(s) are scheduled
    # based on the output from route_model_output
    route_model_output,
)

# Add a normal edge from `tools` to `call_model`
# This creates a cycle: after using tools, we always return to the model
builder.add_edge("tools", "call_model")

# Compile the builder into an executable graph
graph = builder.compile(name="ReAct Agent")
