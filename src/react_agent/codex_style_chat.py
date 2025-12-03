#!/usr/bin/env python3
"""基于Codex架构的并发聊天实现

参考openai/codex的架构模式：
- 持续显示输入框
- 中断机制
- 异步处理
"""

import asyncio
import sys
from typing import List, Optional

from langchain_core.messages import AnyMessage, HumanMessage, AIMessage

# Import components with fallback
try:
    from .cli_styles import CLIInterface
    from .claude_code_style import ClaudeCodeStyle
    from .context import Context
    from .graph import graph
    from .utils import get_message_text, compute_context_percent
except ImportError:
    try:
        from cli_styles import CLIInterface
        from claude_code_style import ClaudeCodeStyle
        from context import Context
        from graph import graph
        from utils import get_message_text, compute_context_percent
    except ImportError as e:
        print(f"Import warning: {e}")
        class Context:
            pass
        graph = None


class PersistentInputHandler:
    """持续输入处理器 - 简化版本，避免无限循环"""

    def __init__(self, cli: CLIInterface, claude_style: Optional[ClaudeCodeStyle] = None):
        self.cli = cli
        self.claude_style = claude_style
        self.input_queue = asyncio.Queue()
        self.is_running = True
        self.is_agent_responding = False
        self.input_pending = False

    async def get_user_input(self):
        """获取单次用户输入"""
        if self.input_pending:
            return None

        self.input_pending = True
        loop = asyncio.get_event_loop()

        try:
            if self.claude_style and not self.is_agent_responding:
                # 使用Codex风格输入并支持快捷键
                raw_text, box_height = await loop.run_in_executor(
                    None,
                    lambda: self.claude_style.capture_user_input(
                        on_toggle_shortcuts=self.cli.toggle_shortcut_overlay,
                        on_hide_shortcuts=self.cli.hide_shortcut_overlay,
                        context_percent=self.cli.context_percent,
                    ),
                )
                self.claude_style.replace_input_box_with_message(raw_text, box_height)
                return raw_text.strip()
            else:
                # 简单输入处理
                prompt = self.cli.get_prompt()
                user_input = await loop.run_in_executor(None, input, prompt)
                stripped = user_input.strip()
                if stripped:
                    if stripped != '?':
                        self.cli.hide_shortcut_overlay()
                        self.cli.display_user_message(stripped)
                return stripped
        except (EOFError, KeyboardInterrupt):
            return None
        finally:
            self.input_pending = False

    def set_agent_responding(self, responding: bool):
        """设置agent响应状态"""
        self.is_agent_responding = responding

    def stop(self):
        """停止输入处理"""
        self.is_running = False


class CodexStyleChat:
    """简化的并发聊天实现"""

    def __init__(self, cli: CLIInterface, claude_style: Optional[ClaudeCodeStyle] = None):
        self.cli = cli
        self.claude_style = claude_style
        self.context = Context()
        self.messages: List[AnyMessage] = []
        self.input_handler = PersistentInputHandler(cli, claude_style)
        self.running = True

        # Phase 6.2修复: 维护完整的state以支持多轮对话上下文
        # 存储selected_tools等状态字段，确保它们在对话轮次间保持
        self.state = {
            "selected_tools": [],
            "tool_selection_reason": {},
            "performance_metrics": {},
        }

    async def start(self):
        """启动并发聊天"""
        self.cli.print_status("info", "Concurrent Codex chat ready")
        print()

        while self.running:
            try:
                # 获取用户输入
                user_input = await self.input_handler.get_user_input()

                if not user_input:
                    continue

                # 处理特殊命令
                if user_input == '?':
                    self.cli.toggle_shortcut_overlay()
                    continue
                if user_input.lower() in {'exit', 'quit', 'q'}:
                    print()
                    self.cli.print_status("success", "Session ended — goodbye!")
                    break
                elif user_input.lower() == 'help':
                    self._show_help()
                    continue
                elif user_input.lower() == 'clear':
                    self.cli.clear_screen()
                    continue

                # 处理消息
                await self._process_message(user_input)

            except (KeyboardInterrupt, EOFError):
                print("\n👋 聊天已结束")
                break
            except Exception as e:
                print(f"❌ 处理错误: {e}")

    async def _process_message(self, user_input: str):
        """处理用户消息"""
        # Phase 8: 显示 LLM 智能工具推荐
        # 注意：暂时禁用预显示，因为 graph.py 中会再次调用 select_tools_for_query
        # 这会导致 4 次 LLM API 调用，可能超过网关限制
        # TODO: 考虑从 graph.py 的结果中获取推荐，而不是重复调用
        # if self.context.show_tool_recommendations:
        #     ... (disabled to reduce API calls)

        # 添加用户消息
        self.messages.append(HumanMessage(content=user_input))

        # 标记agent开始响应
        self.input_handler.set_agent_responding(True)

        # 添加分隔符，确保agent响应不会直接跟在输入后面
        print()
        self.cli.print_separator(length=50)
        print()

        try:
            # 生成响应
            await self._generate_response(user_input)
        finally:
            self.input_handler.set_agent_responding(False)
            print()

    async def _generate_response(self, user_input: str):
        """生成agent响应"""
        try:
            # Phase 6.2修复: 传递完整state而不只是messages
            # 这样tool selection等状态可以在对话轮次间保持
            graph_input = {
                "messages": self.messages,
                **self.state  # 包含selected_tools, tool_selection_reason, performance_metrics
            }

            # 调用LangGraph
            result = await graph.ainvoke(graph_input, context=self.context)

            # 更新messages和state
            self.messages = list(result["messages"])

            # Phase 6.2修复: 保存state字段以便下一轮对话复用
            # 这对于工具选择的上下文连续性至关重要
            if "selected_tools" in result:
                self.state["selected_tools"] = result["selected_tools"]
            if "tool_selection_reason" in result:
                self.state["tool_selection_reason"] = result["tool_selection_reason"]
            if "performance_metrics" in result:
                self.state["performance_metrics"] = result["performance_metrics"]

            # 获取响应
            ai_message = self.messages[-1]
            if isinstance(ai_message, AIMessage):
                response_text = get_message_text(ai_message)
                percent = compute_context_percent(self.context.model, ai_message)
                if percent is not None:
                    self.cli.set_context_percent(percent)
                # 使用CLI的流式输出，确保格式正确
                await self.cli.stream_response(response_text, typing_speed=0.012, is_agent=True)
                print()

                # Phase 6.2: 显示性能指标（如果结果中包含）
                if "performance_metrics" in result and result["performance_metrics"]:
                    metrics = result["performance_metrics"]

                    # 构建性能指标显示
                    perf_parts = []
                    if "last_response_time" in metrics:
                        perf_parts.append(f"⏱️  {metrics['last_response_time']:.2f}s")
                    if "total_tokens" in metrics and metrics["total_tokens"] > 0:
                        perf_parts.append(f"🎫 {metrics['total_tokens']} tokens")
                    if "tools_invoked" in metrics:
                        tools_invoked = metrics.get("tools_invoked", 0)
                        tools_selected = metrics.get("selected_tools_count", 0)
                        perf_parts.append(f"🔧 {tools_invoked}/{tools_selected} tools")

                    if perf_parts:
                        perf_info = " | ".join(perf_parts)
                        print(self.cli.styles.dim(f"  {perf_info}"))

                # 可选：显示选择的工具（仅在verbose模式或debug）
                if "selected_tools" in result and result["selected_tools"]:
                    tools = result["selected_tools"]
                    # 只显示前2个工具，避免显示过长
                    tools_display = ', '.join(tools[:2])
                    if len(tools) > 2:
                        tools_display += f', +{len(tools)-2} more'
                    print(self.cli.styles.dim(f"  📦 Selected tools: {tools_display}"))

                print()  # 额外换行分隔

        except Exception as e:
            error_msg = str(e)[:200] if len(str(e)) > 200 else str(e)
            print(f"❌ 生成响应错误: {type(e).__name__}: {error_msg}")

            # Print detailed error information
            import traceback
            import sys
            print(f"\n[DEBUG] Exception type: {type(e)}", file=sys.stderr, flush=True)
            print(f"[DEBUG] Exception args: {e.args}", file=sys.stderr, flush=True)
            print(f"[DEBUG] Exception str: {str(e)}", file=sys.stderr, flush=True)
            print(f"[DEBUG] Has __traceback__: {hasattr(e, '__traceback__')}", file=sys.stderr, flush=True)

            print("\n详细错误堆栈:", file=sys.stderr, flush=True)
            print("-" * 80, file=sys.stderr, flush=True)
            tb_lines = traceback.format_exception(type(e), e, e.__traceback__)
            for line in tb_lines:
                print(line, end='', file=sys.stderr, flush=True)
            print("-" * 80, file=sys.stderr, flush=True)

    def _show_help(self):
        """显示帮助"""
        self.cli.print_section("Concurrent chat commands")
        bullet = self.cli.styles.bullet()
        print(f"  {bullet} 直接描述您的地球物理问题")
        print(f"  {bullet} 使用 'exit' / 'quit' 结束会话，'help' 查看帮助，'clear' 清屏")
        print(f"  {bullet} 支持重力、磁法、地震、电磁法等分析")
        print()


async def run_codex_style_chat(cli: CLIInterface, claude_style: Optional[ClaudeCodeStyle] = None):
    """启动Codex风格的聊天"""
    chat = CodexStyleChat(cli, claude_style)
    await chat.start()
