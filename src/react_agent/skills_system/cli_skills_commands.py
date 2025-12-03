"""CLI 技能命令系统

为 GeoWorld CLI 提供技能管理命令，包括：
- /skills list - 列出所有技能
- /skills search <query> - 搜索技能
- /skills info <skill_id> - 查看技能详情
- /skills check <skill_id> - 检查技能依赖
- /skills recommend <query> - 推荐技能
- /skills categories - 列出所有类别
"""

from typing import Any, Dict, List, Optional

from .agent_integration import DependencyChecker
from .llm_tool_selector import LLMToolSelector
from .integration import get_all_skills, get_skill_info, list_all_skills
from .metadata import SkillCategory


# ============================================================================
# 颜色和样式（简化版，适配CLI）
# ============================================================================


class SimpleStyles:
    """简化的样式类，用于CLI输出"""

    @staticmethod
    def header(text: str) -> str:
        """标题样式"""
        return f"\n{'=' * 70}\n{text}\n{'=' * 70}"

    @staticmethod
    def section(text: str) -> str:
        """章节样式"""
        return f"\n{text}\n{'-' * 50}"

    @staticmethod
    def bullet() -> str:
        """项目符号"""
        return "•"

    @staticmethod
    def accent(text: str) -> str:
        """强调文本（加粗/颜色）"""
        return f"**{text}**"

    @staticmethod
    def success(text: str) -> str:
        """成功消息"""
        return f"✅ {text}"

    @staticmethod
    def warning(text: str) -> str:
        """警告消息"""
        return f"⚠️  {text}"

    @staticmethod
    def error(text: str) -> str:
        """错误消息"""
        return f"❌ {text}"

    @staticmethod
    def info(text: str) -> str:
        """信息消息"""
        return f"ℹ️  {text}"


styles = SimpleStyles()


# ============================================================================
# 技能列表命令
# ============================================================================


def cmd_skills_list(verbose: bool = False) -> str:
    """列出所有技能

    Args:
        verbose: 是否显示详细信息

    Returns:
        格式化的技能列表
    """
    skills = list_all_skills()

    if not skills:
        return styles.warning("没有已注册的技能")

    lines = [styles.header(f"已注册技能 ({len(skills)} 个)")]

    # 按类别分组
    from collections import defaultdict

    by_category: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for skill in skills:
        by_category[skill["category"]].append(skill)

    # 输出每个类别
    for category, category_skills in sorted(by_category.items()):
        lines.append(styles.section(f"{category} ({len(category_skills)} 个)"))

        for i, skill in enumerate(category_skills, 1):
            if verbose:
                # 详细模式
                skill_detail = get_skill_info(skill["id"])
                lines.append(
                    f"\n{i}. {skill['name']} ({skill['id']})"
                )
                lines.append(f"   类别: {skill['category']}")
                lines.append(f"   难度: {skill_detail.get('difficulty', 'N/A')}")
                lines.append(f"   描述: {skill['description']}")
            else:
                # 简洁模式
                lines.append(
                    f"  {styles.bullet()} {skill['name']} - {skill['description'][:80]}..."
                )

    lines.append("\n" + styles.info("使用 '/skills info <skill_id>' 查看详细信息"))

    return "\n".join(lines)


# ============================================================================
# 技能搜索命令
# ============================================================================


def cmd_skills_search(query: str) -> str:
    """搜索技能

    Args:
        query: 搜索关键词

    Returns:
        搜索结果
    """
    if not query or not query.strip():
        return styles.error("请提供搜索关键词: /skills search <query>")

    all_skills = get_all_skills()

    # 简单搜索：匹配名称或描述
    query_lower = query.lower()
    results = []

    for skill in all_skills:
        if (
            query_lower in skill.name.lower()
            or query_lower in skill.name_en.lower()
            or query_lower in skill.description.lower()
        ):
            results.append(skill)

    if not results:
        return styles.warning(f"没有找到匹配 '{query}' 的技能")

    lines = [styles.header(f"搜索结果: '{query}' ({len(results)} 个)")]

    for i, skill in enumerate(results, 1):
        lines.append(
            f"\n{i}. {skill.name} ({skill.id})"
        )
        lines.append(f"   类别: {skill.category}")
        lines.append(f"   描述: {skill.description}")

    lines.append("\n" + styles.info("使用 '/skills info <skill_id>' 查看详细信息"))

    return "\n".join(lines)


# ============================================================================
# 技能详情命令
# ============================================================================


def cmd_skills_info(skill_id: str) -> str:
    """查看技能详细信息

    Args:
        skill_id: 技能ID

    Returns:
        技能详情
    """
    if not skill_id or not skill_id.strip():
        return styles.error("请提供技能ID: /skills info <skill_id>")

    info = get_skill_info(skill_id)

    if "error" in info:
        return styles.error(info["error"])

    lines = [styles.header(f"技能详情: {info['name']}")]

    # 基本信息
    lines.append(styles.section("基本信息"))
    lines.append(f"  {styles.bullet()} ID: {info['id']}")
    lines.append(f"  {styles.bullet()} 名称: {info['name']} ({info['name_en']})")
    lines.append(f"  {styles.bullet()} 类别: {info['category']}")
    lines.append(f"  {styles.bullet()} 难度: {info['difficulty']}")
    lines.append(f"  {styles.bullet()} 计算成本: {info['cost']}")

    # 描述
    lines.append(styles.section("描述"))
    lines.append(f"  {info['description']}")

    # 依赖
    if info.get("dependencies"):
        lines.append(styles.section("依赖"))
        for dep in info["dependencies"]:
            lines.append(f"  {styles.bullet()} {dep}")
    else:
        lines.append(styles.section("依赖"))
        lines.append(f"  {styles.info('无依赖')}")

    # 应用场景
    if info.get("use_cases"):
        lines.append(styles.section("应用场景"))
        for use_case in info["use_cases"]:
            lines.append(f"  {styles.bullet()} {use_case}")

    lines.append("\n" + styles.info("使用 '/skills check <skill_id>' 检查依赖状态"))

    return "\n".join(lines)


# ============================================================================
# 依赖检查命令
# ============================================================================


def cmd_skills_check(skill_id: str) -> str:
    """检查技能依赖

    Args:
        skill_id: 技能ID

    Returns:
        依赖检查结果
    """
    if not skill_id or not skill_id.strip():
        return styles.error("请提供技能ID: /skills check <skill_id>")

    # 获取技能
    skills = [s for s in get_all_skills() if s.id == skill_id]
    if not skills:
        return styles.error(f"技能 '{skill_id}' 不存在")

    skill = skills[0]

    # 检查依赖
    result = DependencyChecker.check_skill_dependencies(skill)

    lines = [styles.header(f"依赖检查: {skill.name}")]

    # 状态
    if result["satisfied"]:
        lines.append(styles.success("所有必需依赖已满足"))
    else:
        lines.append(styles.error("依赖不满足"))

    # 必需依赖
    if skill.metadata.dependencies:
        lines.append(styles.section("必需依赖"))
        for dep in skill.metadata.dependencies:
            installed = dep not in result["missing"]
            status = "✅" if installed else "❌"
            lines.append(f"  {status} {dep}")
    else:
        lines.append(styles.section("必需依赖"))
        lines.append("  无")

    # 可选依赖
    if skill.metadata.optional_dependencies:
        lines.append(styles.section("可选依赖"))
        for dep in skill.metadata.optional_dependencies:
            installed = dep not in result["optional_missing"]
            status = "✅" if installed else "⚠️ "
            lines.append(f"  {status} {dep}")

    # 安装建议
    if result["missing"]:
        lines.append(styles.section("安装建议"))
        lines.append(f"  pip install {' '.join(result['missing'])}")

    return "\n".join(lines)


# ============================================================================
# 技能推荐命令
# ============================================================================


def cmd_skills_recommend(query: str, max_recommendations: int = 5) -> str:
    """推荐技能

    Args:
        query: 任务描述
        max_recommendations: 最大推荐数量

    Returns:
        推荐结果
    """
    if not query or not query.strip():
        return styles.error("请提供任务描述: /skills recommend <query>")

    # Phase 8: 使用 LLM 工具选择器
    try:
        selector = LLMToolSelector(model="gpt-4o-mini")
        result = selector.select_tools(
            query=query,
            available_skills=get_all_skills(),
            conversation_history=None,
            max_recommendations=max_recommendations,
        )

        recommendations = result["recommended_tools"]
        query_intent = result["query_intent"]

        if not recommendations:
            return styles.warning(f"未找到与 '{query}' 相关的技能推荐")

        # 构建skill_map用于查找
        skill_map = {skill.tool.name: skill for skill in get_all_skills()}

        lines = [styles.header(f"技能推荐: '{query}'")]
        lines.append(f"意图识别: {query_intent}")

        for i, rec in enumerate(recommendations, 1):
            tool_id = rec["tool_id"]
            relevance = rec["relevance"]
            reason = rec["reason"]

            # 查找对应的skill
            skill = skill_map.get(tool_id)
            if not skill:
                continue

            lines.append(
                f"\n{i}. {skill.name} ({skill.id})"
            )
            lines.append(f"   相关度: {'⭐' * int(relevance * 5)} ({relevance:.2f})")
            lines.append(f"   类别: {skill.category}")
            lines.append(f"   原因: {reason}")
            lines.append(f"   描述: {skill.description}")

    except Exception as e:
        return styles.error(f"LLM 工具推荐失败: {str(e)}")

    lines.append("\n" + styles.info("使用 '/skills info <skill_id>' 查看详细信息"))

    return "\n".join(lines)


# ============================================================================
# 类别列表命令
# ============================================================================


def cmd_skills_categories() -> str:
    """列出所有技能类别

    Returns:
        类别列表及说明
    """
    lines = [styles.header("技能类别")]

    # 获取所有类别及其技能数量
    from collections import Counter

    all_skills = get_all_skills()
    category_counts = Counter(skill.category for skill in all_skills)

    # 类别说明
    category_descriptions = {
        SkillCategory.SEISMIC: "地震勘探相关技能",
        SkillCategory.GRAVITY: "重力勘探相关技能",
        SkillCategory.MAGNETIC: "磁法勘探相关技能",
        SkillCategory.ELECTROMAGNETIC: "电磁法相关技能",
        SkillCategory.DATA_PROCESSING: "数据处理相关技能",
        SkillCategory.VISUALIZATION: "数据可视化相关技能",
        SkillCategory.KNOWLEDGE: "知识查询相关技能",
        SkillCategory.GENERAL: "通用工具",
    }

    for category in SkillCategory:
        count = category_counts.get(category, 0)
        desc = category_descriptions.get(category, "")
        if count > 0:
            lines.append(
                f"\n{styles.bullet()} {category} ({count} 个)"
            )
            lines.append(f"   {desc}")

    lines.append("\n" + styles.info("使用 '/skills list' 查看所有技能"))

    return "\n".join(lines)


# ============================================================================
# 帮助命令
# ============================================================================


def cmd_skills_help() -> str:
    """显示技能命令帮助

    Returns:
        帮助信息
    """
    lines = [styles.header("技能系统命令")]

    commands = [
        ("/skills list", "列出所有已注册的技能"),
        ("/skills list --verbose", "列出技能（详细模式）"),
        ("/skills search <query>", "搜索技能"),
        ("/skills info <skill_id>", "查看技能详细信息"),
        ("/skills check <skill_id>", "检查技能依赖状态"),
        ("/skills recommend <query>", "根据任务推荐技能"),
        ("/skills categories", "列出所有技能类别"),
        ("/skills help", "显示此帮助信息"),
    ]

    lines.append(styles.section("可用命令"))
    for cmd, desc in commands:
        lines.append(f"  {styles.bullet()} {styles.accent(cmd)}")
        lines.append(f"     {desc}")

    lines.append(styles.section("示例"))
    examples = [
        "/skills list",
        "/skills search 地震",
        "/skills info seismic_forward_modeling",
        "/skills recommend 计算重力异常",
    ]
    for ex in examples:
        lines.append(f"  {styles.bullet()} {ex}")

    return "\n".join(lines)


# ============================================================================
# 命令路由器
# ============================================================================


def handle_skills_command(command_parts: List[str]) -> str:
    """处理 /skills 命令

    Args:
        command_parts: 命令部分列表，例如 ['skills', 'list']

    Returns:
        命令执行结果
    """
    if len(command_parts) < 2:
        return cmd_skills_help()

    subcommand = command_parts[1].lower()

    if subcommand == "list":
        verbose = "--verbose" in command_parts or "-v" in command_parts
        return cmd_skills_list(verbose=verbose)

    elif subcommand == "search":
        if len(command_parts) < 3:
            return styles.error("请提供搜索关键词: /skills search <query>")
        query = " ".join(command_parts[2:])
        return cmd_skills_search(query)

    elif subcommand == "info":
        if len(command_parts) < 3:
            return styles.error("请提供技能ID: /skills info <skill_id>")
        skill_id = command_parts[2]
        return cmd_skills_info(skill_id)

    elif subcommand == "check":
        if len(command_parts) < 3:
            return styles.error("请提供技能ID: /skills check <skill_id>")
        skill_id = command_parts[2]
        return cmd_skills_check(skill_id)

    elif subcommand == "recommend":
        if len(command_parts) < 3:
            return styles.error("请提供任务描述: /skills recommend <query>")
        query = " ".join(command_parts[2:])
        return cmd_skills_recommend(query)

    elif subcommand == "categories":
        return cmd_skills_categories()

    elif subcommand == "help":
        return cmd_skills_help()

    else:
        return styles.error(
            f"未知子命令: {subcommand}\n使用 '/skills help' 查看可用命令"
        )


__all__ = [
    "cmd_skills_list",
    "cmd_skills_search",
    "cmd_skills_info",
    "cmd_skills_check",
    "cmd_skills_recommend",
    "cmd_skills_categories",
    "cmd_skills_help",
    "handle_skills_command",
]
