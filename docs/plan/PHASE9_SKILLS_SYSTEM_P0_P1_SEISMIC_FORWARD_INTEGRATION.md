# Phase 9: Skills System P0/P1 能力建设 + 地震正演工具库集成方案

**文档版本**: 1.0.0
**创建日期**: 2025-11-22
**状态**: 规划中
**前置阶段**: Phase 8.2 - LLM工具选择系统 (96% Hit Rate, 86% P@1)

---

## 📋 执行摘要

本方案提出将 Skills System 的 P0/P1 能力建设与地震正演规范工具库建设**深度耦合**，以地震正演工作流为具体案例，驱动以下核心能力的实现：

- **P0 能力**: 参数验证、依赖检查
- **P1 能力**: 工作流编排、成本估算、质量控制

**核心理念**: 不先设计通用架构再套用，而是**以具体问题（地震正演）驱动架构设计**，避免过度抽象，确保实用性。

**预期收益**:
- Skills System 从"仅工具选择"提升为"智能工作流引擎"（潜力利用率 5% → 40%）
- 地震正演规范工具库获得完整的质量保障体系
- 用户体验大幅提升：自动参数补全、工作流自动编排、质量自动检查

---

## 🎯 背景与动机

### 当前状态评估

#### Phase 8.2 成果
- ✅ LLM工具选择系统成熟（96% Hit Rate, 86% P@1）
- ✅ Skills System 完整元数据体系（40+字段，2000+行代码）
- ⚠️ **问题**: Skills System 95%的元数据字段未被利用，仅用于工具选择

#### 架构缺陷分析
根据前期架构评估（详见架构评估报告），当前 V2 存在以下关键缺陷：

1. **缺少领域状态模型** - 无多模态数据负载、工作流状态
2. **无数据管道抽象** - 缺少生产级数据处理架构
3. **工具系统浅层集成** - Skills System 潜力未充分发挥

#### 规范工具库建设需求
根据 PROJECT_HANDOFF.md 新战略：
- 垂直深耕地震领域（不是横向多领域扩展）
- Phase 1: 地震正演规范库（3-5个工具，从GitHub提取）
- Phase 2: 地震反演规范库

### 战略耦合的优势

**地震正演工作流的天然复杂性 = Skills System 的最佳试验田**

```
速度模型构建 → 射线追踪 → 波场计算 → 合成记录生成 → 可视化
     ↓             ↓           ↓            ↓             ↓
  参数验证      依赖检查    成本估算    质量控制      结果展示
  (P0)          (P0)        (P1)        (P1)          (现有)
```

这完美匹配 Skills System P0/P1 的所有设计能力：
- 参数验证: 速度模型是否物理合理？
- 依赖检查: 射线追踪需要速度模型
- 工作流编排: 5个步骤的自动串联
- 成本估算: 波场计算耗时，需要用户预警
- 质量控制: 合成记录数值稳定性检查

---

## 🏗️ 技术方案设计

### 1. Skills System 元数据字段的深度利用

当前 `SkillMetadata` 包含40+字段，但仅 `name`, `description`, `category`, `tags`, `use_cases` 用于工具选择。以下字段将被激活：

#### P0 关键字段

| 字段名 | 类型 | 当前状态 | P0 用途 |
|-------|------|---------|---------|
| `assumptions` | List[str] | ❌ 未使用 | **参数验证** - 检查输入是否违反假设<br>示例: "速度递增" → 验证 velocities 是否递增 |
| `limitations` | List[str] | ❌ 未使用 | **参数验证** - 预警用户使用限制<br>示例: "炮检距 < 5km" → 检查 offset 范围 |
| `examples` | List[SkillExample] | ⚠️ 仅展示 | **参数自动填充** - 提取默认值<br>示例: 用户未提供 source_frequency → 使用示例中的 30 Hz |
| `related_skills` | List[str] | ❌ 未使用 | **依赖检查** - 构建工具依赖图<br>示例: "seismic_forward_1d" 依赖 "velocity_model_builder" |
| `dependencies` | List[str] | ⚠️ 仅展示 | **Python依赖检查** - 运行时验证 numpy/scipy 版本 |

#### P1 关键字段

| 字段名 | 类型 | 当前状态 | P1 用途 |
|-------|------|---------|---------|
| `computational_cost` | ComputationalCost | ❌ 未使用 | **成本估算** - 预警用户等待时间<br>示例: HIGH → "预计耗时30秒，请耐心等待" |
| `quality_metrics` | List[str] | ❌ 未使用 | **质量控制** - 自动检查输出质量<br>示例: "残余时差 < 4ms" → 计算并验证 |
| `SkillBundle.workflow_template` | str | ❌ 未使用 | **工作流编排** - 定义步骤顺序和依赖 |
| `physical_basis` | List[str] | ❌ 未使用 | **原理解释** - 向用户解释工具背后的物理原理 |
| `mathematical_formulation` | str | ❌ 未使用 | **公式展示** - 显示数学表达式 |

---

### 2. 地震正演工作流案例设计

#### 2.1 工作流定义

**目标**: 一维声波正演完整流程

```
Step 1: velocity_model_builder (速度模型构建)
  ↓ 输出: VelocityModel 对象
Step 2: seismic_forward_1d (一维声波正演)
  ↓ 输入: VelocityModel
  ↓ 输出: SyntheticSeismogram 对象
Step 3: seismic_waveform_qc (波形质量检查)
  ↓ 输入: SyntheticSeismogram
  ↓ 输出: QCReport
Step 4: visualize_seismic_record (可视化)
  ↓ 输入: SyntheticSeismogram
  ↓ 输出: 图表文件
```

#### 2.2 工具元数据定义（详细示例）

##### 工具1: 速度模型构建器

```python
VELOCITY_MODEL_BUILDER_METADATA = create_skill_metadata(
    id="velocity_model_builder",
    name="速度模型构建器",
    name_en="Velocity Model Builder",
    category=SkillCategory.SEISMIC,

    short_description="构建层状速度模型，用于正演计算",

    detailed_description="""
    构建层状速度模型，支持：
    - 常速层状模型
    - 线性变速模型
    - 导入外部速度文件

    基于 SimPEG.VelocityModel 实现。
    """,

    use_cases=[
        "正演建模",
        "速度分析",
        "模型测试"
    ],

    examples=[{
        "description": "三层速度模型",
        "parameters": {
            "layer_velocities": [2000, 3000, 4000],  # m/s
            "layer_thicknesses": [500, 800, 1000],   # m
            "model_type": "constant"
        },
        "expected_output": "VelocityModel 对象",
        "use_case": "简单层状盆地模拟"
    }],

    # ========== P0: 参数验证关键字段 ==========
    assumptions=[
        "水平层状介质",
        "各向同性",
        "速度正值且通常递增（沉积盆地）"
    ],

    limitations=[
        "不支持横向变速",
        "最多100层（性能限制）",
        "不考虑速度各向异性"
    ],

    # ========== P0: 依赖关系 ==========
    dependencies=["numpy", "scipy"],
    related_skills=[],  # 这是起点工具，无前置依赖

    # ========== P1: 成本与质量 ==========
    computational_cost=ComputationalCost.LOW,  # < 1s

    quality_metrics=[
        "速度值 > 0",
        "层速度比 < 10 (物理合理性)",
        "总层数 ≤ 100"
    ],

    # ========== 其他字段 ==========
    physical_basis=[
        "弹性波传播理论",
        "层状介质假设"
    ],

    version="1.0.0",
    author="GeoWorld Team",
    references=[
        "github.com/simpeg/simpeg - VelocityModel class"
    ]
)
```

##### 工具2: 一维声波正演

```python
SEISMIC_FORWARD_1D_METADATA = create_skill_metadata(
    id="seismic_forward_1d",
    name="一维声波正演",
    name_en="1D Acoustic Forward Modeling",
    category=SkillCategory.SEISMIC,

    short_description="基于射线理论的一维声波正演，生成合成地震记录",

    detailed_description="""
    一维声波正演工具，基于 SimPEG 实现。

    主要功能：
    - 射线追踪计算
    - 反射系数计算
    - 合成地震记录生成
    - 支持不同震源子波

    适用于速度模型验证、合成数据生成、教学演示。
    """,

    use_cases=[
        "速度模型验证",
        "合成数据生成",
        "教学演示",
        "正演建模研究"
    ],

    examples=[{
        "description": "标准一维正演",
        "parameters": {
            "velocity_model": "从 velocity_model_builder 获取",
            "source_frequency": 30.0,  # Hz
            "receiver_offsets": [0, 100, 200, 500, 1000],  # m
            "time_length": 2.0,  # s
            "dt": 0.002  # s
        },
        "expected_output": "SyntheticSeismogram 对象",
        "use_case": "速度模型验证"
    }],

    # ========== P0: 参数验证关键字段 ==========
    assumptions=[
        "一维层状模型",
        "声波近似（忽略S波）",
        "震源频率 5-100 Hz",
        "小角度入射（射线理论有效）"
    ],

    limitations=[
        "不考虑衰减（Q值）",
        "不考虑多次波",
        "炮检距 < 5km（射线理论有效范围）",
        "不支持复杂波场模拟"
    ],

    # ========== P0: 依赖关系（关键！）==========
    dependencies=["numpy", "scipy", "matplotlib"],
    related_skills=["velocity_model_builder"],  # 依赖速度模型！

    # ========== P1: 成本与质量 ==========
    computational_cost=ComputationalCost.MEDIUM,  # 1-10s，依赖层数和炮检距数量

    quality_metrics=[
        "采样率满足 Nyquist 准则: dt ≤ 1/(2*f_max)",
        "记录长度覆盖最深反射",
        "数值稳定性（无 NaN/Inf）",
        "反射系数合理范围 [-1, 1]"
    ],

    # ========== 其他字段 ==========
    physical_basis=[
        "射线理论",
        "Snell定律",
        "反射透射系数",
        "褶积模型"
    ],

    mathematical_formulation="t(x) = sqrt(t0^2 + x^2/v_rms^2)  (双曲线时距)",

    version="1.0.0",
    references=[
        "github.com/simpeg/simpeg - Seismic module",
        "Yilmaz, O. (2001). Seismic Data Analysis. SEG."
    ]
)
```

##### 工具3: 波形质量检查

```python
SEISMIC_WAVEFORM_QC_METADATA = create_skill_metadata(
    id="seismic_waveform_qc",
    name="地震波形质量检查",
    name_en="Seismic Waveform QC",
    category=SkillCategory.DATA_PROCESSING,

    short_description="检查合成地震记录的质量和物理合理性",

    detailed_description="""
    自动检查波形的：
    - 信噪比（SNR）
    - 频率内容（频谱分析）
    - 数值稳定性（NaN/Inf检测）
    - 振幅范围（削波检测）

    生成详细的QC报告。
    """,

    use_cases=[
        "质量控制",
        "数值验证",
        "结果审核"
    ],

    examples=[{
        "description": "标准QC检查",
        "parameters": {
            "seismic_data": "从 seismic_forward_1d 获取",
            "expected_snr_min": 10.0  # dB
        },
        "expected_output": "QCReport 对象",
        "use_case": "正演结果验证"
    }],

    # ========== P0: 依赖关系 ==========
    dependencies=["numpy", "scipy"],
    related_skills=["seismic_forward_1d"],  # 依赖正演结果

    # ========== P1: 质量指标 ==========
    computational_cost=ComputationalCost.LOW,

    quality_metrics=[
        "SNR > 10 dB",
        "主频在期望范围内",
        "无削波现象（max < 0.95 * clip_value）",
        "无数值异常"
    ],

    version="1.0.0"
)
```

#### 2.3 工作流定义（SkillBundle）

```python
# src/react_agent/skills_system/workflows.py (新建文件)

from .metadata import SkillBundle, SkillCategory

SEISMIC_FORWARD_1D_WORKFLOW = SkillBundle(
    id="seismic_forward_1d_workflow",
    name="一维地震正演完整流程",
    description="从速度模型构建到结果可视化的完整一维正演工作流",

    skills=[
        "velocity_model_builder",      # Step 1
        "seismic_forward_1d",          # Step 2
        "seismic_waveform_qc",         # Step 3
        "visualize_seismic_record"     # Step 4
    ],

    workflow_template="""
    一维地震正演工作流（4步骤）:

    1. 构建速度模型 (velocity_model_builder)
       ├─ 输入: layer_velocities, layer_thicknesses
       └─ 输出: VelocityModel 对象

    2. 执行正演计算 (seismic_forward_1d)
       ├─ 输入: VelocityModel, source_frequency, receiver_offsets
       └─ 输出: SyntheticSeismogram 对象

    3. 质量检查 (seismic_waveform_qc)
       ├─ 输入: SyntheticSeismogram
       └─ 输出: QCReport (SNR, 频谱, 稳定性)

    4. 可视化结果 (visualize_seismic_record)
       ├─ 输入: SyntheticSeismogram
       └─ 输出: 图表文件（波形图、频谱图）

    数据流: VelocityModel → SyntheticSeismogram → QCReport + Visualization
    """,

    category=SkillCategory.SEISMIC
)
```

---

### 3. P0 能力实现：参数验证与依赖检查

#### 3.1 参数验证器

**文件**: `src/react_agent/skills_system/parameter_validator.py` (新建)

```python
"""基于元数据的智能参数验证器"""

from typing import Dict, Any, Tuple, List
from .wrapper import SkillWrapper

class ValidationResult:
    """参数验证结果"""
    def __init__(
        self,
        is_valid: bool,
        message: str,
        auto_filled: Dict[str, Any] = None,
        warnings: List[str] = None,
        errors: List[str] = None
    ):
        self.is_valid = is_valid
        self.message = message
        self.auto_filled = auto_filled or {}
        self.warnings = warnings or []
        self.errors = errors or []

class ParameterValidator:
    """基于元数据的参数验证器

    利用 SkillMetadata 中的以下字段进行智能验证：
    - assumptions: 检查参数是否违反方法假设
    - limitations: 预警参数是否超出使用限制
    - examples: 自动填充默认参数
    """

    def validate(
        self,
        skill: SkillWrapper,
        params: Dict[str, Any]
    ) -> ValidationResult:
        """
        执行前参数验证

        Args:
            skill: 技能包装器
            params: 用户提供的参数

        Returns:
            ValidationResult 对象
        """
        issues = []
        warnings = []
        auto_filled = {}

        # 1. 基于 assumptions 验证
        assumption_errors = self._validate_assumptions(skill, params)
        issues.extend(assumption_errors)

        # 2. 基于 limitations 验证
        limitation_warnings = self._validate_limitations(skill, params)
        warnings.extend(limitation_warnings)

        # 3. 基于 examples 自动填充默认值
        auto_filled = self._auto_fill_from_examples(skill, params)
        if auto_filled:
            warnings.append(
                f"ℹ️ 自动填充参数: {', '.join(auto_filled.keys())}"
            )

        # 4. 生成验证结果
        is_valid = len(issues) == 0

        if is_valid and len(warnings) == 0:
            message = f"✅ 参数验证通过"
        elif is_valid:
            message = f"✅ 参数验证通过\n" + "\n".join(warnings)
        else:
            message = f"❌ 参数验证失败\n" + "\n".join(issues)
            if warnings:
                message += "\n" + "\n".join(warnings)

        return ValidationResult(
            is_valid=is_valid,
            message=message,
            auto_filled=auto_filled,
            warnings=warnings,
            errors=issues
        )

    def _validate_assumptions(
        self,
        skill: SkillWrapper,
        params: Dict[str, Any]
    ) -> List[str]:
        """基于 assumptions 字段验证参数"""
        errors = []
        assumptions = skill.metadata.assumptions

        if not assumptions:
            return errors

        # 针对不同工具的特定验证逻辑
        if skill.id == "velocity_model_builder":
            velocities = params.get("layer_velocities", [])

            # 检查"速度正值"假设
            if any(v <= 0 for v in velocities):
                errors.append(
                    f"❌ 违反假设 '速度正值': 发现非正速度值 {[v for v in velocities if v <= 0]}"
                )

            # 检查"速度递增"假设（警告级别）
            if velocities and velocities != sorted(velocities):
                # 这是警告，不是错误
                pass  # 在 warnings 中处理

        elif skill.id == "seismic_forward_1d":
            freq = params.get("source_frequency")

            # 检查"震源频率 5-100 Hz"假设
            if freq is not None and not (5 <= freq <= 100):
                errors.append(
                    f"❌ 违反假设 '震源频率 5-100 Hz': 当前频率 {freq} Hz 超出有效范围"
                )

            # 检查采样率满足 Nyquist 准则
            dt = params.get("dt")
            if dt and freq:
                nyquist_dt = 1 / (2 * freq)
                if dt > nyquist_dt:
                    errors.append(
                        f"❌ 违反 Nyquist 准则: dt={dt}s > {nyquist_dt:.4f}s (需 ≤ 1/(2*f))"
                    )

        return errors

    def _validate_limitations(
        self,
        skill: SkillWrapper,
        params: Dict[str, Any]
    ) -> List[str]:
        """基于 limitations 字段验证参数（警告级别）"""
        warnings = []
        limitations = skill.metadata.limitations

        if not limitations:
            return warnings

        # 针对不同工具的限制检查
        if skill.id == "velocity_model_builder":
            num_layers = len(params.get("layer_velocities", []))

            # 检查"最多100层"限制
            if num_layers > 100:
                warnings.append(
                    f"❌ 超出限制 '最多100层': 当前 {num_layers} 层，可能导致性能问题"
                )

        elif skill.id == "seismic_forward_1d":
            offsets = params.get("receiver_offsets", [])

            # 检查"炮检距 < 5km"限制
            max_offset = max([abs(off) for off in offsets]) if offsets else 0
            if max_offset > 5000:
                warnings.append(
                    f"⚠️ 超出限制 '炮检距 < 5km': 最大炮检距 {max_offset}m，射线理论可能失效"
                )

        return warnings

    def _auto_fill_from_examples(
        self,
        skill: SkillWrapper,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """基于 examples 字段自动填充默认参数"""
        auto_filled = {}

        if not skill.metadata.examples:
            return auto_filled

        # 使用第一个示例的参数作为默认值
        example_params = skill.metadata.examples[0].parameters

        for key, default_value in example_params.items():
            # 如果用户未提供该参数，且示例中有值，则自动填充
            if key not in params and default_value is not None:
                # 跳过特殊说明性值（如 "从 xxx 获取"）
                if isinstance(default_value, str) and "获取" in default_value:
                    continue

                auto_filled[key] = default_value

        return auto_filled
```

#### 3.2 工作流依赖检查器（扩展现有代码）

**文件**: `src/react_agent/skills_system/agent_integration.py` (扩展)

```python
# 在现有 DependencyChecker 类中添加方法

class DependencyChecker:
    # ... 现有代码 ...

    @staticmethod
    def check_workflow_dependencies(
        current_tool_id: str,
        state: "State",  # GeophysicalState
        skill_registry: "ExecutableSkillRegistry"
    ) -> Tuple[bool, str]:
        """
        检查工具在当前状态下的工作流依赖是否满足

        利用 SkillMetadata.related_skills 字段构建依赖图

        Args:
            current_tool_id: 当前要执行的工具ID
            state: 当前 Agent 状态（包含已执行工具历史）
            skill_registry: 技能注册表

        Returns:
            (dependencies_met, message)

        示例:
            seismic_forward_1d.related_skills = ["velocity_model_builder"]
            如果 state 中未执行 velocity_model_builder，则返回 False
        """
        skill = skill_registry.get(current_tool_id)
        if not skill:
            return False, f"❌ 工具 '{current_tool_id}' 不存在于注册表"

        # 获取依赖工具列表
        required_skills = skill.metadata.related_skills

        if not required_skills:
            return True, "✅ 无前置依赖，可直接执行"

        # 检查状态中是否已执行依赖工具
        # 假设 GeophysicalState 有 processing_results 字段记录执行历史
        executed_tools = getattr(state, "executed_tool_ids", [])

        # 或者从 performance_metrics 中提取
        if not executed_tools and hasattr(state, "performance_metrics"):
            executed_tools = state.performance_metrics.get("executed_tools", [])

        missing_deps = []
        for dep_id in required_skills:
            if dep_id not in executed_tools:
                missing_deps.append(dep_id)

        if missing_deps:
            # 获取依赖工具的中文名称
            dep_names = []
            for dep_id in missing_deps:
                dep_skill = skill_registry.get(dep_id)
                if dep_skill:
                    dep_names.append(f"{dep_skill.name} ({dep_id})")
                else:
                    dep_names.append(dep_id)

            return False, (
                f"❌ 缺少前置工具，请先执行：\n" +
                "\n".join(f"  - {name}" for name in dep_names) +
                f"\n\n💡 建议使用工作流: {current_tool_id}_workflow"
            )

        return True, f"✅ 前置依赖已满足: {', '.join(required_skills)}"

    @staticmethod
    def build_dependency_graph(
        skills: List["SkillWrapper"]
    ) -> Dict[str, List[str]]:
        """
        构建工具依赖图

        Args:
            skills: 技能列表

        Returns:
            依赖图字典 {tool_id: [依赖的tool_ids]}

        示例:
            {
                "velocity_model_builder": [],
                "seismic_forward_1d": ["velocity_model_builder"],
                "seismic_waveform_qc": ["seismic_forward_1d"],
                "visualize_seismic_record": ["seismic_forward_1d"]
            }
        """
        graph = {}
        for skill in skills:
            graph[skill.id] = skill.metadata.related_skills
        return graph
```

---

### 4. P1 能力实现：工作流编排引擎

#### 4.1 工作流步骤数据模型

**文件**: `src/react_agent/orchestration/__init__.py` (新建目录和文件)

```python
"""工作流编排模块"""

from dataclasses import dataclass
from typing import Optional, Dict, Any

@dataclass
class WorkflowStep:
    """工作流步骤"""
    skill_id: str
    skill_name: str
    status: str  # "pending" | "running" | "completed" | "failed" | "skipped"
    input_data: Optional[Dict[str, Any]] = None
    output_data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    execution_time: Optional[float] = None  # 秒
    qc_result: Optional[str] = None

    def __repr__(self):
        status_icon = {
            "pending": "⏸️",
            "running": "⚙️",
            "completed": "✅",
            "failed": "❌",
            "skipped": "⏭️"
        }.get(self.status, "❓")

        return f"{status_icon} {self.skill_name} ({self.status})"
```

#### 4.2 工作流引擎核心实现

**文件**: `src/react_agent/orchestration/workflow_engine.py` (新建)

```python
"""工作流编排引擎

提供基于 SkillBundle 的自动化工作流执行能力。
"""

import time
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass

from react_agent.skills_system import (
    SkillBundle,
    SkillWrapper,
    ExecutableSkillRegistry
)
from react_agent.skills_system.parameter_validator import ParameterValidator
from react_agent.skills_system.agent_integration import DependencyChecker
from react_agent.state import State

from .models import WorkflowStep


class WorkflowEngine:
    """工作流编排引擎

    核心功能:
    - 自动执行 SkillBundle 定义的工作流
    - 集成 P0: 参数验证、依赖检查
    - 集成 P1: 成本估算、质量控制
    - 数据在步骤间自动传递
    - 失败时支持错误恢复（可选）
    """

    def __init__(
        self,
        skill_registry: ExecutableSkillRegistry,
        state: Optional[State] = None
    ):
        self.registry = skill_registry
        self.state = state
        self.validator = ParameterValidator()
        self.dep_checker = DependencyChecker()

    def execute_workflow(
        self,
        workflow: SkillBundle,
        initial_params: Dict[str, Any],
        param_mapper: Optional[Callable] = None,
        verbose: bool = True
    ) -> Dict[str, Any]:
        """
        执行完整工作流

        Args:
            workflow: 工作流定义（SkillBundle）
            initial_params: 初始参数（用户输入）
            param_mapper: 可选的参数映射函数，用于准备每个步骤的参数
            verbose: 是否打印详细日志

        Returns:
            工作流执行结果字典:
            {
                "workflow_id": str,
                "status": "completed" | "failed",
                "steps": List[WorkflowStep],
                "final_result": Any,
                "total_time": float,
                "summary": str
            }
        """
        if verbose:
            self._print_workflow_header(workflow)

        steps: List[WorkflowStep] = []
        context = {}  # 工作流上下文，存储中间结果
        start_time = time.time()

        # 初始化步骤
        for skill_id in workflow.skills:
            skill = self.registry.get(skill_id)
            if not skill:
                raise ValueError(f"工具 '{skill_id}' 不存在于注册表")

            steps.append(WorkflowStep(
                skill_id=skill_id,
                skill_name=skill.name,
                status="pending"
            ))

        # 逐步执行
        for i, step in enumerate(steps):
            if verbose:
                print(f"\n{'='*70}")
                print(f"[Step {i+1}/{len(steps)}] {step.skill_name}")
                print(f"{'='*70}")

            skill = self.registry.get(step.skill_id)
            step.status = "running"
            step_start_time = time.time()

            try:
                # 1. 准备参数
                if param_mapper:
                    params = param_mapper(skill, initial_params, context)
                else:
                    params = self._default_param_mapper(skill, initial_params, context)

                if verbose:
                    print(f"📋 参数: {self._format_params(params)}")

                # 2. P0: 参数验证
                validation_result = self.validator.validate(skill, params)
                if verbose:
                    print(f"\n{validation_result.message}")

                if not validation_result.is_valid:
                    step.status = "failed"
                    step.error = validation_result.message
                    break

                # 合并自动填充的参数
                params.update(validation_result.auto_filled)
                step.input_data = params

                # 3. P0: 依赖检查（如果 state 可用）
                if self.state:
                    deps_met, dep_msg = self.dep_checker.check_workflow_dependencies(
                        step.skill_id, self.state, self.registry
                    )
                    if verbose:
                        print(f"{dep_msg}")

                    if not deps_met:
                        step.status = "failed"
                        step.error = dep_msg
                        break

                # 4. P1: 成本估算与用户提示
                cost = skill.metadata.computational_cost
                if verbose:
                    cost_msg = {
                        "low": "⚡ 快速执行 (< 1s)",
                        "medium": "⏱️  正常耗时 (1-10s)",
                        "high": "⏳ 需要等待 (10-60s)",
                        "very_high": "☕ 请耐心等待 (> 1分钟)"
                    }.get(cost.value, "")
                    if cost_msg:
                        print(f"\n{cost_msg}")

                # 5. 执行工具
                if verbose:
                    print(f"\n⚙️  正在执行 {skill.name}...")

                result = skill.execute(params)

                # 6. P1: 质量检查
                qc_passed, qc_msg = self._quality_check(skill, result)
                if verbose:
                    print(f"\n{qc_msg}")
                step.qc_result = qc_msg

                # 7. 保存结果到上下文
                context[step.skill_id] = result
                step.output_data = result
                step.status = "completed"
                step.execution_time = time.time() - step_start_time

                if verbose:
                    print(f"\n✅ {step.skill_name} 执行成功 (耗时 {step.execution_time:.2f}s)")

            except Exception as e:
                step.status = "failed"
                step.error = str(e)
                step.execution_time = time.time() - step_start_time

                if verbose:
                    print(f"\n❌ {step.skill_name} 执行失败: {e}")

                # 可选: 错误恢复逻辑
                # if self._should_retry(skill, e):
                #     ...

                break

        # 计算总时间
        total_time = time.time() - start_time

        # 工作流总结
        if verbose:
            self._print_workflow_summary(workflow, steps, total_time)

        # 构建返回结果
        completed_steps = sum(1 for s in steps if s.status == "completed")
        workflow_status = "completed" if completed_steps == len(steps) else "failed"

        return {
            "workflow_id": workflow.id,
            "workflow_name": workflow.name,
            "status": workflow_status,
            "steps": steps,
            "final_result": context.get(workflow.skills[-1]) if workflow_status == "completed" else None,
            "total_time": total_time,
            "context": context,
            "summary": self._generate_summary(workflow, steps, workflow_status)
        }

    def _default_param_mapper(
        self,
        skill: SkillWrapper,
        initial_params: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        默认参数映射器：从初始参数和上下文中提取工具需要的参数

        这个方法需要根据具体工具定制。对于地震正演工作流：
        - velocity_model_builder: 使用 initial_params
        - seismic_forward_1d: 使用 context 中的 velocity_model
        - seismic_waveform_qc: 使用 context 中的 seismogram
        - visualize_seismic_record: 使用 context 中的 seismogram
        """
        params = {}

        if skill.id == "velocity_model_builder":
            # 第一步：使用初始参数
            params = {
                "layer_velocities": initial_params.get("layer_velocities"),
                "layer_thicknesses": initial_params.get("layer_thicknesses"),
                "model_type": initial_params.get("model_type", "constant")
            }

        elif skill.id == "seismic_forward_1d":
            # 第二步：使用上一步的速度模型
            params = {
                "velocity_model": context.get("velocity_model_builder"),
                "source_frequency": initial_params.get("source_frequency", 30.0),
                "receiver_offsets": initial_params.get("receiver_offsets", [0, 100, 500, 1000]),
                "time_length": initial_params.get("time_length", 2.0),
                "dt": initial_params.get("dt", 0.002)
            }

        elif skill.id == "seismic_waveform_qc":
            # 第三步：使用正演结果
            params = {
                "seismic_data": context.get("seismic_forward_1d"),
                "expected_snr_min": initial_params.get("expected_snr_min", 10.0)
            }

        elif skill.id == "visualize_seismic_record":
            # 第四步：可视化正演结果
            params = {
                "seismic_data": context.get("seismic_forward_1d"),
                "display_type": initial_params.get("display_type", "wiggle"),
                "save_path": initial_params.get("save_path", "output/seismic_record.png")
            }

        else:
            # 通用逻辑：尝试从 initial_params 中提取
            # 这里可以根据工具的 args_schema 动态提取
            params = initial_params.copy()

        return params

    def _quality_check(
        self,
        skill: SkillWrapper,
        result: Any
    ) -> Tuple[bool, str]:
        """
        P1: 基于 quality_metrics 检查结果

        利用 SkillMetadata.quality_metrics 字段定义的质量标准
        """
        metrics = skill.metadata.quality_metrics

        if not metrics:
            return True, "ℹ️  无质量指标定义，跳过检查"

        issues = []

        # 示例：检查速度模型质量
        if skill.id == "velocity_model_builder":
            if isinstance(result, dict):
                velocities = result.get("velocities", [])

                # 检查"速度值 > 0"
                if any(v <= 0 for v in velocities):
                    issues.append("❌ 速度值 ≤ 0")

                # 检查"层速度比 < 10"
                if len(velocities) > 1:
                    ratios = [velocities[i+1]/velocities[i] for i in range(len(velocities)-1)]
                    if any(r > 10 for r in ratios):
                        issues.append("⚠️ 层速度比 > 10 (物理不合理)")

        # 示例：检查地震记录质量
        elif skill.id == "seismic_forward_1d":
            import numpy as np

            if isinstance(result, dict):
                data = result.get("seismogram", np.array([]))

                # 检查数值稳定性
                if np.any(np.isnan(data)):
                    issues.append("❌ 存在 NaN 值")
                if np.any(np.isinf(data)):
                    issues.append("❌ 存在 Inf 值")

                # 检查反射系数范围（如果有）
                if "reflection_coefficients" in result:
                    rc = result["reflection_coefficients"]
                    if np.any(np.abs(rc) > 1):
                        issues.append("⚠️ 反射系数超出 [-1, 1] 范围")

        # 示例：检查 QC 报告
        elif skill.id == "seismic_waveform_qc":
            if isinstance(result, dict):
                snr = result.get("snr", 0)
                if snr < 10:
                    issues.append(f"⚠️ SNR={snr:.1f}dB < 10dB (期望值)")

        if issues:
            return False, "⚠️ 质量检查警告:\n" + "\n".join(f"  {i}" for i in issues)
        else:
            return True, "✅ 质量检查通过"

    # ========== 辅助方法 ==========

    def _print_workflow_header(self, workflow: SkillBundle):
        """打印工作流头部信息"""
        print("\n" + "="*70)
        print(f"🚀 开始执行工作流: {workflow.name}")
        print("="*70)
        print(workflow.workflow_template)
        print("="*70 + "\n")

    def _print_workflow_summary(
        self,
        workflow: SkillBundle,
        steps: List[WorkflowStep],
        total_time: float
    ):
        """打印工作流总结"""
        print(f"\n{'='*70}")
        print(f"📊 工作流执行总结: {workflow.name}")
        print(f"{'='*70}")

        completed = sum(1 for s in steps if s.status == "completed")
        failed = sum(1 for s in steps if s.status == "failed")

        print(f"\n状态: {'✅ 成功' if failed == 0 else '❌ 失败'}")
        print(f"完成: {completed}/{len(steps)} 步骤")
        print(f"总耗时: {total_time:.2f}s")
        print(f"\n步骤明细:")

        for i, step in enumerate(steps):
            print(f"  {i+1}. {step}")
            if step.execution_time:
                print(f"     耗时: {step.execution_time:.2f}s")
            if step.error:
                print(f"     错误: {step.error}")

        print("="*70)

    def _format_params(self, params: Dict[str, Any]) -> str:
        """格式化参数显示（避免过长）"""
        formatted = {}
        for key, value in params.items():
            if isinstance(value, (list, tuple)) and len(value) > 5:
                formatted[key] = f"[...{len(value)} items...]"
            elif isinstance(value, dict):
                formatted[key] = f"{{...{len(value)} keys...}}"
            else:
                formatted[key] = value
        return str(formatted)

    def _generate_summary(
        self,
        workflow: SkillBundle,
        steps: List[WorkflowStep],
        status: str
    ) -> str:
        """生成工作流摘要"""
        completed = sum(1 for s in steps if s.status == "completed")

        if status == "completed":
            return (
                f"✅ 工作流 '{workflow.name}' 成功完成\n"
                f"已执行 {completed}/{len(steps)} 个步骤"
            )
        else:
            failed_step = next((s for s in steps if s.status == "failed"), None)
            return (
                f"❌ 工作流 '{workflow.name}' 执行失败\n"
                f"已完成 {completed}/{len(steps)} 个步骤\n"
                f"失败步骤: {failed_step.skill_name if failed_step else 'Unknown'}"
            )
```

---

### 5. 集成到 ReAct Agent

#### 5.1 扩展 State 以支持工作流

**文件**: `src/react_agent/state.py` (修改)

```python
@dataclass
class State(InputState):
    # ... 现有字段 ...

    # ========================================================================
    # Phase 9: 工作流支持
    # ========================================================================

    executed_tool_ids: List[str] = field(default_factory=list)
    """
    已执行工具ID历史记录

    用于工作流依赖检查。记录执行过的工具ID，按时间顺序。

    示例: ["velocity_model_builder", "seismic_forward_1d"]
    """

    workflow_context: Dict[str, Any] = field(default_factory=dict)
    """
    工作流上下文数据

    存储工作流步骤间传递的中间结果。

    结构: {tool_id: result}

    示例: {
        "velocity_model_builder": {"velocities": [2000, 3000, 4000], ...},
        "seismic_forward_1d": {"seismogram": np.array(...), ...}
    }
    """

    current_workflow: Optional[str] = field(default=None)
    """
    当前执行的工作流ID（如果有）

    示例: "seismic_forward_1d_workflow"
    """
```

#### 5.2 在 graph.py 中集成工作流引擎

**文件**: `src/react_agent/graph.py` (修改)

```python
# 新增导入
from react_agent.orchestration.workflow_engine import WorkflowEngine
from react_agent.skills_system.workflows import SEISMIC_FORWARD_1D_WORKFLOW
from react_agent.skills_system.integration import GLOBAL_SKILLS_REGISTRY

async def call_model(state: State, runtime: Runtime[Context]) -> Dict:
    # ... 现有代码 ...

    # 提取用户最新查询
    user_query = ""
    if state.messages:
        for msg in reversed(state.messages):
            if hasattr(msg, 'content') and isinstance(msg.content, str) and msg.content.strip():
                user_query = msg.content
                break

    # ========================================================================
    # Phase 9: 工作流意图识别
    # ========================================================================

    # 检查用户是否请求执行完整工作流
    workflow_keywords = [
        "完整正演流程",
        "一维正演工作流",
        "从头到尾",
        "全流程",
        "自动执行正演"
    ]

    is_workflow_request = any(kw in user_query for kw in workflow_keywords)

    if is_workflow_request:
        # 使用工作流引擎执行
        try:
            engine = WorkflowEngine(
                skill_registry=GLOBAL_SKILLS_REGISTRY,
                state=state
            )

            # 从用户查询中提取参数（简化版本）
            # 实际应该用 LLM 提取结构化参数
            initial_params = extract_workflow_params_from_query(user_query)

            # 执行工作流
            workflow_result = engine.execute_workflow(
                workflow=SEISMIC_FORWARD_1D_WORKFLOW,
                initial_params=initial_params,
                verbose=True  # 在日志中打印详细信息
            )

            # 更新状态
            state.current_workflow = SEISMIC_FORWARD_1D_WORKFLOW.id
            state.workflow_context = workflow_result["context"]
            state.executed_tool_ids.extend([s.skill_id for s in workflow_result["steps"] if s.status == "completed"])

            # 返回工作流结果
            return {
                "messages": [AIMessage(content=format_workflow_result(workflow_result))],
                "workflow_executed": True,
                "performance_metrics": {
                    "workflow_total_time": workflow_result["total_time"],
                    "workflow_steps": len(workflow_result["steps"])
                }
            }

        except Exception as e:
            return {
                "messages": [AIMessage(content=f"❌ 工作流执行失败: {str(e)}")],
                "workflow_executed": False
            }

    # ========================================================================
    # Phase 8: 原有的 LLM 工具选择逻辑
    # ========================================================================

    # ... 现有工具选择代码 ...

def extract_workflow_params_from_query(query: str) -> Dict[str, Any]:
    """从用户查询中提取工作流参数（简化版本）

    实际实现应该使用 LLM 的结构化输出提取参数。
    """
    # 示例实现：使用默认参数
    default_params = {
        "layer_velocities": [2000, 3000, 4000],
        "layer_thicknesses": [500, 800, 1000],
        "model_type": "constant",
        "source_frequency": 30.0,
        "receiver_offsets": [0, 100, 200, 500, 1000],
        "time_length": 2.0,
        "dt": 0.002
    }

    # TODO: 实现从查询中提取参数的逻辑
    # 可以使用 LLM 的结构化输出功能

    return default_params

def format_workflow_result(result: Dict[str, Any]) -> str:
    """格式化工作流执行结果为用户消息"""
    status_emoji = "✅" if result["status"] == "completed" else "❌"

    message = f"{status_emoji} 工作流 '{result['workflow_name']}' {result['status']}\n\n"
    message += f"总耗时: {result['total_time']:.2f}s\n\n"
    message += "步骤执行情况:\n"

    for i, step in enumerate(result["steps"]):
        message += f"{i+1}. {step}\n"
        if step.execution_time:
            message += f"   耗时: {step.execution_time:.2f}s\n"

    message += f"\n{result['summary']}"

    if result["final_result"]:
        message += "\n\n最终结果已生成，可使用可视化工具查看。"

    return message
```

---

## 📅 实施路线图

### Phase 9.1 (Week 1-2): P0 基础 + 第一个正演工具

**目标**: 建立 P0 参数验证和依赖检查能力，同时添加第一个规范正演工具

#### 任务清单

| 编号 | 任务 | 负责模块 | 工作量 | 验收标准 |
|-----|------|---------|--------|---------|
| 9.1.1 | 从 SimPEG 提取速度模型构建代码 | `external/simpeg/velocity_model.py` | 8h | 通过单元测试，生成3层模型 |
| 9.1.2 | 包装为 LangChain 工具 | `tools_seismic_forward.py` | 4h | 工具可被 Agent 调用 |
| 9.1.3 | 定义完整元数据 | `tool_metadatas.py` | 4h | 包含所有 P0 字段 |
| 9.1.4 | 实现 ParameterValidator | `parameter_validator.py` | 8h | 验证逻辑通过测试用例 |
| 9.1.5 | 扩展 DependencyChecker | `agent_integration.py` | 4h | 依赖检查功能完整 |
| 9.1.6 | 为现有7个工具添加元数据 | `tool_metadatas.py` | 4h | 补充 assumptions/limitations |
| 9.1.7 | 集成到 graph.py | `graph.py` | 4h | 工具调用前自动验证参数 |
| 9.1.8 | 编写测试用例 | `tests/test_parameter_validation.py` | 4h | 覆盖率 > 80% |

**总工作量**: 40小时 (~1周 * 2人)

**里程碑**:
- ✅ 第一个规范工具可用（velocity_model_builder）
- ✅ P0 参数验证器工作正常
- ✅ 参数错误能被提前检测并提示用户

---

### Phase 9.2 (Week 3-4): P0 完善 + 第二/三个正演工具

**目标**: 建立工具间依赖关系，实现2-3个正演工具的串联

#### 任务清单

| 编号 | 任务 | 负责模块 | 工作量 | 验收标准 |
|-----|------|---------|--------|---------|
| 9.2.1 | 从 SimPEG 提取一维正演代码 | `external/simpeg/forward_1d.py` | 12h | 通过正演测试 |
| 9.2.2 | 包装为 LangChain 工具 | `tools_seismic_forward.py` | 6h | 工具可调用 |
| 9.2.3 | 定义元数据（含依赖关系） | `tool_metadatas.py` | 4h | related_skills 正确 |
| 9.2.4 | 扩展 State 支持工作流 | `state.py` | 4h | 添加 executed_tool_ids 等字段 |
| 9.2.5 | 实现依赖自动检查 | `agent_integration.py` | 6h | 运行时验证依赖 |
| 9.2.6 | 添加可视化工具 | `tools_seismic_forward.py` | 6h | 可视化正演结果 |
| 9.2.7 | 实现工具间数据传递 | `graph.py` | 8h | 速度模型 → 正演结果 |
| 9.2.8 | 编写集成测试 | `tests/test_workflow_dependencies.py` | 6h | 依赖检查通过 |

**总工作量**: 52小时 (~1.3周 * 2人)

**里程碑**:
- ✅ 3个正演工具可串联使用
- ✅ 依赖关系自动检查
- ✅ 数据在工具间正确传递

---

### Phase 9.3 (Week 5-6): P1 工作流编排 + 质量控制

**目标**: 实现完整的地震正演工作流自动编排

#### 任务清单

| 编号 | 任务 | 负责模块 | 工作量 | 验收标准 |
|-----|------|---------|--------|---------|
| 9.3.1 | 创建 orchestration 模块 | `orchestration/` | 2h | 模块结构清晰 |
| 9.3.2 | 定义 WorkflowStep 模型 | `orchestration/models.py` | 2h | 数据模型完整 |
| 9.3.3 | 定义 SkillBundle | `workflows.py` | 4h | SEISMIC_FORWARD_1D_WORKFLOW |
| 9.3.4 | 实现 WorkflowEngine 核心 | `workflow_engine.py` | 16h | 执行逻辑完整 |
| 9.3.5 | 集成参数验证 | `workflow_engine.py` | 4h | 每步自动验证 |
| 9.3.6 | 集成成本估算 | `workflow_engine.py` | 4h | 显示预计耗时 |
| 9.3.7 | 实现质量控制 | `workflow_engine.py` | 8h | 基于 quality_metrics |
| 9.3.8 | 添加 QC 工具 | `tools_seismic_forward.py` | 8h | seismic_waveform_qc |
| 9.3.9 | 编写工作流测试 | `tests/test_workflow_engine.py` | 8h | 完整工作流通过 |

**总工作量**: 56小时 (~1.4周 * 2人)

**里程碑**:
- ✅ 工作流引擎可自动执行4步骤
- ✅ 质量检查自动进行
- ✅ 用户看到清晰的执行进度

---

### Phase 9.4 (Week 7-8): Agent集成 + 用户体验优化

**目标**: 将工作流编排无缝集成到 ReAct Agent，优化用户体验

#### 任务清单

| 编号 | 任务 | 负责模块 | 工作量 | 验收标准 |
|-----|------|---------|--------|---------|
| 9.4.1 | 工作流意图识别 | `graph.py` | 8h | LLM 识别工作流请求 |
| 9.4.2 | 参数提取逻辑 | `graph.py` | 8h | 从查询提取结构化参数 |
| 9.4.3 | 集成到 call_model | `graph.py` | 6h | 工作流自动执行 |
| 9.4.4 | 渐进式结果展示 | `cli_styles.py` | 8h | 步骤进度条 |
| 9.4.5 | 工作流可视化 | `workflow_visualizer.py` | 8h | 生成 DAG 图 |
| 9.4.6 | 错误恢复机制 | `workflow_engine.py` | 8h | 失败时回滚/重试 |
| 9.4.7 | 更新文档 | `docs/` | 6h | 工作流使用指南 |
| 9.4.8 | 端到端测试 | `tests/test_e2e_workflow.py` | 8h | 用户场景测试 |

**总工作量**: 60小时 (~1.5周 * 2人)

**里程碑**:
- ✅ 用户一句话启动完整工作流
- ✅ 执行过程清晰可见
- ✅ 错误时有明确提示和恢复建议

---

## 📊 验收标准与测试

### 单元测试

#### 参数验证器测试

```python
# tests/test_parameter_validation.py

def test_velocity_model_validation_positive_velocities():
    """测试速度值必须为正"""
    validator = ParameterValidator()
    skill = get_skill("velocity_model_builder")

    params = {"layer_velocities": [-100, 3000, 4000]}
    result = validator.validate(skill, params)

    assert not result.is_valid
    assert "速度值必须 > 0" in result.message

def test_seismic_forward_frequency_range():
    """测试震源频率范围"""
    validator = ParameterValidator()
    skill = get_skill("seismic_forward_1d")

    params = {"source_frequency": 150}  # 超出 5-100 Hz
    result = validator.validate(skill, params)

    assert not result.is_valid
    assert "震源频率" in result.message

def test_auto_fill_from_examples():
    """测试参数自动填充"""
    validator = ParameterValidator()
    skill = get_skill("seismic_forward_1d")

    params = {}  # 用户未提供任何参数
    result = validator.validate(skill, params)

    assert "source_frequency" in result.auto_filled
    assert result.auto_filled["source_frequency"] == 30.0  # 从示例中提取
```

#### 依赖检查器测试

```python
# tests/test_workflow_dependencies.py

def test_dependency_check_missing():
    """测试缺少依赖时的检查"""
    state = State(messages=[])
    registry = get_test_registry()

    # 尝试在没有速度模型的情况下执行正演
    deps_met, msg = DependencyChecker.check_workflow_dependencies(
        "seismic_forward_1d",
        state,
        registry
    )

    assert not deps_met
    assert "velocity_model_builder" in msg

def test_dependency_check_satisfied():
    """测试依赖满足时的检查"""
    state = State(
        messages=[],
        executed_tool_ids=["velocity_model_builder"]
    )
    registry = get_test_registry()

    deps_met, msg = DependencyChecker.check_workflow_dependencies(
        "seismic_forward_1d",
        state,
        registry
    )

    assert deps_met
    assert "依赖已满足" in msg
```

### 集成测试

#### 工作流引擎测试

```python
# tests/test_workflow_engine.py

def test_workflow_execution_success():
    """测试完整工作流执行成功"""
    engine = WorkflowEngine(get_test_registry())

    result = engine.execute_workflow(
        workflow=SEISMIC_FORWARD_1D_WORKFLOW,
        initial_params={
            "layer_velocities": [2000, 3000, 4000],
            "layer_thicknesses": [500, 800, 1000]
        },
        verbose=False
    )

    assert result["status"] == "completed"
    assert len(result["steps"]) == 4
    assert all(s.status == "completed" for s in result["steps"])
    assert result["final_result"] is not None

def test_workflow_execution_parameter_validation_failure():
    """测试参数验证失败时工作流停止"""
    engine = WorkflowEngine(get_test_registry())

    result = engine.execute_workflow(
        workflow=SEISMIC_FORWARD_1D_WORKFLOW,
        initial_params={
            "layer_velocities": [-100, 3000],  # 负速度
        },
        verbose=False
    )

    assert result["status"] == "failed"
    assert result["steps"][0].status == "failed"
    assert "速度值" in result["steps"][0].error
```

### 端到端测试

#### 用户场景测试

```python
# tests/test_e2e_workflow.py

async def test_user_workflow_request():
    """测试用户请求执行完整工作流"""
    agent = create_test_agent()

    user_message = "请帮我执行一维正演完整流程，三层模型，速度2000/3000/4000"

    response = await agent.ainvoke({
        "messages": [HumanMessage(content=user_message)]
    })

    assert "工作流" in response["messages"][-1].content
    assert "completed" in response["messages"][-1].content
    assert response.get("workflow_executed") == True
```

---

## 🎯 成功指标

### 定量指标

| 指标 | 目标值 | 测量方法 |
|-----|-------|---------|
| 参数验证准确率 | > 95% | 测试用例通过率 |
| 工作流执行成功率 | > 90% | 集成测试通过率 |
| 质量检查覆盖率 | 100% | 所有工具都有 quality_metrics |
| 代码测试覆盖率 | > 80% | pytest-cov |
| 用户参数错误减少 | > 50% | 对比 Phase 8 错误日志 |

### 定性指标

- ✅ 用户无需手动管理工具依赖顺序
- ✅ 参数错误能被提前发现并给出明确提示
- ✅ 工作流执行过程清晰可见（进度、耗时、质量）
- ✅ 新增规范工具时元数据定义规范完整

---

## 🔗 与 PROJECT_HANDOFF.md 的关联

本方案完美契合 PROJECT_HANDOFF.md 中的新战略：

### 对应关系

| PROJECT_HANDOFF.md 章节 | 本方案章节 | 关联点 |
|-------------------------|-----------|--------|
| 优先级2: 建设规范工具库 | 2.2 地震正演工作流案例设计 | 地震正演工具定义 |
| Phase 1: 地震正演规范库 | 实施路线图 Phase 9.1-9.4 | 速度模型、一维正演、可视化 |
| 工具质量标准 | 3. P0/P1 能力实现 | 参数验证、质量控制 |
| 从GitHub提取代码 | 9.1.1, 9.2.1 任务 | SimPEG 代码提取 |
| 文件组织结构 | 所有代码示例 | `tools_seismic_forward.py`, `external/` |

### 增强点

本方案在 PROJECT_HANDOFF.md 基础上增加了：

1. **完整的质量保障体系**（P0 参数验证、P1 质量控制）
2. **工作流自动编排能力**（SkillBundle + WorkflowEngine）
3. **智能依赖管理**（related_skills 依赖图）
4. **用户体验优化**（自动参数填充、成本估算、进度展示）

---

## 📝 附录

### A. 关键文件清单

#### 新建文件

```
v2/
├── src/react_agent/
│   ├── orchestration/                          # 新建：工作流编排模块
│   │   ├── __init__.py
│   │   ├── models.py                           # WorkflowStep 等模型
│   │   └── workflow_engine.py                  # 工作流引擎核心
│   ├── skills_system/
│   │   ├── parameter_validator.py              # 新建：参数验证器
│   │   └── workflows.py                        # 新建：工作流定义
│   └── external/                               # 新建：GitHub提取代码
│       └── simpeg/
│           ├── __init__.py
│           ├── velocity_model.py
│           └── forward_1d.py
├── tests/
│   ├── test_parameter_validation.py            # 新建：参数验证测试
│   ├── test_workflow_dependencies.py           # 新建：依赖检查测试
│   ├── test_workflow_engine.py                 # 新建：工作流引擎测试
│   └── test_e2e_workflow.py                    # 新建：端到端测试
└── docs/
    └── plan/
        └── PHASE9_SKILLS_SYSTEM_P0_P1_SEISMIC_FORWARD_INTEGRATION.md  # 本文档
```

#### 修改文件

```
v2/
├── src/react_agent/
│   ├── state.py                                # 添加工作流支持字段
│   ├── graph.py                                # 集成工作流引擎
│   ├── tools_seismic_forward.py                # 新建：规范工具定义
│   └── skills_system/
│       ├── tool_metadatas.py                   # 补充 P0/P1 字段
│       └── agent_integration.py                # 扩展依赖检查
```

### B. 参考资源

#### 开源项目

- SimPEG: https://github.com/simpeg/simpeg
- Fatiando a Terra: https://github.com/fatiando
- ObsPy: https://github.com/obspy/obspy
- Devito: https://github.com/devitocodes/devito

#### 技术文档

- LangGraph Workflows: https://langchain-ai.github.io/langgraph/
- Pydantic Validation: https://docs.pydantic.dev/latest/
- Structured Output: https://platform.openai.com/docs/guides/structured-outputs

### C. 风险与缓解措施

| 风险 | 影响 | 概率 | 缓解措施 |
|-----|------|------|---------|
| GitHub 代码质量不符合预期 | 高 | 中 | 提前评估代码质量，选择成熟项目 |
| 工作流引擎复杂度过高 | 中 | 低 | 从简单案例开始，渐进式增强 |
| 元数据维护成本高 | 中 | 中 | 建立模板和自动化工具 |
| 参数验证逻辑难以通用化 | 低 | 高 | 先针对具体工具实现，再抽象 |

---

## 📞 联系与协作

**负责人**: GeoWorld Team
**文档维护**: 随 Phase 9 实施进展持续更新
**版本控制**: Git + 语义化版本号

**下一步行动**:
1. Review 本方案，确认技术路线
2. 启动 Phase 9.1 (Week 1-2)
3. 设置项目管理看板跟踪进度

---

**文档结束**
