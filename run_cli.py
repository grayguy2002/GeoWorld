#!/usr/bin/env python3
"""GeoWorld V2 CLI Application

A beautiful, professional CLI interface for geophysical exploration and analysis.
Built on LangGraph ReAct agent architecture with comprehensive geophysical tools.
"""

import asyncio
import os
import sys
from pathlib import Path
from typing import List

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage

# Ensure stdout/stderr always tolerate emoji/surrogate pairs on Windows terminals.
for stream_name in ("stdout", "stderr"):
    stream = getattr(sys, stream_name, None)
    if stream is not None and hasattr(stream, "reconfigure"):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except ValueError:
            pass

# Add src directory to Python path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Import CLI styles directly to avoid complex dependencies
sys.path.insert(0, str(Path(__file__).parent / "src" / "react_agent"))

try:
    import cli_styles
    CLIInterface = cli_styles.CLIInterface
    create_welcome_screen = cli_styles.create_welcome_screen
except ImportError as e:
    print(f"❌ Failed to import CLI styles: {e}")
    sys.exit(1)

# Import Claude Code style
try:
    from react_agent.claude_code_style import ClaudeCodeStyle
    claude_style = ClaudeCodeStyle()
except ImportError as e:
    print(f"⚠️  Claude Code style not available: {e}")
    claude_style = None

# Try to import agent components for full functionality
AGENT_AVAILABLE = False
CONCURRENT_AVAILABLE = False
try:
    from react_agent import Context, graph
    from react_agent.utils import compute_context_percent, get_message_text
    AGENT_AVAILABLE = True

    # Try to import concurrent chat functionality
    try:
        from react_agent.codex_style_chat import run_codex_style_chat
        CONCURRENT_AVAILABLE = True
    except ImportError as ce:
        print(f"⚠️  Concurrent chat not available: {ce}")

except ImportError as e:
    print(f"⚠️  Agent components not available: {e}")
    print("🔧 Running in CLI-only mode")

# Try to import skills system (Phase 4)
SKILLS_AVAILABLE = False
try:
    from react_agent.skills_system import (
        initialize_skills_system,
        handle_skills_command,
    )
    SKILLS_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  Skills system not available: {e}")


def _format_turn(message: AnyMessage) -> str:
    """Format message content for display."""
    if AGENT_AVAILABLE:
        return get_message_text(message)
    else:
        # Fallback for when utils not available
        content = getattr(message, "content", "")
        if isinstance(content, str):
            return content
        return str(content)


def _update_context_meter(cli: CLIInterface, model_name: str, message: AnyMessage) -> None:
    percent = compute_context_percent(model_name, message)
    if percent is not None:
        cli.set_context_percent(percent)


async def run_agent_chat(cli: CLIInterface, max_turns: int | None = None) -> None:
    """Run the agent chat with full LangGraph functionality."""
    if not AGENT_AVAILABLE:
        cli.print_status("error", "代理功能不可用，请检查依赖安装")
        return

    context = Context()
    messages: List[AnyMessage] = []
    turns = 0

    # Phase 6.2修复: 维护完整state以支持多轮对话上下文
    state = {
        "selected_tools": [],
        "tool_selection_reason": {},
        "performance_metrics": {},
        # Phase 5: 工作流状态
        "current_workflow_id": "",
        "workflow_artifacts": {},
        "context_summaries": [],
    }

    cli.print_status("success", "Codex agent ready")
    cli.print_status("info", "Ctrl+C to interrupt · ? for shortcuts")
    print(f"{cli.styles.bullet()} Ready when you are.")
    print()

    while True:
        if max_turns is not None and turns >= max_turns:
            cli.print_status("info", "达到对话轮次上限")
            break

        try:
            # Get user input using Claude Code style prompt
            if claude_style:
                raw_text, box_height = claude_style.capture_user_input(
                    on_toggle_shortcuts=cli.toggle_shortcut_overlay,
                    on_hide_shortcuts=cli.hide_shortcut_overlay,
                    context_percent=cli.context_percent,
                )
                claude_style.replace_input_box_with_message(raw_text, box_height)
                user_input = raw_text.strip()
            else:
                cli.print_prompt_footer()
                user_input = input(cli.get_prompt()).strip()
                if user_input and user_input != '?':
                    cli.hide_shortcut_overlay()
                    cli.display_user_message(user_input)

            # Handle special commands
            if user_input == '?':
                cli.toggle_shortcut_overlay()
                continue
            if user_input.lower() in {'exit', 'quit', 'q'}:
                cli.print_status("success", "Session ended – thanks for using GeoWorld")
                break
            elif user_input.lower() == 'help':
                show_help(cli)
                continue
            elif user_input.lower() == 'examples':
                show_examples(cli)
                continue
            elif user_input.lower() == 'clear':
                cli.clear_screen()
                create_welcome_screen()
                continue
            elif not user_input:
                continue

            # Phase 4: Handle /skills commands
            if user_input.startswith('/skills'):
                if SKILLS_AVAILABLE:
                    command_parts = user_input.split()
                    result = handle_skills_command(command_parts)
                    print(result)
                else:
                    cli.print_status("warning", "技能系统不可用")
                continue

            # Phase 6.2: 显示智能工具推荐（如果启用）
            if context.show_tool_recommendations and SKILLS_AVAILABLE:
                try:
                    from react_agent.skills_system import ContextAwareRecommender

                    recommendations = ContextAwareRecommender.recommend_skills_for_query(
                        user_input,
                        max_recommendations=context.max_tools
                    )

                    # Phase 6.2修复: 检查是否会复用之前的工具
                    # 避免显示fallback推荐（如knowledge）与实际使用的工具不一致
                    if recommendations and state.get("selected_tools"):
                        # 检测是否是低分fallback推荐（通常是knowledge工具）
                        is_fallback = (
                            len(recommendations) == 1 and
                            recommendations[0]["score"] <= 0.5 and
                            recommendations[0].get("reason") == "通用知识查询"
                        )

                        if is_fallback:
                            # 新查询没有明确关键词，实际会复用之前的工具
                            # 显示复用提示而不是误导性的knowledge推荐
                            from react_agent.skills_system import get_all_skills
                            all_skills = get_all_skills()

                            reused_recommendations = []
                            for tool_name in state["selected_tools"][:context.max_tools]:
                                matching_skills = [s for s in all_skills if s.tool.name == tool_name]
                                if matching_skills:
                                    reused_recommendations.append({
                                        "skill": matching_skills[0],
                                        "score": 0.9,  # 高分表示确定复用
                                        "reason": "复用上一轮工具（话题延续）"
                                    })

                            if reused_recommendations:
                                cli.display_tool_recommendation(reused_recommendations, show_details=True)
                        else:
                            # 正常的高分推荐，显示
                            cli.display_tool_recommendation(recommendations, show_details=True)
                    elif recommendations:
                        # 没有之前的工具，正常显示推荐
                        cli.display_tool_recommendation(recommendations, show_details=True)

                except Exception as e:
                    # 静默失败，不影响主流程
                    pass

            # Show processing animation
            cli.show_thinking("Working…")

            # Add user message and invoke agent
            messages.append(HumanMessage(content=user_input))

            # Phase 5: 工作流检测提示已在 graph.py 的 intent_router_node 中处理
            # 如果检测到工作流，会在 stderr 打印进度

            try:
                # Phase 6.2修复: 传递完整state而不只是messages
                # 这样tool selection等状态可以在对话轮次间保持
                graph_input = {
                    "messages": messages,
                    **state  # 包含selected_tools, tool_selection_reason, performance_metrics
                }

                # 获取完整响应后进行流式展示
                # 增加递归限制以支持复杂多步骤工作流（默认25，复杂任务需要更多）
                result = await graph.ainvoke(
                    graph_input,
                    context=context,
                    config={"recursion_limit": 50}  # 支持最多 ~15 个工具调用
                )
                messages = list(result["messages"])

                # Phase 6.2修复: 保存state字段以便下一轮对话复用
                if "selected_tools" in result:
                    state["selected_tools"] = result["selected_tools"]
                if "tool_selection_reason" in result:
                    state["tool_selection_reason"] = result["tool_selection_reason"]
                if "performance_metrics" in result:
                    state["performance_metrics"] = result["performance_metrics"]

                # Phase 5: 保存工作流状态
                if "workflow_artifacts" in result:
                    state["workflow_artifacts"] = result["workflow_artifacts"]
                if "context_summaries" in result:
                    state["context_summaries"] = result["context_summaries"]
                # 清除 current_workflow_id（工作流完成后自动清除）
                state["current_workflow_id"] = result.get("current_workflow_id", "")

                # Get the AI response
                ai_message = messages[-1]
                if not isinstance(ai_message, AIMessage):
                    cli.print_status("warning", "响应格式异常，原样显示")

                # 使用流式输出展示响应
                response_text = _format_turn(ai_message)
                _update_context_meter(cli, context.model, ai_message)

                # 始终使用流式输出，无论是否有Claude Code样式
                await cli.stream_response(response_text, typing_speed=0.012, is_agent=True)
                print()

                # Phase 6.1: 显示性能指标和工具选择信息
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
                        print(cli.styles.dim(f"  {perf_info}"))

                # 可选：显示选择的工具（仅在verbose模式或首次）
                if "selected_tools" in result and result["selected_tools"] and turns == 1:
                    tools = result["selected_tools"]
                    tools_display = ', '.join(tools[:2])
                    if len(tools) > 2:
                        tools_display += f', +{len(tools)-2} more'
                    print(cli.styles.dim(f"  📦 Selected tools: {tools_display}"))

                print()  # 额外换行分隔
                turns += 1

            except Exception as e:
                cli.print_status("error", f"代理处理出错: {str(e)}")
                # Remove the failed message to maintain conversation state
                if messages and isinstance(messages[-1], HumanMessage):
                    messages.pop()

        except (EOFError, KeyboardInterrupt):
            print("\n")
            cli.print_status("info", "会话结束")
            break
        except Exception as e:
            cli.print_status("error", f"意外错误: {str(e)}")


def main():
    """Main CLI application entry point."""
    # Initialize CLI interface
    cli = CLIInterface()

    # Show welcome screen
    create_welcome_screen()

    # Phase 4: Initialize skills system
    if SKILLS_AVAILABLE and AGENT_AVAILABLE:
        try:
            from react_agent.tools_extended import ALL_GEOPHYSICS_TOOLS
            cli.print_status("info", "Initializing skills system...")
            initialize_skills_system(ALL_GEOPHYSICS_TOOLS)
            cli.print_status("success", "Skills system ready! Try '/skills help'")
        except Exception as e:
            cli.print_status("warning", f"Skills system initialization failed: {e}")

    if AGENT_AVAILABLE:
        cli.print_status("info", "GeoWorld is connected to the Codex agent stack")

        if CONCURRENT_AVAILABLE:
            cli.print_status("info", "Starting concurrent chat mode (interruptible)")
            try:
                asyncio.run(run_codex_style_chat(cli, claude_style))
            except Exception as e:
                cli.print_status("error", f"Concurrent mode failed: {str(e)} — falling back to standard chat")
                asyncio.run(run_agent_chat(cli))
        else:
            cli.print_status("info", "Starting standard chat mode")
            asyncio.run(run_agent_chat(cli))
    else:
        cli.print_status("warning", "Agent stack unavailable — CLI runs in UI-only mode")
        asyncio.run(fallback_mode(cli))


async def fallback_mode(cli: CLIInterface):
    """Fallback mode when agent is not available."""
    cli.print_status("warning", "Agent graph unavailable — running in CLI-only mode")
    print(f"{cli.styles.bullet()} Ready for manual exploration.")
    print()

    # Simple interaction loop without agent
    while True:
        try:
            # Get user input with Claude Code style
            if claude_style:
                raw_text, box_height = claude_style.capture_user_input(
                    on_toggle_shortcuts=cli.toggle_shortcut_overlay,
                    on_hide_shortcuts=cli.hide_shortcut_overlay,
                    context_percent=cli.context_percent,
                )
                claude_style.replace_input_box_with_message(raw_text, box_height)
                user_input = raw_text.strip()
            else:
                cli.print_prompt_footer()
                user_input = input(cli.get_prompt()).strip()
                if user_input and user_input != '?':
                    cli.hide_shortcut_overlay()
                    cli.display_user_message(user_input)

            # Handle special commands
            if user_input == '?':
                cli.toggle_shortcut_overlay()
                continue
            if user_input.lower() in {'exit', 'quit', 'q'}:
                cli.print_status("success", "Session ended – thanks for using GeoWorld")
                break
            elif user_input.lower() == 'help':
                show_help(cli)
                continue
            elif user_input.lower() == 'examples':
                show_examples(cli)
                continue
            elif user_input.lower() == 'clear':
                cli.clear_screen()
                create_welcome_screen()
                continue
            elif user_input.startswith('/skills'):
                # Phase 4: Handle /skills commands (also in fallback mode)
                if SKILLS_AVAILABLE:
                    command_parts = user_input.split()
                    result = handle_skills_command(command_parts)
                    print(result)
                else:
                    cli.print_status("warning", "技能系统不可用")
                continue
            elif not user_input:
                continue

            # Show processing animation
            cli.show_thinking("Working…")

            # Simple echo response with streaming
            echo_msg = f"You said: {user_input}\nAgent features are disabled in this mode."
            try:
                await cli.stream_response(echo_msg, typing_speed=0.015, is_agent=True)
                print()
            except Exception:
                # Fallback to static display if streaming fails
                cli.print_status("info", f"You said: {user_input}")
                cli.print_status("warning", "Agent features are disabled in this mode.")
                print()

        except (EOFError, KeyboardInterrupt):
            print("\n")
            cli.print_status("info", "Session ended")
            break
        except Exception as e:
            cli.print_status("error", f"Unexpected error: {str(e)}")


def show_help(cli: CLIInterface):
    """显示帮助信息"""
    cli.print_section("Commands")
    bullet = cli.styles.bullet()
    print(f"  {bullet} {cli.styles.accent('help')} — 显示此帮助信息")
    print(f"  {bullet} {cli.styles.accent('examples')} — 查看使用示例")
    print(f"  {bullet} {cli.styles.accent('clear')} — 清除屏幕并重置界面")
    if SKILLS_AVAILABLE:
        print(f"  {bullet} {cli.styles.accent('/skills <command>')} — 技能系统命令 (试试 '/skills help')")
    print(f"  {bullet} {cli.styles.accent('exit / quit / q')} — 退出程序")

    cli.print_section("地球物理问题建议")
    print(f"  {bullet} 直接描述您的问题，例如：\"计算重力异常\"")
    print(f"  {bullet} 提供可用的数据与参数以获得定量分析")
    print(f"  {bullet} 可以请求公式推导、理论解释或工作流程")

    cli.print_section("支持的方法")
    print(f"  {bullet} 重力勘探 (Gravity)")
    print(f"  {bullet} 磁法勘探 (Magnetic)")
    print(f"  {bullet} 地震勘探 (Seismic)")
    print(f"  {bullet} 电磁法 (Electromagnetic)")
    print(f"  {bullet} 遥感技术 (Remote Sensing)")

    cli.print_separator()


def show_examples(cli: CLIInterface):
    """显示使用示例"""
    cli.print_section("示例提示")
    bullet = cli.styles.bullet()
    print(f"  {bullet} 计算地震波传播时间（震源深度5km，距离10km）")
    print(f"  {bullet} 分析地震波形，比较 P 波与 S 波到达时间")
    print(f"  {bullet} 计算球体重力异常（半径100m，密度差0.5g/cm³）")
    print(f"  {bullet} 解释区域磁异常并推断地质构造")
    print(f"  {bullet} 设计电阻率测深流程或处理野外数据")

    cli.print_separator()


def check_environment():
    """检查运行环境"""
    # Check if virtual environment is activated
    if not hasattr(sys, 'real_prefix') and not (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print("[warn] 虚拟环境可能未激活，建议执行: source ../.venv/bin/activate")
        print()

    # Check for .env file
    env_file = Path(".env")
    if not env_file.exists():
        env_example = Path(".env.example")
        if env_example.exists():
            print("[hint] 请复制 .env.example 为 .env 并配置所需的 API 密钥")
            print("       cp .env.example .env")
            print()


if __name__ == "__main__":
    # Check environment before starting
    check_environment()

    # Run the main function
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 程序已退出")
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)
