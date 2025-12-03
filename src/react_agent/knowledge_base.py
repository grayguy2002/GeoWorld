"""GeoWorld V2 专业知识库系统

这个模块实现了面向勘查地球物理学的智能知识库，
包括理论知识、方法论、计算案例和代码模板的存储、检索和推理。
"""

from __future__ import annotations

import json
import sqlite3
import numpy as np
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
import hashlib
from datetime import datetime
import pickle
import tempfile

from pydantic import BaseModel, Field

# ============================================================================
# 知识条目模型定义
# ============================================================================

class KnowledgeType(Enum):
    """知识类型枚举"""
    THEORY = "theory"              # 理论原理
    METHOD = "method"              # 方法论
    ALGORITHM = "algorithm"        # 算法实现
    CASE_STUDY = "case_study"     # 案例研究
    CODE_TEMPLATE = "code_template" # 代码模板
    BEST_PRACTICE = "best_practice" # 最佳实践

class GeophysicalDomain(Enum):
    """地球物理领域枚举"""
    SEISMIC = "seismic"           # 地震勘探
    GRAVITY = "gravity"           # 重力勘探
    MAGNETIC = "magnetic"         # 磁法勘探
    ELECTROMAGNETIC = "electromagnetic" # 电磁法
    GENERAL = "general"           # 通用知识

@dataclass
class KnowledgeEntry:
    """知识条目基础模型"""
    id: str
    title: str
    type: KnowledgeType
    domain: GeophysicalDomain
    tags: List[str]
    summary: str
    content: str
    references: List[str] = field(default_factory=list)
    related_tools: List[str] = field(default_factory=list)
    difficulty_level: int = 1  # 1-5级别
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

@dataclass
class TheoryKnowledge(KnowledgeEntry):
    """理论知识扩展"""
    physics_principles: List[str] = field(default_factory=list)
    mathematical_formulation: str = ""
    assumptions: List[str] = field(default_factory=list)
    limitations: List[str] = field(default_factory=list)

@dataclass
class AlgorithmKnowledge(KnowledgeEntry):
    """算法知识扩展"""
    computational_complexity: str = ""
    input_requirements: Dict[str, Any] = field(default_factory=dict)
    output_format: Dict[str, Any] = field(default_factory=dict)
    implementation_notes: str = ""
    common_pitfalls: List[str] = field(default_factory=list)
    performance_considerations: List[str] = field(default_factory=list)

@dataclass
class CaseStudyKnowledge(KnowledgeEntry):
    """案例研究扩展"""
    geological_setting: str = ""
    data_characteristics: Dict[str, Any] = field(default_factory=dict)
    methodology_used: List[str] = field(default_factory=list)
    results_achieved: str = ""
    lessons_learned: List[str] = field(default_factory=list)
    applicability: str = ""

@dataclass
class CodeTemplateKnowledge(KnowledgeEntry):
    """代码模板扩展"""
    language: str = "python"
    dependencies: List[str] = field(default_factory=list)
    template_code: str = ""
    usage_example: str = ""
    customization_points: List[str] = field(default_factory=list)

# ============================================================================
# 知识库存储引擎
# ============================================================================

class KnowledgeDatabase:
    """知识库数据库引擎"""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or str(Path(tempfile.gettempdir()) / "geoworld_kb.db")
        self._init_database()

    def _init_database(self):
        """初始化数据库结构"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_entries (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    type TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    tags TEXT,  -- JSON array
                    summary TEXT,
                    content TEXT,
                    ref_list TEXT,  -- JSON array (renamed from references to avoid SQL keyword)
                    related_tools TEXT,  -- JSON array
                    difficulty_level INTEGER,
                    created_at TEXT,
                    updated_at TEXT,
                    extended_data TEXT  -- JSON for type-specific data
                )
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_type_domain ON knowledge_entries(type, domain)
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_tags ON knowledge_entries(tags)
            """)

    def store_knowledge(self, entry: KnowledgeEntry) -> bool:
        """存储知识条目"""
        try:
            # 序列化扩展数据
            extended_data = {}
            if isinstance(entry, (TheoryKnowledge, AlgorithmKnowledge,
                                CaseStudyKnowledge, CodeTemplateKnowledge)):
                extended_data = {k: v for k, v in entry.__dict__.items()
                               if k not in KnowledgeEntry.__annotations__}

            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO knowledge_entries
                    (id, title, type, domain, tags, summary, content, ref_list,
                     related_tools, difficulty_level, created_at, updated_at, extended_data)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    entry.id,
                    entry.title,
                    entry.type.value,
                    entry.domain.value,
                    json.dumps(entry.tags),
                    entry.summary,
                    entry.content,
                    json.dumps(entry.references),
                    json.dumps(entry.related_tools),
                    entry.difficulty_level,
                    entry.created_at,
                    entry.updated_at,
                    json.dumps(extended_data)
                ))
            return True
        except Exception as e:
            print(f"存储知识条目失败: {e}")
            return False

    def retrieve_knowledge(self, entry_id: str) -> Optional[KnowledgeEntry]:
        """检索单个知识条目"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT * FROM knowledge_entries WHERE id = ?
            """, (entry_id,))

            row = cursor.fetchone()
            if not row:
                return None

            return self._row_to_knowledge_entry(row)

    def search_knowledge(self,
                        query: str = "",
                        knowledge_type: Optional[KnowledgeType] = None,
                        domain: Optional[GeophysicalDomain] = None,
                        tags: Optional[List[str]] = None,
                        difficulty_level: Optional[int] = None,
                        limit: int = 10) -> List[KnowledgeEntry]:
        """搜索知识条目"""
        conditions = []
        params = []

        if query:
            conditions.append("(title LIKE ? OR summary LIKE ? OR content LIKE ?)")
            params.extend([f"%{query}%", f"%{query}%", f"%{query}%"])

        if knowledge_type:
            conditions.append("type = ?")
            params.append(knowledge_type.value)

        if domain:
            conditions.append("domain = ?")
            params.append(domain.value)

        if difficulty_level:
            conditions.append("difficulty_level <= ?")
            params.append(difficulty_level)

        if tags:
            for tag in tags:
                conditions.append("tags LIKE ?")
                params.append(f"%{tag}%")

        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(f"""
                SELECT * FROM knowledge_entries
                {where_clause}
                ORDER BY difficulty_level, updated_at DESC
                LIMIT ?
            """, params + [limit])

            return [self._row_to_knowledge_entry(row) for row in cursor.fetchall()]

    def _row_to_knowledge_entry(self, row) -> KnowledgeEntry:
        """将数据库行转换为知识条目对象"""
        (id_, title, type_, domain, tags, summary, content, ref_list,
         related_tools, difficulty_level, created_at, updated_at, extended_data) = row

        base_data = {
            'id': id_,
            'title': title,
            'type': KnowledgeType(type_),
            'domain': GeophysicalDomain(domain),
            'tags': json.loads(tags or '[]'),
            'summary': summary,
            'content': content,
            'references': json.loads(ref_list or '[]'),
            'related_tools': json.loads(related_tools or '[]'),
            'difficulty_level': difficulty_level,
            'created_at': created_at,
            'updated_at': updated_at
        }

        # 根据类型创建相应的扩展对象
        extended = json.loads(extended_data or '{}')
        base_data.update(extended)

        if type_ == KnowledgeType.THEORY.value:
            return TheoryKnowledge(**base_data)
        elif type_ == KnowledgeType.ALGORITHM.value:
            return AlgorithmKnowledge(**base_data)
        elif type_ == KnowledgeType.CASE_STUDY.value:
            return CaseStudyKnowledge(**base_data)
        elif type_ == KnowledgeType.CODE_TEMPLATE.value:
            return CodeTemplateKnowledge(**base_data)
        else:
            return KnowledgeEntry(**base_data)

# ============================================================================
# 智能知识检索引擎
# ============================================================================

class IntelligentKnowledgeRetriever:
    """智能知识检索引擎"""

    def __init__(self, knowledge_db: KnowledgeDatabase):
        self.db = knowledge_db
        self._semantic_cache = {}

    async def retrieve_for_computation_task(self,
                                          task_description: str,
                                          method_type: str,
                                          user_experience_level: int = 3) -> Dict[str, Any]:
        """为计算任务检索相关知识"""

        # 确定地球物理领域
        domain = self._infer_domain(method_type)

        # 搜索相关理论知识
        theory_knowledge = self.db.search_knowledge(
            query=task_description,
            knowledge_type=KnowledgeType.THEORY,
            domain=domain,
            difficulty_level=user_experience_level + 1,
            limit=3
        )

        # 搜索相关算法
        algorithm_knowledge = self.db.search_knowledge(
            query=task_description,
            knowledge_type=KnowledgeType.ALGORITHM,
            domain=domain,
            difficulty_level=user_experience_level + 1,
            limit=5
        )

        # 搜索案例研究
        case_studies = self.db.search_knowledge(
            query=task_description,
            knowledge_type=KnowledgeType.CASE_STUDY,
            domain=domain,
            limit=3
        )

        # 搜索代码模板
        code_templates = self.db.search_knowledge(
            query=task_description,
            knowledge_type=KnowledgeType.CODE_TEMPLATE,
            domain=domain,
            limit=3
        )

        return {
            "task_context": {
                "description": task_description,
                "domain": domain.value,
                "user_level": user_experience_level
            },
            "theoretical_background": [self._format_knowledge_summary(k) for k in theory_knowledge],
            "recommended_algorithms": [self._format_algorithm_summary(k) for k in algorithm_knowledge],
            "relevant_cases": [self._format_case_summary(k) for k in case_studies],
            "code_templates": [self._format_template_summary(k) for k in code_templates],
            "computation_guidance": self._generate_computation_guidance(
                task_description, theory_knowledge, algorithm_knowledge
            )
        }

    def _infer_domain(self, method_type: str) -> GeophysicalDomain:
        """从方法类型推断地球物理领域"""
        method_lower = method_type.lower()
        if "seismic" in method_lower or "earthquake" in method_lower:
            return GeophysicalDomain.SEISMIC
        elif "gravity" in method_lower or "gravimetric" in method_lower:
            return GeophysicalDomain.GRAVITY
        elif "magnetic" in method_lower or "magnet" in method_lower:
            return GeophysicalDomain.MAGNETIC
        elif "electromagnetic" in method_lower or "em" in method_lower:
            return GeophysicalDomain.ELECTROMAGNETIC
        else:
            return GeophysicalDomain.GENERAL

    def _format_knowledge_summary(self, entry: KnowledgeEntry) -> Dict[str, Any]:
        """格式化知识条目摘要"""
        return {
            "id": entry.id,
            "title": entry.title,
            "summary": entry.summary,
            "relevance_tags": entry.tags,
            "difficulty": entry.difficulty_level,
            "references": entry.references[:3]  # 限制引用数量
        }

    def _format_algorithm_summary(self, entry: AlgorithmKnowledge) -> Dict[str, Any]:
        """格式化算法知识摘要"""
        base = self._format_knowledge_summary(entry)
        if hasattr(entry, 'computational_complexity'):
            base.update({
                "complexity": entry.computational_complexity,
                "implementation_notes": entry.implementation_notes[:200] + "..." if len(entry.implementation_notes) > 200 else entry.implementation_notes
            })
        return base

    def _format_case_summary(self, entry: CaseStudyKnowledge) -> Dict[str, Any]:
        """格式化案例研究摘要"""
        base = self._format_knowledge_summary(entry)
        if hasattr(entry, 'geological_setting'):
            base.update({
                "geological_context": entry.geological_setting,
                "methodology": entry.methodology_used,
                "key_lessons": entry.lessons_learned[:2]  # 主要教训
            })
        return base

    def _format_template_summary(self, entry: CodeTemplateKnowledge) -> Dict[str, Any]:
        """格式化代码模板摘要"""
        base = self._format_knowledge_summary(entry)
        if hasattr(entry, 'language'):
            base.update({
                "language": entry.language,
                "dependencies": entry.dependencies,
                "usage_hint": entry.usage_example[:100] + "..." if len(entry.usage_example) > 100 else entry.usage_example
            })
        return base

    def _generate_computation_guidance(self,
                                     task_description: str,
                                     theories: List[KnowledgeEntry],
                                     algorithms: List[KnowledgeEntry]) -> str:
        """生成计算指导"""
        guidance_parts = []

        if theories:
            theory_names = [t.title for t in theories[:2]]
            guidance_parts.append(f"理论基础: 建议参考 {', '.join(theory_names)}")

        if algorithms:
            algorithm_names = [a.title for a in algorithms[:2]]
            guidance_parts.append(f"推荐算法: {', '.join(algorithm_names)}")

        # 基于任务类型的通用建议
        if "forward" in task_description.lower() or "正演" in task_description:
            guidance_parts.append("正演计算建议: 确保模型参数合理，注意数值稳定性")

        if "inversion" in task_description.lower() or "反演" in task_description:
            guidance_parts.append("反演计算建议: 选择合适的正则化参数，验证解的唯一性")

        if "processing" in task_description.lower() or "处理" in task_description:
            guidance_parts.append("数据处理建议: 保持原始数据备份，记录处理参数")

        return "; ".join(guidance_parts) if guidance_parts else "请根据具体需求选择合适的方法和参数"

# ============================================================================
# 预定义知识库内容
# ============================================================================

def initialize_nmo_knowledge(db: KnowledgeDatabase):
    """初始化 NMO 相关知识条目"""

    # 1. NMO 基础理论
    nmo_theory = TheoryKnowledge(
        id="nmo_theory_001",
        title="正常时差校正(NMO)原理",
        type=KnowledgeType.THEORY,
        domain=GeophysicalDomain.SEISMIC,
        tags=["NMO", "时差校正", "双曲线时距", "炮检距"],
        summary="NMO校正通过消除炮检距对反射波到时的影响,将不同炮检距的到时校正到零炮检距",
        content="""
        NMO 校正是地震数据处理的核心步骤,用于消除炮检距对反射波到时的影响。

        **物理意义**:
        - 反射波从震源传播到反射界面再返回接收器
        - 炮检距越大,传播路径越长,到时越晚
        - NMO 校正将不同炮检距的到时"校正"到零炮检距

        **数学表达**:
        双曲线时距关系:
        t(x) = sqrt(t₀² + x²/v²)

        其中:
        - t(x): 炮检距为 x 时的反射波到时
        - t₀: 零炮检距双程旅行时(垂直入射)
        - x: 炮检距(震源到接收器距离)
        - v: 速度(通常用均方根速度 Vrms)

        **校正公式**:
        t₀ = sqrt(t² - x²/v²)

        **适用条件**:
        1. 水平层状介质
        2. 小炮检距假设 (x < 2h, h为深度)
        3. 速度横向均匀

        **常见问题**:
        - 拉伸畸变: 浅层大炮检距会产生拉伸
        - 速度不准: 错误的速度会导致欠校或过校
        - 多次波: NMO 校正不能消除多次波
        """,
        physics_principles=["费马原理", "惠更斯原理", "波动理论"],
        mathematical_formulation="t(x) = sqrt(t₀² + x²/v²)",
        assumptions=["水平层状介质", "小炮检距假设", "速度横向均匀"],
        limitations=["不适用于复杂构造", "速度横向变化大时失效", "对多次波无效"],
        references=[
            "Yilmaz, O. (2001). Seismic Data Analysis. SEG.",
            "Sheriff, R. E. (2002). Encyclopedic Dictionary of Applied Geophysics."
        ],
        difficulty_level=2
    )

    # 2. 速度分析方法
    velocity_analysis = KnowledgeEntry(
        id="velocity_analysis_001",
        title="地震速度分析与 Vrms 估计",
        type=KnowledgeType.METHOD,
        domain=GeophysicalDomain.SEISMIC,
        tags=["速度谱", "Vrms", "相干性分析", "Semblance"],
        summary="速度分析是确定 NMO 校正所需速度参数的关键步骤,主要通过速度谱分析和相干性计算",
        content="""
        速度分析是确定 NMO 校正所需速度参数的关键步骤。

        **主要方法**:

        1. **速度谱(Velocity Spectrum)分析**
           - 基于相干性(Semblance)或叠加能量
           - 扫描一系列试验速度
           - 在正确速度处能量最强/相干性最高

        2. **均方根速度(Vrms)**
           - 定义: 各层速度的加权均方根
           - 公式: Vrms = sqrt(Σ(vi²·ti) / Σti)
           - vi: 第i层的层速度
           - ti: 第i层的垂直双程时

        3. **速度拾取策略**
           - 从浅到深逐层拾取
           - 注意速度的合理性(通常递增)
           - 避免拾取多次波速度

        **质量控制**:
        - 检查校正后的道集是否"拉平"
        - 残余时差分析
        - 速度谱的峰值清晰度
        """,
        references=["SEG Wiki: Velocity Analysis"],
        related_tools=["velocity_spectrum_analysis", "apply_nmo_correction"],
        difficulty_level=3
    )

    # 3. 拉伸畸变处理
    nmo_stretch = KnowledgeEntry(
        id="nmo_stretch_001",
        title="NMO 校正中的拉伸畸变及其处理",
        type=KnowledgeType.BEST_PRACTICE,
        domain=GeophysicalDomain.SEISMIC,
        tags=["拉伸畸变", "Stretch Mute", "切除", "质量控制"],
        summary="拉伸畸变(NMO Stretch)是NMO校正的主要副作用,需要通过拉伸切除等方法处理",
        content="""
        拉伸畸变(NMO Stretch)是 NMO 校正的主要副作用。

        **产生原因**:
        - 大炮检距/浅层情况下,时间校正量大
        - 信号被"拉伸",频率降低,分辨率下降

        **量化指标**:
        拉伸因子 = Δt / t₀ = (t - t₀) / t₀

        经验阈值:
        - < 0.3: 可接受
        - 0.3 - 0.5: 轻度拉伸
        - > 0.5: 严重拉伸,应切除

        **处理策略**:
        1. **拉伸切除(Stretch Mute)**
           - 切除拉伸因子超过阈值的数据
           - 通常在 NMO 前或后应用

        2. **内切除(Inner Mute)**
           - 切除浅层大炮检距数据

        3. **可变拉伸因子**
           - 根据深度调整阈值
           - 深层可容忍更大拉伸

        **实施建议**:
        - 常用阈值: 0.3-0.4
        - 浅层(<0.5s)更严格
        - 结合可视化检查效果
        """,
        references=["Yilmaz, O. (2001). Seismic Data Analysis"],
        related_tools=["apply_nmo_correction", "evaluate_nmo_quality"],
        difficulty_level=3
    )

    # 4. NMO 校正算法实现
    nmo_algorithm = AlgorithmKnowledge(
        id="nmo_algorithm_001",
        title="高效 NMO 校正算法",
        type=KnowledgeType.ALGORITHM,
        domain=GeophysicalDomain.SEISMIC,
        tags=["NMO算法", "插值", "向量化", "NumPy"],
        summary="NMO校正的标准实现流程,包括时差计算、插值重采样和边界处理",
        content="""
        NMO 校正的标准实现流程。

        **算法步骤**:

        1. **输入准备**
           - 地震道集数据: data[traces, samples]
           - 时间轴: time[samples]
           - 炮检距数组: offset[traces]
           - 速度模型: velocity[samples] 或 constant

        2. **时差计算**
           对每个样点时间 t 和每个炮检距 x:
           t_nmo = sqrt(t² - x²/v²)

        3. **插值重采样**
           - 原始数据在时间 t
           - 需要在时间 t_nmo 插值
           - 常用方法: 线性插值、sinc 插值

        4. **边界处理**
           - t_nmo < 0: 设为 0 或 NaN
           - t_nmo > t_max: 超出范围,设为 0

        **优化技巧**:
        - 向量化操作(NumPy)
        - 预计算 x²/v²
        - 使用快速插值方法
        """,
        computational_complexity="O(N_traces × N_samples)",
        input_requirements={
            "data": "ndarray (n_traces, n_samples)",
            "time": "ndarray (n_samples,)",
            "offset": "ndarray (n_traces,)",
            "velocity": "float or ndarray"
        },
        output_format={
            "corrected_data": "ndarray same shape as input"
        },
        implementation_notes="注意处理负时间和边界条件,使用向量化提高性能",
        common_pitfalls=[
            "忘记处理负时间",
            "速度单位不一致(m/s vs km/s)",
            "插值方法选择不当导致假频"
        ],
        performance_considerations=[
            "100 traces × 1000 samples: ~50ms (NumPy)",
            "使用scipy.interpolate.interp1d提高效率"
        ],
        difficulty_level=3
    )

    # 5. 陆上地震 NMO 校正案例
    nmo_case_land = CaseStudyKnowledge(
        id="nmo_case_land_001",
        title="某油田三维地震数据 NMO 校正实例",
        type=KnowledgeType.CASE_STUDY,
        domain=GeophysicalDomain.SEISMIC,
        tags=["陆上地震", "油田勘探", "NMO案例", "工作流"],
        summary="塔里木盆地油田三维地震数据NMO校正处理实例,展示完整工作流程和参数选择",
        content="""
        **项目背景**:
        - 位置: 塔里木盆地
        - 目标层: 4000m 深碳酸盐岩储层
        - 数据质量: 中等,信噪比 3-5

        **速度模型**:
        | 层位 | 深度(m) | 层速度(m/s) | Vrms(m/s) |
        |------|---------|-------------|-----------|
        | 1    | 500     | 2200        | 2200      |
        | 2    | 1500    | 3000        | 2700      |
        | 3    | 3000    | 4200        | 3500      |
        | 4    | 4500    | 5000        | 4000      |

        **处理参数**:
        - 炮检距范围: 0-3000m
        - 最大炮检距/深度比: 0.67
        - 拉伸切除阈值: 0.35
        - 速度拾取间隔: 100ms

        **处理结果**:
        1. 校正前: 反射同相轴呈双曲线形态
        2. 校正后: 同相轴基本拉平,残余时差 < 4ms
        3. 叠加剖面: 信噪比提升 40%,断层成像清晰

        **推荐工作流**:
        1. 初次速度分析(粗网格)
        2. NMO 校正 + 切除
        3. 残余静校正
        4. 精细速度分析
        5. 最终 NMO 校正
        6. 叠加
        """,
        geological_setting="塔里木盆地碳酸盐岩储层",
        data_characteristics={
            "target_depth": "4000m",
            "offset_range": "0-3000m",
            "snr": "3-5"
        },
        methodology_used=["速度谱分析", "NMO校正", "拉伸切除", "残余静校正"],
        results_achieved="信噪比提升40%,断层成像清晰,钻探验证成功",
        lessons_learned=[
            "速度分析应足够密集(CDP间隔 < 500m)",
            "浅层需要应用内切除",
            "深层允许更大的拉伸因子",
            "速度的横向变化需要空间插值"
        ],
        applicability="适用于陆上层状介质地震勘探",
        difficulty_level=3
    )

    # 6. NMO 校正完整工作流模板
    nmo_workflow_template = CodeTemplateKnowledge(
        id="nmo_workflow_template_001",
        title="NMO 校正完整工作流模板",
        type=KnowledgeType.CODE_TEMPLATE,
        domain=GeophysicalDomain.SEISMIC,
        tags=["Python", "NMO", "工作流", "模板代码"],
        summary="适用于 CMP 道集的标准 NMO 处理完整 Python 模板",
        content="NMO 校正完整工作流的 Python 实现模板,包括数据生成、校正、可视化",
        language="python",
        dependencies=["numpy", "matplotlib", "scipy"],
        template_code="""
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import interp1d

class NMOProcessor:
    \"\"\"NMO 校正处理器\"\"\"

    def __init__(self, velocity, stretch_threshold=0.3):
        self.velocity = velocity
        self.stretch_threshold = stretch_threshold

    def compute_traveltime(self, t0, offset):
        \"\"\"计算反射波旅行时(双曲线时距关系)\"\"\"
        return np.sqrt(t0**2 + (offset / self.velocity)**2)

    def nmo_correction(self, data, time, offset):
        \"\"\"执行 NMO 校正\"\"\"
        n_traces, n_samples = data.shape
        corrected = np.zeros_like(data)

        for i, x in enumerate(offset):
            # NMO 校正时间
            t_nmo = np.sqrt(np.maximum(0, time**2 - (x/self.velocity)**2))

            # 拉伸切除
            stretch = (time - t_nmo) / (t_nmo + 1e-10)
            mute_mask = stretch > self.stretch_threshold

            # 插值
            valid = (t_nmo >= time[0]) & (t_nmo <= time[-1]) & ~mute_mask
            if np.any(valid):
                interp = interp1d(time, data[i, :], kind='linear',
                                 bounds_error=False, fill_value=0)
                corrected[i, valid] = interp(t_nmo[valid])

        return corrected

    def visualize_comparison(self, data_before, data_after, time, offset):
        \"\"\"可视化校正前后对比\"\"\"
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

        # 校正前
        im1 = ax1.imshow(data_before.T, aspect='auto', cmap='seismic',
                        extent=[offset[0], offset[-1], time[-1], time[0]])
        ax1.set_xlabel('Offset (m)')
        ax1.set_ylabel('Time (s)')
        ax1.set_title('Before NMO Correction')

        # 校正后
        im2 = ax2.imshow(data_after.T, aspect='auto', cmap='seismic',
                        extent=[offset[0], offset[-1], time[-1], time[0]])
        ax2.set_xlabel('Offset (m)')
        ax2.set_ylabel('Time (s)')
        ax2.set_title('After NMO Correction')

        plt.tight_layout()
        return fig
""",
        usage_example="""
# 使用示例
velocity = 2500  # m/s
processor = NMOProcessor(velocity=velocity, stretch_threshold=0.3)

# 生成模拟数据
time = np.arange(500) * 0.004
offset = np.linspace(0, 2000, 21)
# ... 生成data ...

# 执行校正
corrected = processor.nmo_correction(data, time, offset)

# 可视化
processor.visualize_comparison(data, corrected, time, offset)
plt.show()
""",
        customization_points=[
            "速度模型(常速 vs 变速)",
            "拉伸切除阈值",
            "插值方法(线性 vs sinc)",
            "切除函数设计"
        ],
        difficulty_level=2
    )

    # 存储所有 NMO 知识条目
    nmo_entries = [
        nmo_theory,
        velocity_analysis,
        nmo_stretch,
        nmo_algorithm,
        nmo_case_land,
        nmo_workflow_template
    ]

    for entry in nmo_entries:
        success = db.store_knowledge(entry)
        if success:
            print(f"✅ 成功存储 NMO 知识: {entry.title}")
        else:
            print(f"❌ 存储失败: {entry.title}")


def initialize_default_knowledge_base(db: KnowledgeDatabase):
    """初始化默认知识库内容"""

    # 首先初始化 NMO 知识
    initialize_nmo_knowledge(db)

    # 地震学理论知识
    seismic_theory = TheoryKnowledge(
        id="seismic_wave_theory_001",
        title="地震波传播理论",
        type=KnowledgeType.THEORY,
        domain=GeophysicalDomain.SEISMIC,
        tags=["地震波", "波动方程", "射线理论", "波场"],
        summary="地震波在地球介质中传播的基本理论，包括波动方程、射线理论和波场特征",
        content="""
        地震波传播理论是地震勘探的基础理论框架：

        1. 波动方程基础
        - 弹性波动方程描述地震波在弹性介质中的传播
        - P波（纵波）和S波（横波）的传播特性
        - 波速与介质弹性参数的关系

        2. 射线理论
        - Snell定律描述波在界面的折射
        - 反射和透射系数计算
        - 射线路径和走时计算

        3. 实际应用
        - 地震数据处理中的动校正
        - 速度分析和模型构建
        - 偏移成像的物理基础
        """,
        physics_principles=["弹性波动理论", "惠更斯原理", "费马原理"],
        mathematical_formulation="∇²u = (1/v²)∂²u/∂t² (波动方程)",
        assumptions=["弹性介质", "小振幅假设", "线性叠加"],
        limitations=["忽略非弹性效应", "不适用于复杂散射"],
        references=[
            "Sheriff, R.E. & Geldart, L.P. Exploration Seismology",
            "Aki, K. & Richards, P.G. Quantitative Seismology"
        ]
    )

    # 地震正演算法
    seismic_forward_algo = AlgorithmKnowledge(
        id="seismic_forward_fd_001",
        title="有限差分地震正演",
        type=KnowledgeType.ALGORITHM,
        domain=GeophysicalDomain.SEISMIC,
        tags=["有限差分", "数值建模", "波场模拟"],
        summary="基于有限差分方法的地震波场数值模拟算法",
        content="""
        有限差分地震正演算法实现要点：

        1. 网格离散化
        - 空间网格间距选择（通常λ/10-λ/5）
        - 时间步长稳定性条件（CFL条件）
        - 边界条件处理（PML吸收边界）

        2. 差分格式
        - 空间导数的中心差分近似
        - 时间导数的蛙跳格式
        - 高阶差分提高精度

        3. 震源实现
        - 点源、线源、面源模拟
        - 震源子波设计（雷克子波等）
        - 震源时间函数

        4. 计算优化
        - 并行计算实现
        - 内存优化策略
        - GPU加速技术
        """,
        computational_complexity="O(N×M×T) N,M为空间网格数，T为时间步数",
        input_requirements={
            "velocity_model": "2D/3D速度模型",
            "source_parameters": "震源位置和时间函数",
            "receiver_geometry": "接收器位置"
        },
        output_format={
            "seismograms": "各接收器的地震记录",
            "snapshots": "波场快照（可选）"
        },
        implementation_notes="注意CFL稳定性条件，边界反射处理",
        common_pitfalls=[
            "网格间距过大导致数值频散",
            "时间步长过大导致不稳定",
            "边界反射污染有效信号"
        ]
    )

    # 重力学案例研究
    gravity_case = CaseStudyKnowledge(
        id="gravity_mineral_case_001",
        title="某铁矿区重力勘探案例",
        type=KnowledgeType.CASE_STUDY,
        domain=GeophysicalDomain.GRAVITY,
        tags=["铁矿勘探", "重力异常", "磁法联合"],
        summary="综合重力-磁法勘探在铁矿勘查中的应用案例",
        content="""
        项目背景：某地区铁矿资源勘查

        1. 地质背景
        - 前寒武系变质岩区
        - 条带状铁建造(BIF)赋存
        - 磁铁矿为主要矿物

        2. 物性特征
        - 矿体密度：4.2-4.8 g/cm³
        - 围岩密度：2.6-2.8 g/cm³
        - 密度差：1.5-2.0 g/cm³

        3. 勘探方法
        - 重力测量：网格100m×50m
        - 磁法测量：同重力测网
        - 联合解释和反演

        4. 取得成果
        - 圈定异常体3个
        - 估算资源量2000万吨
        - 钻探验证吻合度85%
        """,
        geological_setting="前寒武系变质岩区",
        data_characteristics={
            "gravity_anomaly_amplitude": "5-15 mGal",
            "magnetic_anomaly_amplitude": "1000-3000 nT",
            "survey_area": "25 km²"
        },
        methodology_used=["重力测量", "磁法测量", "联合反演"],
        results_achieved="成功圈定矿体并指导钻探部署",
        lessons_learned=[
            "重磁联合解释提高解释精度",
            "高精度测量对弱异常识别重要",
            "地质约束是反演成功关键"
        ]
    )

    # Python代码模板
    python_template = CodeTemplateKnowledge(
        id="python_seismic_processing_001",
        title="地震数据处理Python模板",
        type=KnowledgeType.CODE_TEMPLATE,
        domain=GeophysicalDomain.SEISMIC,
        tags=["Python", "ObsPy", "数据处理"],
        summary="基于ObsPy的地震数据读取、处理和分析代码模板",
        content="地震数据处理的标准Python工作流模板",
        language="python",
        dependencies=["obspy", "numpy", "matplotlib", "scipy"],
        template_code="""
import numpy as np
import matplotlib.pyplot as plt
from obspy import read, Trace, Stream
from obspy.signal import filter
from scipy.signal import hilbert

def seismic_data_processor(data_file, processing_params):
    \"\"\"
    地震数据处理主函数

    Parameters:
    -----------
    data_file : str
        数据文件路径
    processing_params : dict
        处理参数字典

    Returns:
    --------
    processed_stream : obspy.Stream
        处理后的数据流
    \"\"\"

    # 1. 数据读取
    st = read(data_file)
    print(f"读取到 {len(st)} 条地震记录")

    # 2. 基本信息检查
    for tr in st:
        print(f"道号: {tr.stats.station}, 采样率: {tr.stats.sampling_rate} Hz")

    # 3. 预处理
    st_processed = st.copy()

    # 去均值和去趋势
    st_processed.detrend('demean')
    st_processed.detrend('linear')

    # 滤波处理
    if 'filter' in processing_params:
        freqmin = processing_params['filter'].get('freqmin', 1.0)
        freqmax = processing_params['filter'].get('freqmax', 50.0)
        st_processed.filter('bandpass', freqmin=freqmin, freqmax=freqmax)

    # 4. 特殊处理
    if processing_params.get('gain_control', False):
        # AGC增益控制
        for tr in st_processed:
            tr.data = apply_agc(tr.data, window_length=500)

    # 5. 质量检查
    quality_metrics = compute_quality_metrics(st_processed)

    return st_processed, quality_metrics

def apply_agc(data, window_length=500):
    \"\"\"应用自动增益控制\"\"\"
    agc_data = np.zeros_like(data)
    half_window = window_length // 2

    for i in range(len(data)):
        start = max(0, i - half_window)
        end = min(len(data), i + half_window)
        window_rms = np.sqrt(np.mean(data[start:end]**2))

        if window_rms > 0:
            agc_data[i] = data[i] / window_rms
        else:
            agc_data[i] = data[i]

    return agc_data

def compute_quality_metrics(stream):
    \"\"\"计算数据质量指标\"\"\"
    metrics = {}

    for tr in stream:
        station = tr.stats.station
        metrics[station] = {
            'max_amplitude': float(np.max(np.abs(tr.data))),
            'rms_amplitude': float(np.sqrt(np.mean(tr.data**2))),
            'zero_crossings': np.sum(np.diff(np.sign(tr.data)) != 0),
            'spectral_centroid': compute_spectral_centroid(tr.data, tr.stats.sampling_rate)
        }

    return metrics

def compute_spectral_centroid(data, sampling_rate):
    \"\"\"计算频谱重心\"\"\"
    fft = np.fft.fft(data)
    freqs = np.fft.fftfreq(len(data), 1/sampling_rate)
    magnitude = np.abs(fft)

    # 只考虑正频率
    positive_freqs = freqs[:len(freqs)//2]
    positive_magnitude = magnitude[:len(magnitude)//2]

    if np.sum(positive_magnitude) > 0:
        centroid = np.sum(positive_freqs * positive_magnitude) / np.sum(positive_magnitude)
        return float(centroid)
    else:
        return 0.0

# 使用示例
if __name__ == "__main__":
    # 处理参数配置
    params = {
        'filter': {
            'freqmin': 5.0,
            'freqmax': 80.0
        },
        'gain_control': True
    }

    # 处理数据
    processed_data, quality = seismic_data_processor("example.segy", params)

    # 可视化
    processed_data.plot()
    plt.show()
""",
        usage_example="""
# 快速使用示例
params = {'filter': {'freqmin': 10, 'freqmax': 60}}
processed_stream, metrics = seismic_data_processor('data.segy', params)
""",
        customization_points=[
            "滤波参数调整",
            "增益控制窗口长度",
            "质量指标计算方法",
            "可视化样式定制"
        ]
    )

    # 存储所有知识条目
    knowledge_entries = [
        seismic_theory,
        seismic_forward_algo,
        gravity_case,
        python_template
    ]

    for entry in knowledge_entries:
        success = db.store_knowledge(entry)
        if success:
            print(f"成功存储知识条目: {entry.title}")
        else:
            print(f"存储失败: {entry.title}")

# ============================================================================
# 知识库查询接口
# ============================================================================

class KnowledgeQueryInterface:
    """知识库查询接口"""

    def __init__(self, db_path: str = None):
        self.db = KnowledgeDatabase(db_path)
        self.retriever = IntelligentKnowledgeRetriever(self.db)

    async def query_for_agent(self, user_query: str, context: Dict[str, Any]) -> str:
        """为Agent提供知识查询服务"""
        try:
            # 提取任务信息
            task_description = context.get('task_description', user_query)
            method_type = context.get('method_type', 'general')
            user_level = context.get('user_experience_level', 3)

            # 检索相关知识
            knowledge_result = await self.retriever.retrieve_for_computation_task(
                task_description, method_type, user_level
            )

            # 格式化为Agent可用的文本
            response_parts = []

            if knowledge_result.get('theoretical_background'):
                theories = knowledge_result['theoretical_background']
                response_parts.append("相关理论基础:")
                for theory in theories[:2]:  # 限制数量
                    response_parts.append(f"- {theory['title']}: {theory['summary']}")

            if knowledge_result.get('recommended_algorithms'):
                algorithms = knowledge_result['recommended_algorithms']
                response_parts.append("\n推荐计算方法:")
                for algo in algorithms[:2]:
                    response_parts.append(f"- {algo['title']}: {algo['summary']}")

            if knowledge_result.get('computation_guidance'):
                response_parts.append(f"\n实施建议: {knowledge_result['computation_guidance']}")

            if knowledge_result.get('relevant_cases'):
                cases = knowledge_result['relevant_cases']
                if cases:
                    response_parts.append(f"\n参考案例: {cases[0]['title']}")

            return "\n".join(response_parts) if response_parts else "暂未找到相关知识，建议查阅专业文献或咨询专家。"

        except Exception as e:
            return f"知识库查询出错: {str(e)}"

# ============================================================================
# 模块初始化和测试
# ============================================================================

def setup_geoworld_knowledge_base(db_path: str = None) -> KnowledgeQueryInterface:
    """设置GeoWorld知识库"""
    interface = KnowledgeQueryInterface(db_path)

    # 检查是否需要初始化
    test_entries = interface.db.search_knowledge(limit=1)
    if not test_entries:
        print("初始化默认知识库...")
        initialize_default_knowledge_base(interface.db)
        print("知识库初始化完成")

    return interface

# 导出主要类和函数
__all__ = [
    'KnowledgeType', 'GeophysicalDomain', 'KnowledgeEntry',
    'TheoryKnowledge', 'AlgorithmKnowledge', 'CaseStudyKnowledge', 'CodeTemplateKnowledge',
    'KnowledgeDatabase', 'IntelligentKnowledgeRetriever',
    'KnowledgeQueryInterface', 'setup_geoworld_knowledge_base'
]