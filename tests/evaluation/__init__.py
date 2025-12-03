"""GeoWorld V2 评估系统

包含推荐系统的评估指标、测试数据和评估运行器。
"""

from .metrics import (
    RecommendationMetrics,
    EvaluationResult,
    evaluate_single_query,
    precision_at_1,
    recall_at_3,
    recall_at_5,
)

from .eval_runner import EvaluationRunner

__all__ = [
    "RecommendationMetrics",
    "EvaluationResult",
    "evaluate_single_query",
    "precision_at_1",
    "recall_at_3",
    "recall_at_5",
    "EvaluationRunner",
]
