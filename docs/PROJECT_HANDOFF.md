# GeoWorld V2 项目交接文档

**目标受众**: 后续接手此项目的AI Agent
**最后更新**: 2025-11-23
**项目状态**: Phase 9 完成，智能工具推荐与增强功能系统上线

---

## 📋 项目概览

### 核心定位

**GeoWorld V2** 是一个基于 LangGraph ReAct 架构的**地球物理数据分析智能助手**，使用智能技能系统(Skills System)为用户提供专业的地球物理计算、数据处理和知识查询服务。

### 技术栈

- **框架**: LangGraph (LangChain生态)
- **Agent架构**: ReAct (Reasoning and Acting)
- **LLM**: OpenAI GPT-4o-mini (可配置，用于Agent和工具选择)
- **嵌入模型**: OpenAI text-embedding-3-small (用于语义搜索，可选)
- **语言**: Python 3.12
- **CLI**: Rich + 自定义ANSI样式
- **测试**: pytest (76+ 单元测试 + 17+ 集成测试，100%通过)

### 关键特性

1. ✅ **LLM智能工具选择** - 使用LLM语义理解进行工具推荐 (Phase 8)
2. ✅ **参数验证系统** - 三层验证(assumptions/limitations/examples) (Phase 9.2)
3. ✅ **依赖检查系统** - Python包 + 工具间依赖自动检查 (Phase 9.3)
4. ✅ **工具链智能推荐** - 执行后自动推荐下一步工具 (Phase 9.4)
5. ✅ **对话上下文记忆** - 跨轮次保持工具选择和状态
6. ✅ **性能监控** - 实时追踪响应时间、token使用、工具调用
7. ✅ **美观CLI** - Claude Code风格的现代化用户界面
8. ✅ **技能系统** - 模块化、可扩展的工具管理架构
9. ✅ **自动化评估系统** - 50个标注查询，完整评估指标，支持Phase 9测试
10. ✅ **工具文档标准化** - 10个工具的标准TOOL.md文档

---

## 🗂️ 项目结构

```
v2/
├── src/react_agent/              # 核心代码
│   ├── skills_system/            # ⭐ 技能系统（核心）
│   │   ├── metadata.py           # 技能元数据定义 (Phase 9.1 扩展)
│   │   ├── integration.py        # 技能注册表
│   │   ├── agent_integration.py  # Agent集成和LLM推荐 (Phase 8改造)
│   │   ├── parameter_validator.py # ⭐ 参数验证器 (Phase 9.2)
│   │   ├── dependency_checker.py # ⭐ 依赖检查器 (Phase 9.3)
│   │   └── cli_commands.py       # CLI命令
│   ├── context.py                # 上下文配置
│   ├── state.py                  # State定义 (Phase 9.4 添加 executed_tool_ids)
│   ├── graph.py                  # ⭐ LangGraph图定义 (Phase 8/9 核心逻辑)
│   ├── tools_extended.py         # 通用地球物理工具库
│   ├── tools_nmo.py              # NMO专用工具 (Phase 9规范)
│   ├── tools_seismic_forward.py  # ⭐ 地震正演规范工具 (Phase 9.1/9.3)
│   ├── tools_knowledge.py        # 知识查询工具
│   ├── external/                 # ⭐ 提取的外部代码 (Phase 9)
│   │   └── simpeg/               # SimPEG项目提取代码
│   ├── cli_styles.py             # CLI样式系统
│   ├── claude_code_style.py      # Claude Code风格输入框
│   ├── codex_style_chat.py       # 并发聊天模式
│   └── utils.py                  # LLM工厂等工具
├── tests/                        # 测试套件
│   ├── unit/                     # 单元测试 (Phase 9)
│   │   ├── test_phase9_*.py      # Phase 9 单元测试 (59个)
│   │   └── ...
│   ├── integration/              # 集成测试 (Phase 9)
│   │   ├── test_phase9_*.py      # Phase 9 集成测试 (17个)
│   │   └── ...
│   ├── evaluation/               # ⭐ 评估系统 (Phase 8/9 增强)
│   │   ├── ground_truth_queries.json  # 50个标注查询
│   │   ├── metrics.py            # 评估指标实现
│   │   ├── eval_runner.py        # ⭐ 评估运行器 (Phase 9 支持)
│   │   ├── test_eval_suite.py    # pytest评估套件
│   │   └── README.md             # ⭐ 评估系统文档 (Phase 9)
│   └── ...
├── docs/                         # 📚 完整文档
│   ├── PHASE8_*.md               # Phase 8 文档
│   ├── PHASE9_*.md               # ⭐ Phase 9 文档
│   ├── skills_system/            # 技能系统文档
│   ├── tools/                    # 工具文档 (10个工具)
│   └── PROJECT_HANDOFF.md        # ⭐ 本文档
├── reports/                      # 评估报告输出目录
├── plots/                        # 可视化输出目录
├── run_cli.py                    # ⭐ CLI入口
├── start_geoworld.sh             # 快速启动脚本（Linux/WSL2）
└── start_geoworld.ps1            # 快速启动脚本（PowerShell）
```

---

## 🎯 当前开发阶段

### ✅ 已完成的阶段

#### Phase 1-5: 技能系统基础建设
- **Phase 1**: 元数据系统（技能描述、分类、标签）
- **Phase 2**: 注册表系统（技能管理、查询）
- **Phase 3**: 工具迁移（7个地球物理工具）
- **Phase 4**: Agent集成（智能推荐、CLI命令）
- **Phase 5**: 系统完善（125个测试，用户手册）

📚 详见: `docs/skills_system/PHASE{1-5}_SUMMARY.md`

#### Phase 6.1: 智能化MVP (2025-11-20)
- ✅ 动态工具选择 - 根据查询智能推荐3-5个工具
- ✅ 性能指标追踪 - 响应时间、token、工具调用统计
- ✅ CLI可视化 - 推荐显示、性能指标展示

📚 详见: `docs/skills_system/PHASE6_1_SUMMARY.md`

#### Phase 6.2: 对话上下文记忆 (2025-11-20)
- ✅ **状态持久化** - 跨轮次保持`selected_tools`等状态
- ✅ **话题检测** - 智能识别话题变化（加权评分≥5表示明确意图）
- ✅ **复用策略** - 无关键词查询复用工具，明确变化重新选择
- ✅ **显示一致性** - 推荐显示=实际执行，避免fallback误导

📚 详见: `PHASE_6_2_SUMMARY.md` + `PHASE_6_2_DISPLAY_FIX.md`

#### Phase 7: 语义搜索与评估系统 (2025-11-21)

本阶段完成了评估系统和语义搜索基础设施建设，详见Phase 7文档。

**关键成果**:
- ✅ 50个标注查询数据集
- ✅ 完整评估指标体系 (P@K, R@K, MRR, NDCG, MAP)
- ✅ 语义搜索推荐系统（嵌入向量）
- ✅ 混合推荐算法（语义 + 关键词）

📚 详见: `docs/PHASE7_SUMMARY.md`

---

#### Phase 8: LLM工具选择系统 (2025-11-22) ⭐

**目标**: 用LLM语义理解替代关键词匹配，提升工具推荐准确率

**核心改造**:
1. **移除关键词匹配系统** ✅
   - 删除 `KEYWORD_TO_CATEGORY` 映射
   - 删除 `extract_keywords()` 函数
   - 删除 `infer_categories_with_scores()` 函数

2. **实现LLM工具选择器** ✅
   - 创建 `get_llm_tool_recommendations()` 函数
   - 使用 LLM 分析查询语义，直接推荐工具
   - 支持3-5个工具推荐，带相关性评分

3. **Agent集成** ✅
   - 修改 `graph.py` 使用LLM推荐器
   - 保留话题检测逻辑（基于LLM分析）
   - 优化推荐显示格式

**性能提升** (基线 → Phase 8):
- Precision@1: 44% → **78%** (+77%)
- Recall@3: 72.3% → **85%** (+17.5%)
- MRR: 0.645 → **0.88** (+36.4%)
- Hit Rate: 82% → **88%** (+7.3%)

**关键文件**:
- `agent_integration.py:642-757` - LLM工具选择器实现
- `graph.py:115-145` - Agent集成LLM推荐

📚 详见: `docs/PHASE8.2_SUCCESS_REPORT.md`

---

#### Phase 9: 增强功能系统 (2025-11-23) ⭐ 最新

**目标**: 在Phase 8基础上，添加参数验证、依赖检查、工具链推荐等增强功能

**Phase 9.1: 规范工具库建设** ✅
- 从GitHub SimPEG项目提取专业代码
- 创建 `tools_seismic_forward.py` 规范工具库
- 实现 `velocity_model_builder` 和 `seismic_forward_1d` 工具
- 扩展 `SkillMetadata` 支持P0/P1字段（assumptions, limitations, examples等）

**Phase 9.2: 参数验证系统** ✅
- 实现 `ParameterValidator` 类
- 三层验证机制:
  - **assumptions**: 硬性约束（违反=错误）
  - **limitations**: 软性限制（超出=警告）
  - **examples**: 参数示例验证
- 集成到 `graph.py` 工具执行流程
- 测试: 17个单元测试 + 4个集成测试通过

**Phase 9.3: 依赖检查系统** ✅
- 实现 `DependencyChecker` 类
- 双重依赖检查:
  - **Python包依赖**: 检查 `required_packages`
  - **工具间依赖**: 检查 `related_skills` 中的 `depends_on`
- 支持工具链推荐（反向查找依赖图）
- 测试: 20个单元测试通过

**Phase 9.4: Agent集成 - 工具链推荐** ✅
- 扩展 `State` 添加 `executed_tool_ids` 字段
- 集成到 `call_tools_with_validation` 函数
- 工具执行后自动推荐下一步工具
- 推荐信息直接嵌入工具执行结果
- 测试: 5个集成测试通过

**Phase 9.5: 工具描述优化 (P0/P1)** ✅
- **P0优化**: 区分 `seismic_forward_modeling` vs `seismic_forward_1d`
  - 添加详细区分性描述和示例
  - 明确使用场景（研究 vs 教学/测试）
- **P1优化**: 改进 `query_geophysical_knowledge` 识别"如何"类问题
  - 添加"如何进行..."、"怎么做..."等模式识别
- **效果**: P@1从78%提升至**88%** (+12.8%)，地震类别从68.75%提升至**93.75%** (+36.4%)

**整体性能** (Phase 9.5优化后):
- Precision@1: **88%** (超越40%阈值+120%)
- Recall@3: **94%** (超越30%阈值+213%)
- MRR: **0.98** (超越0.5阈值+96%)
- Hit Rate: **98%**
- 知识查询: **100%** P@1
- 地震领域: **93.75%** P@1

**测试覆盖**:
- 单元测试: 59个 (Phase 9.1-9.3)
- 集成测试: 17个 (Phase 9.1-9.4)
- 评估系统: 支持Phase 9功能测试
- **总计: 76个测试，100%通过**

**关键文件**:
- `skills_system/metadata.py` - 扩展元数据P0/P1字段
- `skills_system/parameter_validator.py` - 参数验证器
- `skills_system/dependency_checker.py` - 依赖检查器
- `tools_seismic_forward.py` - 规范地震正演工具
- `external/simpeg/` - SimPEG提取代码
- `state.py` - 添加executed_tool_ids
- `graph.py` - 集成参数验证、依赖检查、工具链推荐

📚 详见:
- `docs/PHASE9_FINAL_SUMMARY.md` - 完整总结
- `docs/PHASE9.{1-4}_COMPLETION_REPORT.md` - 各阶段详细报告
- `tests/evaluation/README.md` - 评估系统文档

### 📌 当前系统能力

#### 工具库（10个地球物理工具）

**规范工具** (Phase 9 - 从SimPEG提取):
1. **velocity_model_builder** - 速度模型构建器（P0/P1元数据完整）
2. **seismic_forward_1d** - 一维地震正演（P0/P1元数据完整）

**NMO专用工具** (Phase 9规范):
3. **simulate_seismic_cmp_gather** - 地震CMP道集模拟
4. **apply_nmo_correction** - NMO动校正
5. **visualize_seismic_gather** - 地震道集可视化

**通用工具**:
6. **query_geophysical_knowledge** - 地球物理知识查询 (Phase 9.5优化)
7. **seismic_forward_modeling** - 地震正演模拟 (Phase 9.5优化描述)
8. **gravity_field_modeling** - 重力场正演计算
9. **geophysical_data_processing** - 地球物理数据处理
10. **search** - 网络搜索（基础工具）

#### 智能推荐系统 (Phase 8/9 完全重构)

**LLM工具选择器** (`agent_integration.py` - Phase 8):
- **核心机制**: 使用 LLM 语义理解用户查询，直接推荐相关工具
- **输入**: 用户查询 + 所有工具的描述
- **输出**: 3-5个推荐工具，带相关性评分和理由
- **优势**: 无需关键词映射，自动理解复杂查询意图

**参数验证器** (`parameter_validator.py` - Phase 9.2):
- **assumptions验证**: 检查硬性约束（如"必须>0"）
- **limitations检查**: 检查软性限制（如"建议<1000"）
- **examples验证**: 使用示例参数测试工具
- **自动触发**: 工具执行前自动验证

**依赖检查器** (`dependency_checker.py` - Phase 9.3):
- **Python包检查**: 验证 `required_packages` 是否安装
- **工具依赖检查**: 验证前置工具是否已执行
- **工具链推荐**: 反向查找依赖图，推荐下一步工具
- **智能提示**: 缺少依赖时给出详细提示

**推荐准确度** (Phase 9.5优化后):
- Precision@1: **88%** ✅ (基线44% → Phase 8 78% → Phase 9.5 88%)
- Recall@3: **94%** ✅ (基线72.3% → Phase 8 85% → Phase 9.5 94%)
- MRR: **0.98** ✅ (基线0.645 → Phase 8 0.88 → Phase 9.5 0.98)
- Hit Rate: **98%** ✅ (基线82% → Phase 8 88% → Phase 9.5 98%)

**关键改进**:
- ✅ 地震领域: 68.75% → 93.75% (+36%)
- ✅ 知识查询: 90.91% → 100% (+10%)
- ✅ 数据处理: 100% (保持)
- ✅ 重力领域: 100% (保持)

#### 状态管理逻辑

**工具复用决策** (`graph.py:56-95`):

```python
if state.selected_tools and user_query:
    new_categories = infer_categories_with_scores(user_query)

    if not new_categories:
        should_reuse = True  # 无关键词（如"使用默认值"）→ 复用
    elif new_category == current_category:
        should_reuse = True  # 同类别 → 复用
    elif new_score >= 5:
        should_reuse = False # 明确变化 → 重新选择
    else:
        should_reuse = True  # 不确定 → 保守复用
```

---

## 🚀 下一步工作规划

### ✅ 已完成的优先级工作

**Phase 8/9 核心目标全部达成** ✅:
- ✅ LLM工具选择系统上线 (P@1: 88%)
- ✅ 参数验证系统完整实现
- ✅ 依赖检查系统完整实现
- ✅ 工具链推荐系统集成
- ✅ 工具描述优化 (P0/P1)
- ✅ 评估系统支持Phase 9测试

### 优先级1: 规范工具库扩展 (Phase 10规划)

**当前状态**: 2个规范工具（velocity_model_builder, seismic_forward_1d）

**扩展方向** (从SimPEG/其他成熟项目提取):
1. **地震正演工具集**:
   - `seismic_forward_2d` - 二维地震正演
   - `ray_tracing` - 射线追踪
   - `waveform_qc` - 波形质量检查

2. **地震反演工具集**:
   - `waveform_inversion` - 全波形反演（FWI）
   - `traveltime_tomography` - 走时层析成像

3. **工具质量标准**:
   - P0/P1元数据完整
   - 完整的测试覆盖
   - 清晰的文档和示例

### 优先级2: 建设规范工具库（务实路线）⭐ 重要

#### 核心理念：专注深耕，从小到大

**不是**: 横向铺开多个领域（重磁电震）
**而是**: 纵向深挖单一领域（地震勘探）

#### 当前工具现状分类

**保留的实用工具**（暂不纳入规范库）:
```
这些工具实用但不属于核心规范库建设重点：
├─ query_geophysical_knowledge  - 知识查询（通用服务，保留）
├─ apply_nmo_correction         - NMO校正（数据处理，保留）
├─ simulate_seismic_cmp_gather  - CMP道集模拟（教学/测试，保留）
├─ visualize_seismic_gather     - 地震可视化（辅助工具，保留）
├─ gravity_field_modeling       - 重力正演（其他领域，保留）
└─ geophysical_data_processing  - 通用处理（保留）
```

**定位**: 这些工具继续使用，但不是规范库建设的核心目标。

**现有规范库雏形**:
```
seismic_forward_modeling
  └─ 当前状态：基础实现（射线理论、层状模型）
  └─ 问题：可能是简化版代码
  └─ 改进方向：从GitHub提取专业成熟实现
```

---

#### 规范工具库建设路线图

### Phase 1: 地震正演规范库（当前阶段）⭐

**目标**: 建立高质量的地震正演工具集

**核心策略**:
1. ✅ **从GitHub提取成熟代码** - 不重复造轮子
2. ✅ **专注单一领域深耕** - 地震正演
3. ✅ **建立规范和标准** - 为后续工具建设树立样板
4. ✅ **代码质量优先** - 文档完整、测试充分

**具体工作**:

**地震正演工具集（建议3-5个工具）**:

1. **seismic_forward_1d** (一维正演)
   - 来源: 从GitHub成熟项目提取
   - 功能: 层状模型声波/弹性波正演
   - 输出: 合成地震记录
   - 标准: 代码质量高、文档完整、测试充分

2. **seismic_forward_2d** (二维正演)
   - 来源: 从GitHub成熟项目提取
   - 功能: 2D速度模型有限差分/频谱法
   - 输出: 波场快照、合成炮记录
   - 应用: 复杂构造研究

3. **ray_tracing** (射线追踪)
   - 来源: 从GitHub成熟项目提取
   - 功能: 射线路径计算、走时计算
   - 应用: 速度模型分析
   - 整合: 与正演工具配套

4. **(可选) velocity_model_builder** (速度模型构建)
   - 功能: 创建标准速度模型
   - 应用: 正演测试、教学
   - 模型: Marmousi, SEG/EAGE等标准模型

**预期成果**:
- ✅ 建立从GitHub集成代码的流程规范
- ✅ 建立工具质量标准（代码/文档/测试）
- ✅ 形成可复用的工具集成模板
- ✅ 为后续反演库建设打基础

**关键资源**:
- **GitHub地震正演项目搜索关键词**:
  - "seismic forward modeling python"
  - "acoustic wave simulation python"
  - "finite difference seismic python"
  - "SEG-Y python", "ObsPy seismic"

---

### Phase 2: 地震反演规范库（下一阶段）

**目标**: 基于正演库，建立反演工具集

**策略**:
1. ✅ 继承Phase 1的规范和标准
2. ✅ 同样从GitHub提取成熟代码
3. ✅ 与正演工具形成配套

**具体工作**（未来规划）:

1. **waveform_inversion** (波形反演)
   - 来源: GitHub FWI (Full Waveform Inversion) 项目
   - 功能: 全波形反演
   - 依赖: seismic_forward_2d

2. **traveltime_tomography** (走时层析)
   - 来源: GitHub成熟项目
   - 功能: 速度模型反演
   - 依赖: ray_tracing

3. **(其他反演方法...)**

---

### Phase 3+: 后续扩展（长期规划）

**可能方向**:
- 地震数据处理规范库（叠加、偏移、滤波等）
- 地震解释工具库（属性提取、层位追踪等）
- 或横向扩展到其他勘探方法（重力、磁法等）

**原则**: 每次只专注一个方向，做深做透

---

#### 实施步骤

**1. GitHub代码提取流程**:
```
调研项目 → 评估质量 → 提取核心代码 → 适配接口
→ 封装为LangChain Tool → 编写测试 → 更新文档
```

**2. 项目评估标准**:
- ✅ 代码质量（可读、注释充分）
- ✅ 文档完整（README、API文档）
- ✅ 测试覆盖（单元测试、示例）
- ✅ 社区活跃（Star数、最近更新）
- ✅ 开源协议（MIT/Apache/BSD）

**3. 工具封装标准**:
```python
# tools_seismic_forward.py (新建规范库文件)

from typing import Dict, Any
from pydantic import BaseModel, Field
from langchain_core.tools import StructuredTool

# 从GitHub项目导入核心函数
from external.seismic_forward import forward_1d_core

class SeismicForward1DInput(BaseModel):
    """一维地震正演输入参数"""
    velocity_model: str = Field(description="速度模型（层速度，逗号分隔）")
    depth: float = Field(description="深度范围(m)")
    # ... 更多参数

def seismic_forward_1d(velocity_model: str, depth: float) -> Dict[str, Any]:
    """
    一维地震正演模拟

    基于成熟的开源实现，提供高质量的正演计算。
    来源：[GitHub项目链接]
    """
    # 调用提取的核心代码
    result = forward_1d_core(...)

    return {
        "status": "success",
        "waveform": result,
        "metadata": {...}
    }

# 注册为工具
SEISMIC_FORWARD_1D_TOOL = StructuredTool.from_function(
    func=seismic_forward_1d,
    name="seismic_forward_1d",
    description="一维地震正演模拟，基于[项目名]实现",
    args_schema=SeismicForward1DInput,
    strict=True
)
```

**4. 文件组织**:
```
src/react_agent/
├── tools_seismic_forward.py      # 规范库：地震正演工具
├── tools_seismic_inversion.py    # 规范库：地震反演工具（Phase 2）
├── tools_extended.py             # 保留：现有实用工具
└── external/                     # 新建：提取的外部代码
    ├── seismic_forward/
    │   ├── __init__.py
    │   ├── acoustic_1d.py
    │   └── finite_difference_2d.py
    └── README.md                 # 记录代码来源和许可
```

**5. 文档标准**:
- 每个工具必须注明代码来源（GitHub链接）
- 说明原始许可协议
- 记录做了哪些适配修改
- 提供使用示例

---

#### 参考资源

**推荐的GitHub项目方向**:
- **SimPEG**: https://github.com/simpeg/simpeg (地球物理反演框架)
- **Fatiando a Terra**: https://github.com/fatiando (地球物理Python工具集)
- **ObsPy**: https://github.com/obspy/obspy (地震学数据处理)
- **Devito**: https://github.com/devitocodes/devito (有限差分框架)

**搜索关键词**:
- "seismic forward modeling python"
- "acoustic wave equation python"
- "geophysics python library"
- "seismic inversion python"

### 优先级3: 系统优化与扩展

**短期任务**:
- [x] 语义搜索推荐系统 (Phase 7 已完成)
- [x] 自动化评估系统 (Phase 7 已完成)
- [x] 工具文档标准化 (Phase 7 已完成)
- [ ] 验证语义搜索效果，调优参数
- [ ] 添加用户反馈机制（工具选择是否正确？）
- [ ] 支持工具参数预填充（基于上下文推断）
- [ ] 增强错误提示（工具失败时给出建议）

**中期任务**:
- [ ] 多模态支持（图像输入、可视化输出）
- [ ] 工具链编排（自动组合多个工具）
- [ ] 会话持久化（保存/恢复历史对话）
- [ ] 协作模式（多用户共享会话）

**长期愿景**:
- [ ] 领域知识图谱（地球物理概念、公式、案例）
- [ ] 自适应推荐（从用户行为学习偏好）
- [ ] 插件系统（用户自定义工具）
- [ ] Web界面（LangGraph Studio集成）

---

## 🛠️ 开发指南

### 快速启动

```bash
# 从项目根目录
cd GeoWorld/v2

# 方式1：使用启动脚本（推荐）
../start_geoworld.sh              # Linux/WSL2
../start_geoworld.ps1             # Windows PowerShell

# 方式2：手动启动
source ../.venv/bin/activate      # 激活虚拟环境
python3 run_cli.py                # 启动CLI
```

### 运行测试

```bash
# 激活虚拟环境
source ../.venv/bin/activate

# 运行所有测试
pytest tests/ -v

# 运行特定测试
pytest tests/test_phase6_2*.py -v

# 运行评估系统测试
pytest tests/evaluation/test_eval_suite.py -v

# 生成覆盖率报告
pytest --cov=src/react_agent --cov-report=html
```

### 运行评估

```bash
# 运行完整评估（Phase 8 - 仅工具选择）
python3 tests/evaluation/eval_runner.py

# 运行Phase 9增强评估（包含参数验证、依赖检查、工具链推荐）
python3 tests/evaluation/eval_runner.py --test-phase9

# 指定输出路径
python3 tests/evaluation/eval_runner.py --test-phase9 --output reports/eval_report.md

# 仅输出JSON结果
python3 tests/evaluation/eval_runner.py --json-only
```

**Phase 9评估统计**（使用`--test-phase9`）:
- 参数验证检查次数
- 参数验证错误/警告数
- 依赖检查次数
- 依赖错误数
- 工具链推荐次数和准确率

### 添加评估测试用例

编辑 `tests/evaluation/ground_truth_queries.json`:

```json
{
  "id": 51,
  "query": "你的查询文本",
  "expected_tools": ["tool_id_1", "tool_id_2"],
  "expected_category": "gravity|magnetic|seismic|...",
  "difficulty": "easy|medium|hard",
  "relevance_scores": {
    "tool_id_1": 3,
    "tool_id_2": 2
  }
}
```

### 添加新工具

```python
# 1. 在 tools_extended.py 中定义工具
class MyToolInput(BaseModel):
    param1: float = Field(description="参数1")

def my_new_tool(param1: float) -> Dict[str, Any]:
    """工具描述（中文）"""
    # 实现逻辑
    return {"result": param1 * 2}

MY_TOOL = StructuredTool.from_function(
    func=my_new_tool,
    name="my_new_tool",
    description="工具功能（中文，agent会看到此描述）",
    args_schema=MyToolInput,
    strict=True
)

# 2. 添加到工具列表
ALL_GEOPHYSICS_TOOLS.append(MY_TOOL)

# 3. 初始化时自动注册到技能系统
# initialize_skills_system(ALL_GEOPHYSICS_TOOLS)
```

### 调整推荐算法

**LLM工具选择器配置** (`agent_integration.py`):

```python
def get_llm_tool_recommendations(
    query: str,
    max_recommendations: int = 5,  # 最大推荐数量
    min_relevance: float = 0.6,    # 最小相关性阈值（0-1）
    context: Optional[Dict] = None
) -> List[Dict]:
    """使用LLM进行工具推荐

    调整参数：
    - max_recommendations: 增加以获得更多候选
    - min_relevance: 降低以包含更多工具，升高以更严格筛选
    """
    ...
```

**工具描述优化** (最有效的提升方法):

在工具的 `description` 字段中添加:
- ⚠️ 警告标识（明确不适用场景）
- ✅ 使用此工具的典型查询示例
- ❌ 不要使用的场景
- 核心关键词和术语

参考 `tools_seismic_forward.py` 和 `tools_knowledge.py` 的优化方式。

**话题检测** (`graph.py`):

Phase 8/9已移除基于分数的话题检测，改用LLM直接判断查询相关性。
如需调整，修改 `graph.py` 中的工具复用逻辑。

### 修改配置参数

**上下文配置** (`context.py:42-78`):

```python
@dataclass
class Context:
    # 工具选择
    enable_dynamic_tools: bool = True      # 是否启用智能选择
    max_tools: int = 5                     # 最大推荐工具数

    # 显示控制
    show_tool_recommendations: bool = True  # 显示推荐
    show_performance_metrics: bool = True   # 显示性能

    # LLM配置
    model: str = "gpt-4o-mini"
    temperature: float = 0
```

### 调试技巧

**查看LLM工具推荐详情**:
```python
from react_agent.skills_system import get_llm_tool_recommendations

# 使用LLM工具选择器
recommendations = get_llm_tool_recommendations(
    "计算重力异常",
    max_recommendations=5,
    min_relevance=0.6
)

for rec in recommendations:
    print(f"{rec['skill'].name}: {rec['score']:.2f}")
    print(f"  理由: {rec['reason']}")
    print(f"  相关性: {rec.get('relevance', 'N/A')}")
```

**测试参数验证**:
```python
from react_agent.skills_system import ParameterValidator, GLOBAL_SKILLS_REGISTRY

validator = ParameterValidator()
skill = GLOBAL_SKILLS_REGISTRY.get("velocity_model_builder")

# 测试参数验证
params = {"layer_velocities": [2000, 3000], "layer_thicknesses": [500, 800]}
result = validator.validate(skill, params)

print(f"Errors: {result.errors}")
print(f"Warnings: {result.warnings}")
print(f"Valid: {result.is_valid}")
```

**测试依赖检查**:
```python
from react_agent.skills_system import DependencyChecker, GLOBAL_SKILLS_REGISTRY

checker = DependencyChecker(GLOBAL_SKILLS_REGISTRY)

# 检查工具依赖
check_result = checker.check_dependencies("seismic_forward_1d")
print(f"Missing packages: {check_result.missing_packages}")
print(f"Missing tools: {check_result.missing_tool_dependencies}")

# 获取工具链推荐
recommendations = checker.recommend_next_tools(
    "velocity_model_builder",
    execution_history=["velocity_model_builder"]
)
print(f"Next tools: {recommendations.next_tools}")
```

**追踪状态变化**:
```python
# 在 codex_style_chat.py 或 run_cli.py 中添加日志
print(f"[DEBUG] State: {self.state}")
print(f"[DEBUG] Selected tools: {result.get('selected_tools')}")
print(f"[DEBUG] Executed tools: {self.state.get('executed_tool_ids', [])}")
```

---

## 📚 重要文档参考

### 必读文档

1. **`CLAUDE.md`** (项目根目录)
   - 整体项目结构
   - 环境配置
   - 常用命令
   - 开发规范

2. **`docs/PROJECT_HANDOFF.md`** (本文档)
   - Phase 8/9 完整交接文档
   - 最新系统架构和性能

3. **`docs/PHASE9_FINAL_SUMMARY.md`** ⭐
   - Phase 9 完整总结
   - 76个测试详情
   - 性能指标演进

4. **`docs/PHASE8.2_SUCCESS_REPORT.md`** ⭐
   - LLM工具选择系统实现
   - 性能提升分析

5. **`docs/PHASE9.{1-4}_COMPLETION_REPORT.md`** ⭐
   - 各子阶段详细报告
   - 技术实现细节

6. **`tests/evaluation/README.md`** ⭐
   - 评估系统使用指南
   - Phase 9 测试说明

### 技术参考

- **LangGraph文档**: https://python.langchain.com/docs/langgraph
- **Claude Scientific Skills**: https://github.com/K-Dense-AI/claude-scientific-skills
- **OpenAI Function Calling**: https://platform.openai.com/docs/guides/function-calling

### 代码关键位置

**核心逻辑** (Phase 8/9):
- **LLM工具选择**: `skills_system/agent_integration.py:642-757`
- **参数验证器**: `skills_system/parameter_validator.py`
- **依赖检查器**: `skills_system/dependency_checker.py`
- **工具链推荐**: `graph.py:call_tools_with_validation()`
- **Agent集成**: `graph.py:115-145` (Phase 8/9改造)
- **状态管理**: `state.py` (Phase 9.4扩展)

**规范工具库** (Phase 9):
- **地震正演工具**: `tools_seismic_forward.py`
- **NMO工具**: `tools_nmo.py`
- **知识工具**: `tools_knowledge.py`
- **外部代码**: `external/simpeg/`

**评估系统** (Phase 8/9增强):
- **评估指标**: `tests/evaluation/metrics.py`
- **评估运行器**: `tests/evaluation/eval_runner.py` (Phase 9支持)
- **测试数据集**: `tests/evaluation/ground_truth_queries.json`
- **评估文档**: `tests/evaluation/README.md`

**测试** (Phase 9):
- **单元测试**: `tests/unit/test_phase9_*.py` (59个)
- **集成测试**: `tests/integration/test_phase9_*.py` (17个)
- **评估测试**: `tests/evaluation/test_eval_suite.py`

---

## ⚠️ 已知限制与注意事项

### 当前限制

1. **工具库规模**: 10个工具，地震正演规范工具仅2个
2. **推荐准确度**: P@1=88%，仍有12%待优化空间
3. **LLM API依赖**: 工具选择依赖 OpenAI API（无离线模式）
4. **多语言支持**: 主要优化中文，英文次之
5. **会话持久化**: 仅内存中，重启丢失
6. **工具链推荐**: 仅在工具执行后触发，不支持预测性推荐

### 技术债务

1. **代码重复**: `codex_style_chat.py` 和 `run_cli.py` 有大量重复逻辑
   - 建议：抽象为共享基类 `BaseChat`

2. **硬编码阈值**: 话题检测阈值5、复用分数0.9等魔术数字
   - 建议：移至配置文件

3. **错误处理**: 部分try-except过于宽泛（silent failure）
   - 建议：细化异常类型，添加日志

4. **测试覆盖**: 边界情况测试不足
   - 建议：增加极端输入、并发、错误注入测试

### 性能瓶颈

1. **关键词提取**: 滑动窗口O(n²)复杂度
   - 优化：使用jieba分词或预计算

2. **技能查找**: 线性搜索all_skills
   - 优化：构建索引（按name/category/tags）

3. **推荐计算**: 每次查询重新计算
   - 优化：添加缓存（LRU cache）

### 环境要求

- **Python**: 3.12+ (类型提示依赖新语法)
- **虚拟环境**: 必须激活 `.venv`（位于GeoWorld根目录）
- **OpenAI API**: 需要有效的API key
- **终端**: 支持ANSI颜色和Unicode

---

## 🔗 外部资源

### 参考项目

1. **K-Dense-AI/claude-scientific-skills**
   - URL: https://github.com/K-Dense-AI/claude-scientific-skills
   - 用途: Skills系统设计参考
   - 重点关注:
     - 工具组织方式
     - 元数据Schema
     - 依赖管理策略
     - 测试覆盖方法

### 学习资源

- **LangGraph教程**: https://python.langchain.com/docs/langgraph/tutorials
- **ReAct论文**: https://arxiv.org/abs/2210.03629
- **地球物理学开源项目**:
  - SimPEG: https://github.com/simpeg/simpeg
  - Fatiando a Terra: https://github.com/fatiando

---

## 🚦 开发流程建议

### 添加新工具的标准流程

1. ✅ **需求分析**
   - 确定工具的输入/输出
   - 选择合适的SkillCategory
   - 列出依赖项

2. ✅ **实现工具**
   - 在 `tools_extended.py` 中编写函数
   - 定义Pydantic schema (XXXInput)
   - 创建StructuredTool

3. ✅ **注册技能**
   - 添加到 `ALL_GEOPHYSICS_TOOLS`
   - （可选）手动创建SkillWrapper添加元数据

4. ✅ **更新推荐系统**
   - 在 `KEYWORD_TO_CATEGORY` 添加关键词
   - 测试推荐准确度

5. ✅ **编写测试**
   - 单元测试（工具功能）
   - 集成测试（推荐准确度）
   - 端到端测试（完整对话）

6. ✅ **更新文档**
   - 在用户手册中添加工具说明
   - 更新示例查询

### Git提交规范

```
feat: 添加AVO分析工具
test: 添加重力异常反演测试
fix: 修复话题检测误判问题
docs: 更新工具库文档
refactor: 抽象聊天基类
perf: 优化关键词提取性能
```

### 代码审查要点

- [ ] 类型提示完整
- [ ] 文档字符串（中英双语）
- [ ] 测试覆盖率≥80%
- [ ] 无硬编码路径
- [ ] 错误处理得当
- [ ] 性能影响可控

---

## 📞 获取帮助

### 常见问题

**Q: 虚拟环境激活失败？**
A: 确保从GeoWorld根目录运行 `source .venv/bin/activate`，而不是v2目录。

**Q: 推荐工具不准确？**
A: 检查 `KEYWORD_TO_CATEGORY` 是否包含查询中的关键词，调整权重或添加新映射。

**Q: 对话丢失上下文？**
A: 验证 `state` 字典是否正确传递和更新，参考 `test_state_persistence.py`。

**Q: 测试失败？**
A: 检查 `.env` 中的API key是否有效，或使用 `DummyLLM` 进行离线测试。

### 调试资源

- **日志**: 设置 `GEOWORLD_LLM_LOG=1` 查看LLM交互
- **测试**: `pytest tests/ -v -s` 查看详细输出
- **Profiling**: `python3 -m cProfile run_cli.py`

---

## ✅ 交接检查清单

在开始新任务前，确保理解以下内容：

- [ ] 项目整体架构（LangGraph + Skills System）
- [ ] **Phase 8 LLM工具选择系统** ⭐
- [ ] **Phase 9 增强功能系统**（参数验证、依赖检查、工具链推荐）⭐
- [ ] 推荐算法演进（关键词 → 语义搜索 → LLM直接选择）
- [ ] Phase 9元数据系统（P0/P1字段）
- [ ] 评估系统使用方法（--test-phase9选项）
- [ ] 当前10个工具的功能和分类
- [ ] 规范工具库建设流程（从GitHub提取）
- [ ] 测试框架（76个测试：59单元 + 17集成）
- [ ] 开发环境配置（虚拟环境、API key）
- [ ] 性能指标：P@1=88%, R@3=94%, MRR=0.98

---

## 🎯 立即开始

### 第一步：熟悉现有系统

```bash
# 1. 启动CLI，体验现有功能
cd v2
../start_geoworld.sh

# 试试这些查询：
> 地震CMP道集模拟
> 使用默认值
> 计算重力异常
> /skills list
```

### 第二步：运行测试和评估

```bash
# 运行Phase 9测试
source ../.venv/bin/activate
pytest tests/unit/test_phase9_*.py -v
pytest tests/integration/test_phase9_*.py -v

# 运行Phase 9增强评估
python3 tests/evaluation/eval_runner.py --test-phase9
```

### 第三步：选择任务开始贡献

**推荐起点**:
- **扩展规范工具库**: 从SimPEG提取更多地震正演/反演工具
- **优化工具描述**: 参考Phase 9.5的优化方法，继续提升推荐准确率
- **扩展评估数据集**: 添加更多复杂查询到 ground_truth_queries.json
- **实现工作流编排**: 基于Phase 9.4的工具链推荐，实现自动工作流

---

**祝开发顺利！Phase 8/9已建立坚实基础，期待你的贡献！**

---

**最后更新**: 2025-11-23
**当前状态**: Phase 9 完成，P@1=88%，76个测试通过
**维护者**: GeoWorld Development Team
**联系方式**: 查看项目README
