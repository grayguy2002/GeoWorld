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
from typing import List, Optional, Tuple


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

    def capture_user_input(self) -> Tuple[str, int]:
        """交互式捕获用户输入，并即时渲染浅灰背景输入框。

        Returns:
            (用户原始输入, 渲染的行数) —— 行数用于后续清除输入框。
        """
        # 非 TTY 环境或无法使用 termios 时回退到简单输入
        try:
            import termios
            import tty
        except ImportError:
            text = input(self.get_input_prompt(with_borders=True))
            bottom_border = self.get_input_bottom_border()
            if bottom_border:
                print(bottom_border)
            return text, 1

        if not sys.stdin.isatty():
            text = input(self.get_input_prompt(with_borders=True))
            bottom_border = self.get_input_bottom_border()
            if bottom_border:
                print(bottom_border)
            return text, 1

        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)

        buffer: List[str] = [""]
        cursor_line = 0
        cursor_col = 0
        rendered_lines = 0
        last_drawn_cursor_line = 0
        prompt_display_width = 2  # '> ' 提示符宽度

        padding_above = 1
        padding_below = 1
        lines_before_content = 1 + padding_above  # 顶部边线 + 上方内边距
        anchor_saved = False

        def render() -> None:
            nonlocal rendered_lines, last_drawn_cursor_line, anchor_saved

            bg = self.colors.BG_DARK_GRAY
            fg = self.colors.WHITE
            prompt_symbol = self.colors.PROMPT
            reset = self.colors.RESET

            terminal_width = shutil.get_terminal_size().columns
            body_width = max(terminal_width - prompt_display_width, 0)

            padding_line = f"{bg}{' ' * max(terminal_width, 1)}{reset}"
            separator = self.get_separator()

            lines = [separator]
            if padding_above > 0:
                lines.extend(padding_line for _ in range(padding_above))

            for line in buffer:
                content = line if line else ""
                content_width = get_display_width(content)
                padding_width = max(body_width - content_width, 0)
                padding = " " * padding_width
                lines.append(f"{bg}{fg}{prompt_symbol} {content}{padding}{reset}")

            if padding_below > 0:
                lines.extend(padding_line for _ in range(padding_below))
            lines.append(separator)

            total_lines = len(lines)
            clear_lines = max(rendered_lines, total_lines)

            if not anchor_saved:
                # 与上一条输出保持一个空行间距，并记录锚点
                sys.stdout.write("\n")
                sys.stdout.write("\033[s")
                anchor_saved = True
            else:
                sys.stdout.write("\033[u")

            if total_lines > rendered_lines:
                additional = total_lines - rendered_lines
                for _ in range(additional):
                    sys.stdout.write("\033[2K\r")
                    sys.stdout.write("\n")
                sys.stdout.write("\033[u")

            if clear_lines:
                for idx in range(clear_lines):
                    sys.stdout.write("\033[2K\r")
                    if idx < clear_lines - 1:
                        sys.stdout.write("\033[B")
                sys.stdout.write(f"\033[{clear_lines - 1 if clear_lines > 0 else 0}A")
                sys.stdout.write("\r")

            for index, line in enumerate(lines):
                sys.stdout.write("\033[2K\r")
                sys.stdout.write(line)
                if index < len(lines) - 1:
                    sys.stdout.write("\n")

            rendered_lines = total_lines

            # 将光标移动到当前输入位置
            sys.stdout.write("\033[u")
            sys.stdout.write(f"\033[{lines_before_content}E")
            if cursor_line:
                sys.stdout.write(f"\033[{cursor_line}E")

            current_line_before_cursor = buffer[cursor_line][:cursor_col]
            display_col = get_display_width(current_line_before_cursor)
            sys.stdout.write(f"\033[{prompt_display_width + display_col}C")
            sys.stdout.flush()
            last_drawn_cursor_line = cursor_line

        try:
            tty.setraw(fd)
            render()

            while True:
                char = sys.stdin.read(1)

                if char == "\r":  # Enter - 提交输入
                    break
                if char == "\x03":  # Ctrl+C
                    raise KeyboardInterrupt
                if char == "\x04":  # Ctrl+D
                    raise EOFError
                if char in ("\x7f", "\b"):  # Backspace/Delete
                    if cursor_col > 0:
                        line = buffer[cursor_line]
                        buffer[cursor_line] = line[:cursor_col - 1] + line[cursor_col:]
                        cursor_col -= 1
                    elif cursor_line > 0:
                        prev_line = buffer[cursor_line - 1]
                        current = buffer.pop(cursor_line)
                        cursor_line -= 1
                        cursor_col = len(prev_line)
                        buffer[cursor_line] = prev_line + current
                    render()
                    continue
                if char == "\n":  # Ctrl+J - 插入换行
                    current_line = buffer[cursor_line]
                    buffer[cursor_line] = current_line[:cursor_col]
                    remainder = current_line[cursor_col:]
                    buffer.insert(cursor_line + 1, remainder)
                    cursor_line += 1
                    cursor_col = 0
                    render()
                    continue
                if char == "\x1b":  # Escape 序列（方向键等）
                    seq_first = sys.stdin.read(1)
                    if not seq_first:
                        continue

                    final_char = ""
                    if seq_first == "[":
                        params = ""
                        while True:
                            seq_char = sys.stdin.read(1)
                            if not seq_char:
                                break
                            if seq_char.isalpha():
                                final_char = seq_char
                                break
                            params += seq_char
                    else:
                        continue

                    if final_char == "D":  # 左箭头
                        if cursor_col > 0:
                            cursor_col -= 1
                        elif cursor_line > 0:
                            cursor_line -= 1
                            cursor_col = len(buffer[cursor_line])
                        render()
                        continue
                    if final_char == "C":  # 右箭头
                        line = buffer[cursor_line]
                        if cursor_col < len(line):
                            cursor_col += 1
                        elif cursor_line < len(buffer) - 1:
                            cursor_line += 1
                            cursor_col = 0
                        render()
                        continue
                    if final_char == "A":  # 上箭头
                        if cursor_line > 0:
                            cursor_line -= 1
                            cursor_col = min(cursor_col, len(buffer[cursor_line]))
                            render()
                        continue
                    if final_char == "B":  # 下箭头
                        if cursor_line < len(buffer) - 1:
                            cursor_line += 1
                            cursor_col = min(cursor_col, len(buffer[cursor_line]))
                            render()
                        continue
                    # 其他 ESC 序列直接忽略
                    continue

                # 可打印字符
                if char.isprintable():
                    line = buffer[cursor_line]
                    buffer[cursor_line] = line[:cursor_col] + char + line[cursor_col:]
                    cursor_col += 1
                    render()
                    continue

        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

        # 最终将光标移动到输入框下方
        if rendered_lines:
            sys.stdout.write("\r")
            current_index = lines_before_content + cursor_line
            lines_down = rendered_lines - (current_index + 1)
            if lines_down > 0:
                sys.stdout.write(f"\033[{lines_down}B")
            sys.stdout.write("\r")
            sys.stdout.flush()

        return "\n".join(buffer), rendered_lines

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
