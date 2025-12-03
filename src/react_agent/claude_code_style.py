"""Claude Code 2025 风格的 CLI 格式化工具

这个模块实现了 Claude Code 最新版本的 CLI 交互风格：
- 极简设计，无边框
- 用缩进区分角色（用户顶格，Agent缩进）
- 背景色只用于用户消息
- 浅紫色主题
"""

import shutil
import sys
import unicodedata
from typing import Callable, List, Optional, Tuple


def get_display_width(text: str) -> int:
    """计算字符串在终端中的显示宽度（考虑中文等宽字符）

    Args:
        text: 要计算宽度的字符串

    Returns:
        显示宽度（中文字符=2，英文字符=1）
    """
    width = 0
    for char in text:
        ea_width = unicodedata.east_asian_width(char)
        if ea_width in ("F", "W"):
            width += 2
        else:
            width += 1
    return width


class ClaudeCodeColors:
    """Claude Code 风格的颜色定义"""

    # 重置
    RESET = "\033[0m"

    # 样式
    DIM = "\033[2m"        # 暗淡（用于提示文字）
    BOLD = "\033[1m"       # 粗体
    ITALIC = "\033[3m"     # 斜体

    # 前景色
    BLACK = "\033[30m"     # 黑色（用于浅色背景上的文字）
    PURPLE = "\033[95m"    # 浅紫色（分隔线）
    CYAN = "\033[96m"      # 青色
    WHITE = "\033[97m"     # 白色
    GRAY = "\033[90m"      # 灰色

    # 背景色（用于用户消息）
    BG_LIGHT_GRAY = "\033[47m"   # 浅灰背景
    BG_LIGHT_BLUE = "\033[104m"  # 浅蓝背景（备选）
    BG_DARK_GRAY = "\033[100m"   # 暗灰背景（输入激活状态）

    # 特殊符号
    BULLET = "●"           # 用于工具调用
    PROMPT = ">"           # 输入提示符
    THINKING_ICON = "●"    # Thinking 图标


class ClaudeCodeStyle:
    """Claude Code 2025 风格的消息格式化器

    核心设计原则：
    1. 用户消息：顶格 + 浅色背景（只包围文字）
    2. Agent 消息：缩进2空格 + 无背景
    3. 系统消息/工具：顶格 + 特殊符号
    4. 极简提示符：浅紫色分隔线 + >
    """

    def __init__(self):
        self.colors = ClaudeCodeColors()

    # ========================================================================
    # 核心消息格式化
    # ========================================================================

    def format_user_message(self, text: str) -> str:
        """格式化用户消息：顶格 + 浅色背景 + 黑色文字

        Args:
            text: 用户输入的文本

        Returns:
            格式化后的字符串，每行都有 > 前缀和浅色背景

        Example:
            > 用户输入的内容
              ↑───────────↑
              浅色背景（只包围文字）
        """
        if not text:
            return ""

        bg = self.colors.BG_LIGHT_GRAY
        fg = self.colors.BLACK  # 黑色前景，确保文字可见
        reset = self.colors.RESET
        prompt = self.colors.PROMPT

        lines = text.split('\n')
        formatted_lines = []

        for line in lines:
            # 背景色 + 前景色，确保文字清晰可见
            formatted_line = f"{bg}{fg}{prompt} {line}{reset}"
            formatted_lines.append(formatted_line)

        return '\n'.join(formatted_lines)

    def format_agent_message(self, text: str) -> str:
        """格式化 Agent 消息：缩进2空格 + 无背景

        Args:
            text: Agent 回答的文本

        Returns:
            格式化后的字符串，每行缩进2空格

        Example:
              这是 Agent 的回答
              可以有多行
              通过缩进来区分
        """
        if not text:
            return ""

        lines = text.split('\n')
        # 每行缩进2个空格
        return '\n'.join([f"  {line}" for line in lines])

    # ========================================================================
    # 系统消息和工具调用
    # ========================================================================

    def format_tool_call(
        self,
        tool_name: str,
        args: Optional[str] = None,
        expandable: bool = True
    ) -> str:
        """格式化工具调用：顶格 + 特殊符号

        Args:
            tool_name: 工具名称
            args: 工具参数（可选）
            expandable: 是否可展开

        Returns:
            格式化的工具调用字符串

        Example:
            ● Read(src/main.py)    (ctrl+o to expand)
        """
        bullet = self.colors.BULLET
        dim = self.colors.DIM
        reset = self.colors.RESET

        # 构建参数部分
        args_str = args if args else ""

        # 展开提示
        expand_hint = ""
        if expandable:
            expand_hint = f"    {dim}(ctrl+o to expand){reset}"

        return f"{bullet} {tool_name}({args_str}){expand_hint}"

    def format_tool_result(
        self,
        tool_name: str,
        result_preview: Optional[str] = None,
        expandable: bool = True
    ) -> str:
        """格式化工具结果：与工具调用类似

        Args:
            tool_name: 工具名称
            result_preview: 结果预览（可选）
            expandable: 是否可展开

        Returns:
            格式化的工具结果字符串

        Example:
            ● Result: Read    (ctrl+o to expand)
        """
        bullet = self.colors.BULLET
        dim = self.colors.DIM
        reset = self.colors.RESET

        preview = f": {result_preview}" if result_preview else ""
        expand_hint = ""
        if expandable:
            expand_hint = f"    {dim}(ctrl+o to expand){reset}"

        return f"{bullet} Result: {tool_name}{preview}{expand_hint}"

    def format_thinking(self, collapsed: bool = True) -> str:
        """格式化 Thinking 块

        Args:
            collapsed: 是否折叠状态

        Returns:
            格式化的 Thinking 字符串

        Example:
            [●]Thinking…    (ctrl+o to expand)
        """
        icon = self.colors.THINKING_ICON
        dim = self.colors.DIM
        reset = self.colors.RESET

        if collapsed:
            expand_hint = f"    {dim}(ctrl+o to expand){reset}"
            return f"[{icon}]Thinking…{expand_hint}"
        else:
            # 展开状态（暂未实现详细内容）
            return f"[{icon}]Thinking (expanded)..."

    def format_system_message(self, text: str, icon: Optional[str] = None) -> str:
        """格式化系统消息：顶格 + 可选图标

        Args:
            text: 系统消息文本
            icon: 可选的图标（如 ✓ ✗ ⚠）

        Returns:
            格式化的系统消息

        Example:
            ✓ 操作成功
        """
        prefix = f"{icon} " if icon else ""
        return f"{prefix}{text}"

    # ========================================================================
    # 输入提示符和分隔线
    # ========================================================================

    def get_separator(self, width: Optional[int] = None) -> str:
        """获取浅紫色分隔线

        Args:
            width: 线条宽度，None 则填满终端宽度

        Returns:
            浅紫色水平线

        Example:
            ──────────────────────────────────────────────
        """
        if width is None:
            width = shutil.get_terminal_size().columns

        purple = self.colors.PURPLE
        reset = self.colors.RESET

        return f"{purple}{'─' * width}{reset}"

    def get_input_prompt(self, with_borders: bool = True) -> str:
        """获取输入提示符。

        Args:
            with_borders: 是否在提示符前额外留出空行。

        Returns:
            极简 `>` 提示符字符串。
        """
        prompt = self.colors.PROMPT

        if with_borders:
            # 输入时：保留空行 + 简洁提示符
            return f"\n{prompt} "
        else:
            # 简单提示符
            return f"{prompt} "

    def get_input_bottom_border(self) -> str:
        """获取输入框下边线（当前风格不再绘制下边线）。"""
        return ""

    def capture_user_input(
        self,
        on_toggle_shortcuts: Optional[Callable[[], None]] = None,
        on_hide_shortcuts: Optional[Callable[[], None]] = None,
        on_clear: Optional[Callable[[], None]] = None,
        on_cancel: Optional[Callable[[], None]] = None,
        *,
        context_percent: int = 100,
    ) -> Tuple[str, int]:
        """交互式捕获用户输入，支持多行粘贴。

        采用批量处理方式：
        - 粘贴时一次性读取所有内容，不逐字符渲染
        - 手动输入时正常渲染
        - Enter: 换行
        - Ctrl+D 或双Enter: 提交

        Returns:
            (用户原始输入, 渲染的行数) —— 行数用于后续清除输入框。
        """
        try:
            import termios
            import tty
            import select
        except ImportError:
            termios = None

        width = shutil.get_terminal_size().columns or 80
        frame_height = 2

        def _render_input_box(content: str, line_info: str = "") -> str:
            """渲染输入行"""
            prompt = self.colors.PROMPT + " "
            if line_info:
                prompt += line_info + " "
            prompt_width = get_display_width(prompt)
            max_content = width - prompt_width - 1
            display = content if get_display_width(content) <= max_content else content[:max_content-3] + "..."
            padding = max(width - prompt_width - get_display_width(display), 0)
            return (
                f"{self.colors.BG_DARK_GRAY}{self.colors.WHITE}"
                f"{prompt}{display}{' ' * padding}{self.colors.RESET}"
            )

        def _render_status(total_lines: int) -> str:
            """渲染状态栏"""
            if total_lines > 1:
                info = f"  {context_percent}% · {total_lines} lines · ↑↓ switch · Ctrl+D submit"
            else:
                info = f"  {context_percent}% context left · ? shortcuts · Ctrl+D submit"
            return f"{self.colors.DIM}{info.ljust(width)}{self.colors.RESET}"

        if termios is None or not sys.stdin.isatty():
            # Fallback
            print(_render_input_box("", ""))
            print(_render_status(1))
            sys.stdout.write("\033[2A\r")
            sys.stdout.flush()
            text = input()
            if text and on_hide_shortcuts:
                on_hide_shortcuts()
            return text, frame_height

        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)

        lines: List[str] = [""]
        cur_line = 0
        cur_col = 0
        last_enter = False

        def draw() -> None:
            """绘制当前状态"""
            nonlocal width
            width = shutil.get_terminal_size().columns or 80
            line_info = f"[{cur_line+1}/{len(lines)}]" if len(lines) > 1 else ""
            # 清除并重绘两行
            sys.stdout.write("\r\033[K")  # 清除当前行
            sys.stdout.write(_render_input_box(lines[cur_line], line_info))
            sys.stdout.write("\n\r\033[K")  # 下一行并清除
            sys.stdout.write(_render_status(len(lines)))
            sys.stdout.write("\033[A\r")  # 回到输入行
            # 定位光标
            prompt_len = get_display_width(self.colors.PROMPT + " ")
            if len(lines) > 1:
                prompt_len += get_display_width(f"[{cur_line+1}/{len(lines)}] ")
            col = prompt_len + get_display_width(lines[cur_line][:cur_col])
            if col > 0:
                sys.stdout.write(f"\033[{col}C")
            sys.stdout.flush()

        def read_all_available() -> str:
            """读取所有可用的输入（用于粘贴检测）"""
            result = ""
            while True:
                if select.select([sys.stdin], [], [], 0)[0]:
                    result += sys.stdin.read(1)
                else:
                    break
            return result

        try:
            tty.setraw(fd)

            # 初始绘制
            sys.stdout.write(_render_input_box("", "") + "\n")
            sys.stdout.write(_render_status(1) + "\n")
            sys.stdout.write("\033[2A\r")
            prompt_len = get_display_width(self.colors.PROMPT + " ")
            sys.stdout.write(f"\033[{prompt_len}C")
            sys.stdout.flush()

            while True:
                char = sys.stdin.read(1)

                # 检查是否有更多数据（粘贴操作）
                more_data = read_all_available()
                if more_data:
                    # 这是粘贴操作，批量处理
                    all_chars = char + more_data
                    for c in all_chars:
                        if c == '\r' or c == '\n':
                            # 换行
                            rest = lines[cur_line][cur_col:]
                            lines[cur_line] = lines[cur_line][:cur_col]
                            lines.insert(cur_line + 1, rest)
                            cur_line += 1
                            cur_col = 0
                        elif c.isprintable():
                            lines[cur_line] = lines[cur_line][:cur_col] + c + lines[cur_line][cur_col:]
                            cur_col += 1
                    # 粘贴完成后渲染一次
                    draw()
                    continue

                # 单字符处理（手动输入）
                if char == "?":
                    if len(lines) == 1 and lines[0] == "" and on_toggle_shortcuts:
                        on_toggle_shortcuts()
                        draw()
                    continue

                if char == "\x04":  # Ctrl+D
                    text = "\n".join(lines)
                    if text.strip():
                        break
                    raise EOFError

                if char == "\r" or char == "\n":
                    if last_enter and lines[cur_line] == "":
                        # 双Enter提交
                        if len(lines) > 1 and lines[-1] == "":
                            lines.pop()
                        break
                    rest = lines[cur_line][cur_col:]
                    lines[cur_line] = lines[cur_line][:cur_col]
                    lines.insert(cur_line + 1, rest)
                    cur_line += 1
                    cur_col = 0
                    last_enter = True
                    draw()
                    continue

                last_enter = False

                if char == "\x03":  # Ctrl+C
                    raise KeyboardInterrupt

                if char in ("\x7f", "\b"):  # Backspace
                    if cur_col > 0:
                        lines[cur_line] = lines[cur_line][:cur_col-1] + lines[cur_line][cur_col:]
                        cur_col -= 1
                    elif cur_line > 0:
                        prev = lines[cur_line - 1]
                        lines[cur_line - 1] = prev + lines[cur_line]
                        lines.pop(cur_line)
                        cur_line -= 1
                        cur_col = len(prev)
                    draw()
                    continue

                if char == "\x15":  # Ctrl+U
                    lines = [""]
                    cur_line = 0
                    cur_col = 0
                    draw()
                    continue

                if char == "\x1b":  # Escape
                    n1 = sys.stdin.read(1)
                    if n1 == "[":
                        n2 = sys.stdin.read(1)
                        if n2 == "A" and cur_line > 0:  # Up
                            cur_line -= 1
                            cur_col = min(cur_col, len(lines[cur_line]))
                            draw()
                        elif n2 == "B" and cur_line < len(lines) - 1:  # Down
                            cur_line += 1
                            cur_col = min(cur_col, len(lines[cur_line]))
                            draw()
                        elif n2 == "C" and cur_col < len(lines[cur_line]):  # Right
                            cur_col += 1
                            draw()
                        elif n2 == "D" and cur_col > 0:  # Left
                            cur_col -= 1
                            draw()
                    continue

                if char.isprintable():
                    if on_hide_shortcuts:
                        on_hide_shortcuts()
                    lines[cur_line] = lines[cur_line][:cur_col] + char + lines[cur_line][cur_col:]
                    cur_col += 1
                    draw()

        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

        if on_hide_shortcuts:
            on_hide_shortcuts()

        return "\n".join(lines), frame_height

    def replace_input_box_with_message(self, text: str, box_height: int) -> None:
        """清除输入框并显示格式化的用户消息。"""
        if box_height <= 0:
            return

        # 将光标移到输入框顶部并清空其下方区域
        sys.stdout.write(f"\033[{box_height}F")
        sys.stdout.write("\033[J")
        sys.stdout.flush()

        if text.strip():
            print(self.format_user_message(text.strip()))
            print()
        else:
            print()

    # ========================================================================
    # 布局和间距
    # ========================================================================

    def add_vertical_spacing(self, lines: int = 1) -> str:
        """添加垂直间距

        Args:
            lines: 空行数量

        Returns:
            空行字符串
        """
        return '\n' * lines

    # ========================================================================
    # 便捷方法
    # ========================================================================

    def format_conversation_turn(
        self,
        user_text: Optional[str] = None,
        agent_text: Optional[str] = None,
        tool_calls: Optional[list] = None,
        thinking: bool = False
    ) -> str:
        """格式化完整的对话轮次

        Args:
            user_text: 用户消息
            agent_text: Agent 回答
            tool_calls: 工具调用列表 [(name, args), ...]
            thinking: 是否显示 thinking

        Returns:
            格式化的完整对话轮次
        """
        parts = []

        # 用户消息
        if user_text:
            parts.append(self.format_user_message(user_text))
            parts.append(self.add_vertical_spacing(1))

        # Thinking
        if thinking:
            parts.append(self.format_thinking(collapsed=True))
            parts.append(self.add_vertical_spacing(1))

        # 工具调用
        if tool_calls:
            for tool_name, args in tool_calls:
                parts.append(self.format_tool_call(tool_name, args))
            parts.append(self.add_vertical_spacing(1))

        # Agent 回答
        if agent_text:
            parts.append(self.format_agent_message(agent_text))
            parts.append(self.add_vertical_spacing(1))

        return ''.join(parts)


# ========================================================================
# 全局单例实例（便于使用）
# ========================================================================

# 创建默认实例
default_style = ClaudeCodeStyle()

# 导出便捷函数
format_user_message = default_style.format_user_message
format_agent_message = default_style.format_agent_message
format_tool_call = default_style.format_tool_call
format_thinking = default_style.format_thinking
get_input_prompt = default_style.get_input_prompt
get_separator = default_style.get_separator
