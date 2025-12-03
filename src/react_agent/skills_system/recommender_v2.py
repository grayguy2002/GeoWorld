"""Phase 6.2 改进版推荐系统 - 修复关键词提取和评分问题"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Set

from .metadata import SkillCategory
from .integration import get_all_skills


class ImprovedRecommender:
    """改进版推荐器 - 修复关键词提取和评分缺陷"""

    # 关键词到类别的映射（优化版）
    KEYWORD_TO_CATEGORY = {
        # 重力相关 - 高权重
        "重力": (SkillCategory.GRAVITY, 10),
        "gravity": (SkillCategory.GRAVITY, 10),
        "布格": (SkillCategory.GRAVITY, 8),
        "bouguer": (SkillCategory.GRAVITY, 8),
        "球体": (SkillCategory.GRAVITY, 5),
        "sphere": (SkillCategory.GRAVITY, 5),
        "棱柱": (SkillCategory.GRAVITY, 5),
        "prism": (SkillCategory.GRAVITY, 5),
        "异常": (SkillCategory.GRAVITY, 3),  # 降低权重，因为可能有其他类型异常
        "anomaly": (SkillCategory.GRAVITY, 3),

        # 地震相关 - 高权重
        "地震": (SkillCategory.SEISMIC, 10),
        "seismic": (SkillCategory.SEISMIC, 10),
        "cmp": (SkillCategory.SEISMIC, 10),
        "nmo": (SkillCategory.SEISMIC, 10),
        "道集": (SkillCategory.SEISMIC, 8),
        "gather": (SkillCategory.SEISMIC, 8),
        "校正": (SkillCategory.SEISMIC, 6),
        "correction": (SkillCategory.SEISMIC, 6),
        "波": (SkillCategory.SEISMIC, 4),  # 降低权重，太通用
        "wave": (SkillCategory.SEISMIC, 4),
        "正演": (SkillCategory.SEISMIC, 5),
        "modeling": (SkillCategory.SEISMIC, 5),
        "层状": (SkillCategory.SEISMIC, 6),
        "layered": (SkillCategory.SEISMIC, 6),

        # 数据处理 - 中权重
        "滤波": (SkillCategory.DATA_PROCESSING, 8),
        "filter": (SkillCategory.DATA_PROCESSING, 8),
        "处理": (SkillCategory.DATA_PROCESSING, 5),
        "processing": (SkillCategory.DATA_PROCESSING, 5),
        "归一化": (SkillCategory.DATA_PROCESSING, 7),
        "normalize": (SkillCategory.DATA_PROCESSING, 7),
        "去趋势": (SkillCategory.DATA_PROCESSING, 7),
        "detrend": (SkillCategory.DATA_PROCESSING, 7),

        # 可视化 - 中权重
        "可视化": (SkillCategory.VISUALIZATION, 8),
        "visualization": (SkillCategory.VISUALIZATION, 8),
        "绘图": (SkillCategory.VISUALIZATION, 7),
        "plot": (SkillCategory.VISUALIZATION, 7),
        "显示": (SkillCategory.VISUALIZATION, 5),
        "display": (SkillCategory.VISUALIZATION, 5),

        # 知识查询 - 高权重
        "什么是": (SkillCategory.KNOWLEDGE, 10),
        "what": (SkillCategory.KNOWLEDGE, 8),
        "解释": (SkillCategory.KNOWLEDGE, 9),
        "explain": (SkillCategory.KNOWLEDGE, 9),
        "原理": (SkillCategory.KNOWLEDGE, 9),
        "principle": (SkillCategory.KNOWLEDGE, 9),
        "理论": (SkillCategory.KNOWLEDGE, 8),
        "theory": (SkillCategory.KNOWLEDGE, 8),
        "为什么": (SkillCategory.KNOWLEDGE, 9),
        "why": (SkillCategory.KNOWLEDGE, 9),
    }

    @staticmethod
    def extract_keywords_from_text(text: str, min_length: int = 2) -> Set[str]:
        """改进的关键词提取 - 使用简单的中文分词

        Args:
            text: 输入文本
            min_length: 最小关键词长度（避免单字符）

        Returns:
            关键词集合
        """
        text_lower = text.lower()
        keywords = set()

        # 提取英文词（保持原有逻辑）
        english_words = re.findall(r"[a-z]+", text_lower)
        keywords.update(w for w in english_words if len(w) >= min_length)

        # 改进的中文分词：使用滑动窗口提取2-4字词组
        chinese_text = ''.join(re.findall(r"[\u4e00-\u9fa5]+", text))

        if chinese_text:
            # 提取2字词
            for i in range(len(chinese_text) - 1):
                keywords.add(chinese_text[i:i+2])

            # 提取3字词
            for i in range(len(chinese_text) - 2):
                keywords.add(chinese_text[i:i+3])

            # 提取4字词
            for i in range(len(chinese_text) - 3):
                keywords.add(chinese_text[i:i+4])

        return keywords

    @staticmethod
    def infer_categories_from_text(text: str) -> List[tuple[SkillCategory, float]]:
        """从文本推断技能类别（带权重评分）

        Args:
            text: 输入文本

        Returns:
            (类别, 分数) 列表，按分数降序排序
        """
        keywords = ImprovedRecommender.extract_keywords_from_text(text)

        # 统计每个类别的加权分数
        category_scores: Dict[SkillCategory, float] = {}

        for keyword in keywords:
            # 完全匹配（使用权重）
            if keyword in ImprovedRecommender.KEYWORD_TO_CATEGORY:
                category, weight = ImprovedRecommender.KEYWORD_TO_CATEGORY[keyword]
                category_scores[category] = category_scores.get(category, 0) + weight

        # 按分数排序
        sorted_categories = sorted(
            category_scores.items(), key=lambda x: x[1], reverse=True
        )

        return sorted_categories

    @staticmethod
    def recommend_skills_for_query(
        query: str, max_recommendations: int = 5, min_score: float = 0.1
    ) -> List[Dict[str, Any]]:
        """为用户查询推荐技能（改进版）

        Args:
            query: 用户查询
            max_recommendations: 最大推荐数量
            min_score: 最小相关度分数

        Returns:
            推荐技能列表
        """
        # 推断类别（带权重分数）
        inferred_categories = ImprovedRecommender.infer_categories_from_text(query)

        if not inferred_categories:
            # 没有匹配的类别，返回知识查询工具
            all_skills = get_all_skills()
            knowledge_skills = [
                s for s in all_skills if s.category == SkillCategory.KNOWLEDGE
            ]
            if knowledge_skills:
                return [
                    {
                        "skill": knowledge_skills[0],
                        "score": 0.5,
                        "reason": "通用知识查询",
                    }
                ]
            return []

        recommendations = []
        query_keywords = ImprovedRecommender.extract_keywords_from_text(query)

        # 为每个类别推荐技能
        for i, (category, category_score) in enumerate(inferred_categories[:3]):
            # 获取该类别的技能
            skills = [s for s in get_all_skills() if s.category == category]

            # 计算基础分数（归一化到0-1）
            # 最高分类别 = 1.0, 第二 = 0.7, 第三 = 0.4
            base_score = max(1.0 - (i * 0.3), 0.4)

            for skill in skills:
                # 额外匹配：技能名称和描述
                name_keywords = ImprovedRecommender.extract_keywords_from_text(
                    skill.name + " " + skill.name_en
                )
                desc_keywords = ImprovedRecommender.extract_keywords_from_text(
                    skill.description
                )

                # 计算关键词重叠度
                name_overlap = len(query_keywords & name_keywords)
                desc_overlap = len(query_keywords & desc_keywords)

                # 调整分数
                score = base_score
                if name_overlap > 0:
                    score = min(score + 0.2 * name_overlap, 1.0)
                if desc_overlap > 0:
                    score = min(score + 0.1 * desc_overlap, 1.0)

                if score >= min_score:
                    reason = f"匹配类别: {category} (权重: {category_score:.0f})"
                    if name_overlap > 0:
                        reason += f" (名称匹配: {name_overlap})"
                    if desc_overlap > 0:
                        reason += f" (描述匹配: {desc_overlap})"

                    recommendations.append(
                        {"skill": skill, "score": score, "reason": reason}
                    )

        # 按分数排序并去重
        seen_ids = set()
        unique_recommendations = []
        for rec in sorted(recommendations, key=lambda x: x["score"], reverse=True):
            if rec["skill"].id not in seen_ids:
                seen_ids.add(rec["skill"].id)
                unique_recommendations.append(rec)

        return unique_recommendations[:max_recommendations]
