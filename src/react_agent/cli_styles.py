"""Codex-inspired CLI utilities for GeoWorld.

The official OpenAI Codex CLI renders a very distinctive terminal experience:
magenta accents, `›` prompts, user messages highlighted with a subtle background
wash, and assistant output formatted as bullet lists.  This module mirrors those
conventions in Python so GeoWorld can present the same UI while reusing the
existing control flow.
"""

from __future__ import annotations

import asyncio
import os
import shutil
import sys
from typing import AsyncGenerator, Optional

try:
    from .claude_code_style import ClaudeCodeStyle
except ImportError:
    from claude_code_style import ClaudeCodeStyle  # type: ignore


def _supports_ansi() -> bool:
    return sys.stdout.isatty() and os.environ.get("TERM") not in {None, "", "dumb"}


class Colors:
    """ANSI escape sequences used throughout the Codex-styled UI."""

    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    GREEN = "\033[32m"
    RED = "\033[31m"
    YELLOW = "\033[33m"


class Icons:
    """Symbol palette aligned with Codex CLI."""

    PROMPT = "›"
    BULLET = "•"
    STATUS = BULLET
    TOOL = "●"
    THINKING = BULLET
    SPINNER_FRAMES = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")

    # Backwards-compatible aliases (legacy code/tests expect these attributes).
    SUCCESS = "✓"
    ERROR = "✗"
    WARNING = "⚠"
    INFO = "ℹ"
    EARTH = "🌍"
    DIAMOND = "◆"
    TOOLS = "🛠"
    WAVE = "🌊"
    ROCK = "🪨"
    MAGNET = "🧲"
    ELECTRIC = "⚡"


class CLIStyles:
    """Lightweight colour helpers that respect terminal capabilities."""

    def __init__(self) -> None:
        self._use_color = _supports_ansi()

    def _wrap(self, code: str, text: str) -> str:
        if not self._use_color:
            return text
        return f"{code}{text}{Colors.RESET}"

    def bold(self, text: str) -> str:
        return self._wrap(Colors.BOLD, text)

    def dim(self, text: str) -> str:
        return self._wrap(Colors.DIM, text)

    def accent(self, text: str) -> str:
        # Codex uses magenta as the primary accent.
        return self._wrap(Colors.MAGENTA, text)

    def info(self, text: str) -> str:
        return self._wrap(Colors.CYAN, text)

    def success(self, text: str) -> str:
        return self._wrap(Colors.GREEN, text)

    def warning(self, text: str) -> str:
        return self._wrap(Colors.YELLOW, text)

    def error(self, text: str) -> str:
        return self._wrap(Colors.RED, text)

    def bullet(self) -> str:
        return self.dim(Icons.BULLET)


class CLIInterface:
    """Presentation utilities that mirror Codex CLI output."""

    def __init__(self) -> None:
        self.styles = CLIStyles()
        self._message_style = ClaudeCodeStyle()
        self._shortcut_overlay_visible = False
        self._shortcut_overlay_lines = 0
        self._context_percent = 100

    # ----------------------------------------------------------------- basics
    def clear_screen(self) -> None:
        os.system("cls" if os.name == "nt" else "clear")
        self._shortcut_overlay_visible = False
        self._shortcut_overlay_lines = 0

    def print_header(self, title: str, subtitle: Optional[str] = None) -> None:
        print()
        print(self.styles.bold(self.styles.accent(title)))
        if subtitle:
            print(self.styles.dim(subtitle))
        print()

    def print_separator(self, char: str = "─", length: Optional[int] = None) -> None:
        length = length or shutil.get_terminal_size().columns or 80
        print(self.styles.dim(char * length))

    def print_section(self, title: str) -> None:
        print(f"\n{self.styles.bold(title)}")

    def print_capability(self, icon: str, title: str, description: str) -> None:
        bullet = self.styles.bullet()
        print(f"{bullet} {self.styles.bold(title)} – {description}")

    def print_tool(self, name: str, description: str) -> None:
        print(f"{self.styles.dim(Icons.TOOL)} {self.styles.bold(name)} – {description}")

    def print_status(self, status_type: str, message: str) -> None:
        prefix = self.styles.bullet()
        if status_type == "success":
            body = self.styles.success(message)
        elif status_type == "error":
            body = self.styles.error(message)
        elif status_type == "warning":
            body = self.styles.warning(message)
        else:
            body = self.styles.info(message)
        print(f"{prefix} {body}")

    def display_user_message(self, text: str) -> None:
        self.hide_shortcut_overlay()
        formatted = self._message_style.format_user_message(text)
        if formatted:
            print(formatted)
            print()

    # ----------------------------------------------------------------- prompt
    def get_prompt(self, prefix: Optional[str] = None) -> str:
        prompt_symbol = self.styles.accent(Icons.PROMPT)
        return f"{prompt_symbol} "

    def print_prompt_footer(self, context_percent: int | None = None) -> None:
        if context_percent is not None:
            self.set_context_percent(context_percent)
        footer = f"  {self._context_percent}% context left · ? for shortcuts"
        print(self.styles.dim(footer))

    def set_context_percent(self, percent: float | int) -> None:
        try:
            value = int(round(float(percent)))
        except (ValueError, TypeError):
            value = 100
        self._context_percent = max(0, min(100, value))

    @property
    def context_percent(self) -> int:
        return self._context_percent

    def _shortcut_overlay_linespec(self) -> list[str]:
        bullet = self.styles.bullet()
        indent = "  "
        return [
            "",
            indent + self.styles.bold(self.styles.accent("Shortcut Reference")),
            indent + f"{bullet} {self.styles.accent('?')} — 显示此快捷键说明",
            indent + f"{bullet} {self.styles.accent('clear')} — 清屏并保留会话",
            indent + f"{bullet} {self.styles.accent('help')} — 查看可用命令",
            indent + f"{bullet} {self.styles.accent('exit / quit / q')} — 退出 GeoWorld CLI",
        ]

    def show_shortcut_overlay(self) -> None:
        if self._shortcut_overlay_visible:
            return
        lines = self._shortcut_overlay_linespec()
        sys.stdout.write("\033[s")  # save cursor (prompt) position
        for line in lines:
            sys.stdout.write("\n")
            if line:
                sys.stdout.write(line)
        sys.stdout.write("\033[u")  # restore cursor to prompt
        sys.stdout.flush()
        self._shortcut_overlay_visible = True
        self._shortcut_overlay_lines = len(lines)

    def hide_shortcut_overlay(self) -> None:
        if not self._shortcut_overlay_visible:
            return
        sys.stdout.write("\033[s")  # save prompt position
        for idx in range(self._shortcut_overlay_lines):
            sys.stdout.write("\033[B")  # move down to overlay line
            sys.stdout.write("\r\033[2K")  # clear entire line
        sys.stdout.flush()
        sys.stdout.write("\033[u")  # restore to prompt
        sys.stdout.flush()
        self._shortcut_overlay_visible = False
        self._shortcut_overlay_lines = 0

    def toggle_shortcut_overlay(self) -> None:
        if self._shortcut_overlay_visible:
            self.hide_shortcut_overlay()
        else:
            self.show_shortcut_overlay()

    @property
    def shortcut_overlay_visible(self) -> bool:
        return self._shortcut_overlay_visible

    # --------------------------------------------------------------- thinking
    def show_thinking(self, message: str = "Working") -> None:
        bullet = self.styles.bullet()
        info = self.styles.dim(message)
        print(f"{bullet} {info}")

    # -------------------------------------------------------------- streaming
    async def stream_response(
        self,
        text: str,
        typing_speed: float = 0.02,
        is_agent: bool = True,
        show_prefix: bool = True,
    ) -> None:
        if show_prefix:
            print()

        prefix = ""
        indent = ""
        if is_agent:
            prefix = f"{self.styles.bullet()} "
            indent = "  "
        if show_prefix:
            print(prefix, end="", flush=True)

        for char in text:
            print(char, end="", flush=True)
            if char == "\n" and is_agent:
                print(indent, end="", flush=True)
            if typing_speed > 0:
                await asyncio.sleep(typing_speed)

        if show_prefix:
            print()

    async def stream_with_chunks(
        self,
        content_stream: AsyncGenerator[str, None],
        typing_speed: float = 0.01,
    ) -> None:
        print()
        prefix = f"{self.styles.bullet()} "
        indent = "  "
        print(prefix, end="", flush=True)

        async for chunk in content_stream:
            for char in chunk:
                print(char, end="", flush=True)
                if char == "\n":
                    print(indent, end="", flush=True)
                if typing_speed > 0:
                    await asyncio.sleep(typing_speed)

        print()

    # ========================================================================
    # Phase 6.2: 智能化可视化方法
    # ========================================================================

    def display_tool_recommendation(self, recommendations: list[dict], show_details: bool = True) -> None:
        """Display intelligent tool recommendations with scores and reasons.

        Args:
            recommendations: List of recommendation dicts with 'skill', 'score', 'reason' keys
            show_details: Whether to show detailed reasons (default: True)
        """
        if not recommendations:
            return

        # Header
        print()
        header = self.styles.bold(self.styles.accent("🔧 Smart Tool Selection"))
        print(f"{header}")
        print(self.styles.dim("─" * 60))

        # Show up to 5 recommendations
        for i, rec in enumerate(recommendations[:5], 1):
            skill = rec["skill"]
            score = rec["score"]
            reason = rec.get("reason", "Recommended")

            # Tool name and category (handle both string and enum)
            name = self.styles.bold(skill.name)
            cat_value = skill.category.value if hasattr(skill.category, 'value') else str(skill.category)
            category = self.styles.dim(f"({cat_value})")
            print(f"{i}. {name} {category}")

            # Score bar visualization
            score_bar = self._render_score_bar(score)
            print(f"   Score: {score_bar} {self.styles.info(f'{score:.2f}')}")

            # Reason (if show_details)
            if show_details and reason:
                # Wrap long reasons
                reason_text = self._wrap_text(reason, width=54, indent="   ")
                print(self.styles.dim(reason_text))

            if i < len(recommendations[:5]):
                print()  # Blank line between recommendations

        print(self.styles.dim("─" * 60))
        print()

    def _render_score_bar(self, score: float, width: int = 10) -> str:
        """Render a visual score bar.

        Args:
            score: Score value between 0 and 1
            width: Width of the bar in characters

        Returns:
            Colored score bar string
        """
        filled = int(score * width)
        empty = width - filled

        # Choose color based on score
        if score >= 0.8:
            color_func = self.styles.success
        elif score >= 0.5:
            color_func = self.styles.info
        elif score >= 0.3:
            color_func = self.styles.warning
        else:
            color_func = self.styles.dim

        bar = "█" * filled + "░" * empty
        return color_func(bar)

    def _wrap_text(self, text: str, width: int = 60, indent: str = "") -> str:
        """Wrap text to specified width with indentation.

        Args:
            text: Text to wrap
            width: Maximum width per line
            indent: String to prepend to each line

        Returns:
            Wrapped text string
        """
        words = text.split()
        lines = []
        current_line = []
        current_length = len(indent)

        for word in words:
            word_len = len(word)
            if current_length + word_len + 1 <= width:
                current_line.append(word)
                current_length += word_len + 1
            else:
                if current_line:
                    lines.append(indent + " ".join(current_line))
                current_line = [word]
                current_length = len(indent) + word_len

        if current_line:
            lines.append(indent + " ".join(current_line))

        return "\n".join(lines)

    def display_performance_metrics(self, metrics: dict) -> None:
        """Display performance metrics in a beautiful format.

        Args:
            metrics: Dictionary containing performance data
        """
        if not metrics:
            return

        # Build metric parts
        parts = []

        # Response time
        if "last_response_time" in metrics:
            time_val = metrics["last_response_time"]
            time_str = self.styles.info(f"{time_val:.2f}s")
            parts.append(f"⏱️  {time_str}")

        # Token usage
        if "total_tokens" in metrics and metrics["total_tokens"] > 0:
            tokens = metrics["total_tokens"]
            token_str = self.styles.info(f"{tokens:,}")
            parts.append(f"🎫 {token_str} tokens")

            # Show breakdown if available
            if "prompt_tokens" in metrics and "completion_tokens" in metrics:
                prompt = metrics["prompt_tokens"]
                completion = metrics["completion_tokens"]
                breakdown = self.styles.dim(f"({prompt}+{completion})")
                parts[-1] += f" {breakdown}"

        # Tool statistics
        if "tools_invoked" in metrics:
            invoked = metrics.get("tools_invoked", 0)
            selected = metrics.get("selected_tools_count", 0)
            if selected > 0:
                tool_str = self.styles.info(f"{invoked}/{selected}")
                parts.append(f"🔧 {tool_str} tools")

        # Display in a single line if we have metrics
        if parts:
            metric_line = " | ".join(parts)
            print(self.styles.dim(f"  {metric_line}"))


# ---------------------------------------------------------------------------
# Entry helpers
# ---------------------------------------------------------------------------

def create_welcome_screen() -> None:
    """Display a minimal Codex-style splash."""
    cli = CLIInterface()
    cli.clear_screen()
    cli.print_header(
        "Codex CLI – GeoWorld",
        "Local exploration with Codex-grade terminal UX",
    )
    cli.print_status("info", "Type your prompt or enter ? for shortcuts")
    print(f"{cli.styles.bullet()} Example: \"分析重力异常数据\"")
    print(f"{cli.styles.bullet()} Example: \"解释地震记录\"")
