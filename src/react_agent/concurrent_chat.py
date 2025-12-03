#!/usr/bin/env python3
"""并发聊天处理模块

实现持续显示对话框和中断功能，参考codex的交互模式。
"""

import asyncio
import sys
import threading
import time
from typing import List, Optional, Any
from dataclasses import dataclass
from enum import Enum

from langchain_core.messages import AnyMessage, HumanMessage, AIMessage

# Import CLI components
try:
    from .cli_styles import CLIInterface
    from .claude_code_style import ClaudeCodeStyle
    from .context import Context
    from .graph import graph
    from .utils import get_message_text
except ImportError:
    try:
        from cli_styles import CLIInterface
        from claude_code_style import ClaudeCodeStyle
        from context import Context
        from graph import graph
        from utils import get_message_text
    except ImportError as e:
        print(f"Import error: {e}")
        # 如果导入失败，定义基本的占位符
        CLIInterface = None
        ClaudeCodeStyle = None


class ChatState(Enum):
    """聊天状态枚举"""
    WAITING_INPUT = "waiting_input"
    PROCESSING = "processing"
    INTERRUPTED = "interrupted"
    STOPPING = "stopping"


@dataclass
class ChatMessage:
    """聊天消息数据结构"""
    content: str
    message_type: str  # "user", "agent", "system"
    timestamp: float


class ConcurrentChatManager:
    """并发聊天管理器"""

    def __init__(self, cli: CLIInterface, claude_style: Optional[ClaudeCodeStyle] = None):
        self.cli = cli
        self.claude_style = claude_style
        self.context = Context()
        self.messages: List[AnyMessage] = []

        # 并发控制
        self.state = ChatState.WAITING_INPUT
        self.input_queue = asyncio.Queue()
        self.interrupt_event = asyncio.Event()
        self.shutdown_event = asyncio.Event()

        # 当前处理的任务
        self.current_agent_task: Optional[asyncio.Task] = None
        self.input_task: Optional[asyncio.Task] = None

    async def start_concurrent_chat(self) -> None:
        """启动并发聊天模式"""
        print("🚀 启动并发聊天模式 - 随时可输入和中断")
        print("💡 在agent回答期间随时输入新问题来中断当前回答")
        print()

        try:
            # 启动输入监听任务
            self.input_task = asyncio.create_task(self._input_listener())

            # 主事件循环
            await self._main_chat_loop()

        except KeyboardInterrupt:
            print("\n\n⏹️  聊天已中断")
        finally:
            await self._cleanup()

    async def _input_listener(self) -> None:
        """持续监听用户输入"""
        loop = asyncio.get_event_loop()

        while not self.shutdown_event.is_set():
            try:
                # 显示输入提示
                if self.state == ChatState.PROCESSING:
                    prompt = f"\r{self.cli.styles.dim('💬 输入新问题中断当前回答:')} "
                else:
                    prompt = f"\n{self.cli.styles.accent('🌍 GeoWorld')} {self.cli.styles.dim('>')} "

                # 在线程池中运行输入捕获
                user_input = await loop.run_in_executor(None, input, prompt)

                if user_input and user_input.strip():
                    await self.input_queue.put(user_input.strip())

            except (EOFError, KeyboardInterrupt):
                break
            except Exception as e:
                print(f"输入监听错误: {e}")
                await asyncio.sleep(0.1)


    async def _main_chat_loop(self) -> None:
        """主聊天循环"""
        while not self.shutdown_event.is_set():
            try:
                # 等待用户输入
                self.state = ChatState.WAITING_INPUT
                user_input = await self.input_queue.get()

                # 处理特殊命令
                if user_input.lower() in {'exit', 'quit', 'q'}:
                    print("\n👋 感谢使用! Goodbye!")
                    break
                elif user_input.lower() == 'help':
                    self._show_help()
                    continue
                elif user_input.lower() == 'clear':
                    self.cli.clear_screen()
                    continue

                # 如果当前有agent任务在运行，先中断它
                if self.current_agent_task and not self.current_agent_task.done():
                    print(f"\n⏸️  中断当前回答，处理新问题: {user_input}")
                    self.interrupt_event.set()
                    await self._cancel_current_task()

                # 处理新的用户输入
                await self._process_user_input(user_input)

            except Exception as e:
                print(f"\n❌ 聊天循环错误: {e}")

    async def _process_user_input(self, user_input: str) -> None:
        """处理用户输入并生成agent响应"""
        self.state = ChatState.PROCESSING
        self.interrupt_event.clear()

        # 添加用户消息
        self.messages.append(HumanMessage(content=user_input))

        # 显示思考动画
        self.cli.show_thinking("正在分析您的问题")

        # 启动agent响应任务
        self.current_agent_task = asyncio.create_task(
            self._generate_agent_response()
        )

        try:
            await self.current_agent_task
        except asyncio.CancelledError:
            print("\n🔄 任务已被中断")
        except Exception as e:
            print(f"\n❌ 处理错误: {e}")
        finally:
            self.state = ChatState.WAITING_INPUT

    async def _generate_agent_response(self) -> None:
        """生成并显示agent响应（可中断）"""
        try:
            # 调用LangGraph agent
            result = await graph.ainvoke({"messages": self.messages}, context=self.context)
            self.messages = list(result["messages"])

            # 获取AI响应
            ai_message = self.messages[-1]
            if isinstance(ai_message, AIMessage):
                response_text = get_message_text(ai_message)

                # 流式输出响应（带中断检查）
                await self._stream_response_with_interruption(response_text)

        except Exception as e:
            print(f"\n❌ Agent响应错误: {e}")

    async def _stream_response_with_interruption(self, text: str) -> None:
        """流式输出响应，支持中断"""
        # 显示Agent前缀
        prefix = self.cli.styles.bold(self.cli.styles.accent("Agent")) + ": "
        print(f"\n{prefix}", end='', flush=True)

        # 逐字符输出，定期检查中断
        for i, char in enumerate(text):
            # 检查中断事件
            if self.interrupt_event.is_set():
                print(f"\n\n⚡ 回答被中断在第{i+1}个字符")
                return

            print(char, end='', flush=True)
            await asyncio.sleep(0.01)  # 轻微延迟

            # 每10个字符检查一次中断
            if i % 10 == 0:
                await asyncio.sleep(0.001)  # 让其他任务有机会运行

        print()  # 结束换行

    async def _cancel_current_task(self) -> None:
        """取消当前agent任务"""
        if self.current_agent_task:
            self.current_agent_task.cancel()
            try:
                await self.current_agent_task
            except asyncio.CancelledError:
                pass

    def _show_help(self) -> None:
        """显示帮助信息"""
        print("\n📖 并发聊天模式帮助:")
        print("  • 随时输入问题，无需等待回答完成")
        print("  • 新输入会自动中断当前回答")
        print("  • 输入 'exit'、'quit' 或 'q' 退出")
        print("  • 输入 'clear' 清屏")
        print("  • 输入 'help' 显示此帮助")

    async def _cleanup(self) -> None:
        """清理资源"""
        self.shutdown_event.set()

        if self.current_agent_task:
            self.current_agent_task.cancel()

        if self.input_task:
            self.input_task.cancel()

        # 等待任务完成
        for task in [self.current_agent_task, self.input_task]:
            if task:
                try:
                    await task
                except asyncio.CancelledError:
                    pass


async def run_concurrent_chat(cli: CLIInterface, claude_style: Optional[ClaudeCodeStyle] = None) -> None:
    """运行并发聊天模式"""
    manager = ConcurrentChatManager(cli, claude_style)
    await manager.start_concurrent_chat()