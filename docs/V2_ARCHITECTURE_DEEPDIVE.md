# GeoWorld v2 完整架构与工具系统深入分析

## 一、项目概览

### 1.1 核心设计理念
GeoWorld v2 采用 **ReAct (Reasoning and Action)** 模式，基于 LangGraph 构建单一智能代理。相比 v1 的多代理系统，v2 优先强调：
- **简化性**：单个通用代理，减少复杂的多代理通信
- **灵活性**：易于集成新工具和业务逻辑
- **可扩展性**：支持 Phase-based 增量开发（Phase 1-8+）

### 1.2 项目结构
```
v2/
├── src/react_agent/              # 核心代理实现
│   ├── graph.py                  # ReAct 对话图定义（包含 Phase 8 LLM 工具选择）
│   ├── state.py                  # 对话状态管理（支持 Phase 6+ 增强）
│   ├── context.py                # 运行时配置（支持 Phase 8 工具选择参数）
│   ├── prompts.py                # 系统提示词
│   ├── tools.py                  # 基础 Tavily 搜索工具
│   ├── tools_extended.py         # 专业地球物理计算工具
│   ├── tools_nmo.py              # Phase 8 NMO 校正专用工具
│   ├── tools_knowledge.py        # 知识库查询接口
│   ├── cli_styles.py             # CLI 界面组件
│   ├── claude_code_style.py      # Claude Code 风格交互
│   ├── knowledge_base.py         # 知识库实现
│   └── skills_system/            # 技能元数据与推荐系统
│       ├── metadata.py           # 技能元数据模型
│       ├── registry.py           # 技能注册表
│       ├── wrapper.py            # 技能包装器
│       ├── llm_tool_selector.py  # Phase 8: LLM 工具选择
│       ├── agent_integration.py  # 与代理的整合
│       └── ...其他模块
├── tests/evaluation/             # 评估系统
│   ├── eval_runner.py            # 评估运行器
│   ├── metrics.py                # 评估指标
│   └── test_eval_suite.py        # 评估测试套件
├── run_cli.py                    # CLI 应用入口
├── utils.py                      # 项目级 LLM 工厂
└── pyproject.toml                # 项目配置

其中 utils.py 位于项目根目录，提供兼容 v1 的 LLM 工厂模式。
```

---

## 二、核心工具系统深度分析

### 2.1 工具分类与注册

#### 工具分为四类，都在 `tools_extended.py` 中统一注册：

**1. 知识工具（Query）**
```
KNOWLEDGE_TOOL: query_geophysical_knowledge
位置：tools_knowledge.py
用途：纯知识查询，不进行计算
```

**2. NMO 专用工具（Phase 8）**
```
NMO_TOOLS:
  - simulate_seismic_cmp_gather    # 生成模拟 CMP 道集
  - apply_nmo_correction            # 执行 NMO 动校正
  - visualize_seismic_gather        # 地震数据可视化
位置：tools_nmo.py
特点：包含完整的数据缓存机制用于工具间数据传递
```

**3. 基础工具**
```
BASE_TOOLS:
  - search  # Tavily 搜索
位置：tools.py
```

**4. 扩展工具**
```
EXTENDED_TOOLS:
  - seismic_forward_modeling        # 地震波形正演
  - gravity_field_modeling          # 重力异常计算
  - geophysical_data_processing     # 通用数据处理
位置：tools_extended.py
```

**工具注册优先级顺序**（在 `tools_extended.py` 底部）：
```python
ALL_GEOPHYSICS_TOOLS = [KNOWLEDGE_TOOL] + NMO_TOOLS + BASE_TOOLS + EXTENDED_TOOLS
```

### 2.2 工具定义模式

#### 标准 StructuredTool 定义模式：
```python
class ToolInput(BaseModel):
    """输入参数 - Pydantic 模型"""
    param1: str = Field(description="参数描述")
    param2: float = Field(description="数值参数", default=1.0)

def tool_function(param1: str, param2: float = 1.0) -> str:
    """
    工具函数实现
    
    Returns:
        JSON 字符串格式的结果
    """
    try:
        # 实现逻辑
        result = {...}
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        error_result = {
            "status": "error",
            "error_message": str(e),
            "suggestions": ["建议1", "建议2"]
        }
        return json.dumps(error_result, ensure_ascii=False, indent=2)

# 注册为 LangChain 工具
TOOLS = [
    StructuredTool.from_function(
        func=tool_function,
        name="tool_name",
        description="""详细的工具描述，包括：
        - 何时使用（应用场景）
        - 典型查询示例
        - 不要用于...（区分与其他工具）
        - 输入输出说明
        """,
        args_schema=ToolInput,
        strict=True  # 确保严格的 OpenAI 工具 schema
    )
]
```

#### 关键设计原则：

1. **返回值格式统一**：所有工具返回 JSON 字符串，包含：
   - `status`: "success" 或 "error"
   - `results`: 计算结果数据
   - `interpretation`: 人类可读的解释

2. **错误处理完善**：提供 suggestions（建议解决方案）

3. **工具描述详细**：
   - 明确 use_cases（应用场景）
   - 提供具体示例（"典型用户查询"）
   - 明确不适用的场景（"不要用于..."）

### 2.3 NMO 工具系统详解（Phase 8 核心）

NMO 工具是 Phase 8 的代表性实现，展示了专业地球物理工具的完整模式：

#### Tool 1: 数据生成 - `simulate_seismic_cmp_gather`

**输入参数**：
```python
velocity_model: str = "2000,2500,3000"          # 层速度
reflector_depths: str = "500,1000,1500"         # 反射层深度
offset_range: str = "0,2000,100"                # 炮检距范围
sample_rate: float = 4.0                        # ms
time_length: float = 2.0                        # 秒
dominant_frequency: float = 30.0                # Hz
noise_level: float = 0.1                        # 0-1
```

**核心实现**：
1. 基于双曲线时距关系（Hyperbolic Time-Distance）
2. 使用 Ricker 子波合成地震数据
3. 结果缓存在全局 `_DATA_CACHE` 供后续工具使用
4. 生成可视化图像，保存到 `plots/` 目录

#### Tool 2: NMO 校正 - `apply_nmo_correction`

**核心算法**：
```
对每条地震道：
  1. 计算 NMO 校正时间：t_nmo = sqrt(t² - x²/v²)
  2. 计算拉伸因子：stretch = (t - t_nmo) / t_nmo
  3. 应用拉伸切除（mute）：剔除 stretch > 阈值 的数据
  4. 使用插值恢复到均匀时间采样

质量评估指标：
  - flatness_score: 同相轴平坦度 [0,1]
  - energy_preservation: 能量保持率 [0,1]
  - residual_moveout_rms: 残余时差
```

#### Tool 3: 可视化 - `visualize_seismic_gather`

支持多种显示模式：
- **display_mode**: wiggle（波形）| color（彩色） | both（组合）
- **gain_control**: none | agc（自动增益）| trace（道均衡）

### 2.4 知识工具系统

**query_geophysical_knowledge** 使用全局知识库实例：

```python
class KnowledgeQueryInput(BaseModel):
    query: str                    # 查询问题
    domain: str = "general"       # 领域：seismic/gravity/magnetic/etc
    knowledge_type: str = "theory"# 类型：theory/algorithm/case_study/etc
```

**关键区分**（在 llm_tool_selector.py 的 system prompt 中）：
- **知识查询**：询问概念、原理、定义、公式本身
- **操作任务**：执行计算、模拟、处理

---

## 三、LLM 工厂模式（utils.py 详解）

### 3.1 多层 Utils 实现

v2 有两个 utils.py：

**位置1：项目根目录 `/v2/utils.py`**
```python
def get_llm(
    temperature: float = 0,
    model: str | None = None,
    max_tokens: int | None = None,
    response_format: dict | None = None,
    streaming: bool = False,
    max_retries: int = 5,
    timeout: int = 120,
    model_kwargs: dict | None = None,
) -> BaseChatModel
```

设计特点：
- 优雅降级：无 API Key 时返回 `_DummyLLM`
- 支持 `.env` 多位置搜索
- 兼容 v1 的调用方式

**位置2：`src/react_agent/utils.py`**
```python
# 额外提供
- get_message_text(): 提取消息内容
- resolve_model_context_limit(): 获取上下文窗口大小
- compute_context_percent(): 计算上下文使用百分比
```

### 3.2 DummyLLM 降级机制

当缺失依赖或 API Key 时，自动降级到 `_DummyLLM`：

```python
class _DummyLLM:
    def invoke(self, messages, *args, **kwargs) -> AIMessage:
        # 提取用户最后一条消息内容
        # 返回模拟响应，不调用真实 API
        return AIMessage(content="[DummyLLM] ...")
    
    def bind_tools(self, tools):
        # 返回自身的克隆，兼容工具绑定操作
        return _DummyLLM(...)
```

用途：支持离线开发和测试。

---

## 四、智能工具选择系统（Phase 8）

### 4.1 LLMToolSelector 核心实现

**位置**：`src/react_agent/skills_system/llm_tool_selector.py`

**核心思想**：
- 不用关键词匹配或向量检索
- 直接用 LLM 的语义理解能力选择工具
- 采用结构化输出（Pydantic JSON schema）确保可靠性

**数据流**：
```
用户查询 + 对话历史
    ↓
LLMToolSelector._format_tools_catalog()    # 生成工具目录
    ↓
LLM 调用（带 ToolSelectionResult schema）
    ↓
ToolRecommendation[] (relevance, reason)
    ↓
filter by min_relevance (默认 0.6)
```

### 4.2 在代理中的集成（graph.py Phase 8 部分）

```python
async def call_model(state: State, runtime: Runtime[Context]) -> Dict:
    # 第1步：检查是否启用动态工具选择
    if runtime.context.enable_dynamic_tools:
        # 第2步：调用 LLM 工具选择器
        result = select_tools_for_query(
            query=user_query,
            conversation_history=state.messages,
            model=runtime.context.tool_selector_model,
            min_relevance=runtime.context.min_tool_relevance,
        )
        
        # 第3步：提取选定的工具
        selected_tool_names = [tool.name for tool in result["tools"]]
        tool_selection_reasons = {
            rec["tool_id"]: {"relevance": rec["relevance"], "reason": rec["reason"]}
            for rec in result["recommendations"]
        }
    else:
        # 降级：使用所有工具
        selected_tool_names = [t.name for t in TOOLS]
        tool_selection_reasons = {}
    
    # 第4步：绑定选定的工具到模型
    model = load_chat_model(runtime.context.model).bind_tools(selected_tools)
    
    # 第5步：记录性能指标
    performance_update = {
        "last_response_time": elapsed_time,
        "selected_tools_count": len(selected_tools),
        "tools_invoked": total_tool_invocations,
        ...
    }
```

### 4.3 配置参数（context.py）

```python
@dataclass
class Context:
    enable_dynamic_tools: bool = True              # 启用动态选择
    tool_selector_model: str = "gpt-4o-mini"     # 选择器模型
    min_tool_relevance: float = 0.6                # 相关性阈值
    show_tool_recommendations: bool = True         # 展示选择过程
    show_performance_metrics: bool = True          # 展示性能指标
```

---

## 五、CLI 界面与用户交互

### 5.1 CLIInterface 体系（cli_styles.py）

采用 Codex 风格的 CLI 设计：

**主要组件**：
```python
class CLIInterface:
    def clear_screen()                  # 清屏
    def print_header(title, subtitle)   # 标题
    def print_separator(char, length)   # 分隔线
    def print_status(type, message)     # 状态信息 (success/error/warning)
    def print_tool(name, description)   # 工具展示
    def get_prompt() -> str             # 获取输入提示符
    def display_user_message(text)      # 显示用户消息
    def toggle_shortcut_overlay()       # 切换快捷键帮助
    def set_context_percent(percent)    # 更新上下文使用百分比
```

**配色方案**：
- MAGENTA: 主要强调色（CLI 标题、重要信息）
- CYAN: 信息提示
- GREEN: 成功状态
- RED: 错误状态
- YELLOW: 警告信息

### 5.2 Claude Code 风格交互

位置：`src/react_agent/claude_code_style.py`

特殊功能：
- `capture_user_input()`: 捕获用户输入，支持快捷键切换
- `replace_input_box_with_message()`: 用户消息替换输入框
- 实时显示上下文使用百分比

### 5.3 run_cli.py 主程序流程

```python
async def main():
    cli = CLIInterface()
    cli.create_welcome_screen()         # 欢迎屏幕
    
    if AGENT_AVAILABLE:
        await run_agent_chat(cli)       # 启动 ReAct 代理
    else:
        # CLI-only 模式降级
        cli.print_status("warning", "Agent 功能不可用")
```

**主要命令**：
- `help`: 显示帮助
- `examples`: 显示示例
- `exit`/`quit`/`q`: 退出
- `?`: 显示快捷键帮助

---

## 六、技能元数据系统

### 6.1 SkillMetadata 模型（metadata.py）

完整的技能描述结构：

```python
@dataclass
class SkillMetadata:
    # 基本信息
    id: str                     # 唯一标识
    name: str                   # 中文名称
    name_en: str                # 英文名称
    category: SkillCategory     # 类别（SEISMIC/GRAVITY/...)
    
    # 描述
    short_description: str      # 1-2 句简介
    detailed_description: str   # 详细描述
    
    # 科学基础
    physical_basis: List[str]   # 物理原理（如："费马原理"）
    mathematical_formulation: str # 数学表达式（支持 LaTeX）
    
    # 使用信息
    use_cases: List[str]        # 应用场景
    examples: List[SkillExample]# 使用示例
    
    # 性能信息
    computational_cost: ComputationalCost # 计算成本
    output_format: str          # 输出格式描述
```

### 6.2 工具与元数据的映射

通过 `SkillWrapper` 关联工具和元数据：

```python
class SkillWrapper:
    tool: StructuredTool        # LangChain 工具
    metadata: SkillMetadata     # 元数据描述
    category: SkillCategory
    tags: List[str]
    use_cases: str
```

---

## 七、评估系统（tests/evaluation/）

### 7.1 评估框架

**关键指标**：
```python
class RecommendationMetrics:
    @staticmethod
    def precision_at_k(recommended, expected, k) -> float
        # 前K个推荐中有多少是正确的
    
    @staticmethod
    def recall_at_k(recommended, expected, k) -> float
        # 正确答案有多少被推荐了
    
    @staticmethod
    def mrr(recommended, expected) -> float
        # Mean Reciprocal Rank: 第一个正确答案的排名倒数
    
    @staticmethod
    def ndcg_at_k(recommended, expected, k) -> float
        # Normalized Discounted Cumulative Gain
    
    @staticmethod
    def map(recommended, expected) -> float
        # Mean Average Precision
```

### 7.2 评估运行器（eval_runner.py）

```python
class EvaluationRunner:
    def run_tool_selection_eval() -> Dict:
        # 对每个查询：
        #   1. 获取 LLM 推荐的工具
        #   2. 与 ground truth 对比
        #   3. 计算所有指标
        #   4. 生成评估报告
        
        return {
            "queries": [...],
            "metrics": {...},
            "recommendations": {...}
        }
```

---

## 八、Phase 8 核心功能总结

### 8.1 智能工具选择的改进

**相比 Phase 6-7 的优化**：
- Phase 6.1: 关键词匹配 + 缓存复用
- Phase 7.x: 向量检索 + 推荐系统
- Phase 8: **LLM 直接选择** + 结构化输出 + 完全无缓存

**优势**：
1. **准确性更高**：利用 LLM 的深层语义理解
2. **每次独立选择**：不依赖之前的选择，更灵活
3. **可解释性好**：每个推荐都有详细原因
4. **易于维护**：无需维护关键词库或向量索引

### 8.2 Phase 8 核心文件清单

| 文件 | 功能 | 关键类/函数 |
|------|------|-----------|
| `graph.py` | 代理主逻辑 | `call_model()` 中的工具选择逻辑 |
| `context.py` | 运行时配置 | `enable_dynamic_tools` 等参数 |
| `state.py` | 状态管理 | `selected_tools`, `performance_metrics` 字段 |
| `llm_tool_selector.py` | 核心选择器 | `LLMToolSelector.select_tools()` |
| `tools_nmo.py` | NMO 工具集 | 3 个完整的地震处理工具 |
| `tools_knowledge.py` | 知识查询 | `query_geophysical_knowledge` |
| `tools_extended.py` | 扩展工具 | 专业地球物理计算工具 + 工具注册 |

### 8.3 Phase 9 扩展建议

基于当前架构，Phase 9 可以扩展：

1. **多模态工具输出**
   - 当前：返回 JSON 字符串
   - 扩展：支持返回多种格式（图像、音频、视频等）

2. **工具链与编排**
   - 当前：单个工具调用
   - 扩展：支持工具间的自动编排（如 simulate → correct → visualize）

3. **实时反馈与迭代**
   - 当前：单轮工具调用
   - 扩展：支持用户反馈后的参数自动调整

4. **跨领域知识融合**
   - 当前：独立的知识查询
   - 扩展：结合多个领域知识的综合分析

5. **性能优化**
   - 当前：每次都重新选择工具
   - 扩展：智能缓存 + 动态加载

---

## 九、关键代码片段精选

### 9.1 工具定义完整示例

```python
# tools_nmo.py 的工具注册模式
NMO_TOOLS = [
    StructuredTool.from_function(
        func=simulate_seismic_cmp_gather,
        name="simulate_seismic_cmp_gather",
        description="""生成模拟 CMP 道集...
        
⚠️ **这是数据生成工具，用于创建测试数据，不是正演模拟工具！**

**何时使用**：
• 需要生成测试数据
• 学习和演示 NMO 校正原理

**不要用于**（使用 seismic_forward_modeling）：
• 模拟复杂地质模型的地震响应 ❌
        """,
        args_schema=SeismicCMPSimulationInput,
        strict=True
    )
]
```

### 9.2 LLM 工具选择流程

```python
# 在 graph.py 中
if runtime.context.enable_dynamic_tools:
    try:
        result = select_tools_for_query(
            query=user_query,
            conversation_history=state.messages,
            model=runtime.context.tool_selector_model,
            min_relevance=runtime.context.min_tool_relevance,
        )
        selected_tool_names = [tool.name for tool in result["tools"]]
    except Exception as e:
        raise RuntimeError(f"LLM 工具选择失败: {str(e)}") from e
```

### 9.3 状态管理

```python
# state.py 的扩展字段
@dataclass
class State(InputState):
    selected_tools: List[str] = field(default_factory=list)
    """智能选择的工具名称列表"""
    
    performance_metrics: Dict[str, Any] = field(default_factory=dict)
    """性能指标：response_time, tokens, tool_calls 等"""
    
    tool_selection_reason: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    """每个工具的选择理由和相关度分数"""
```

---

## 十、实现最佳实践

### 10.1 添加新工具的步骤

1. **定义输入模型**（Pydantic BaseModel）
2. **实现工具函数**（返回 JSON 字符串）
3. **创建 StructuredTool**（使用 from_function）
4. **编写详细描述**（包括 use_cases 和不适用场景）
5. **添加到工具列表**（注意优先级）
6. **编写测试用例**（最好是评估用例）
7. **记录性能指标**（computational_cost）

### 10.2 工具描述最佳实践

```python
description="""
⚠️ **清晰的警告或特殊说明**

**何时使用此工具**:
• 场景1
• 场景2

**典型用户查询**:
• "查询1" ✅ 使用此工具
• "查询2" ✅ 使用此工具

**不要用于**（使用其他工具）:
• "错误场景1" ❌ 使用 other_tool
• "错误场景2" ❌ 使用 another_tool

**核心功能**:
- 功能1
- 功能2

输入参数说明...
输出说明...
"""
```

### 10.3 错误处理模式

```python
def tool_function(...) -> str:
    try:
        # 实现逻辑
        result = {}
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        error_result = {
            "status": "error",
            "error_type": "specific_error_type",
            "error_message": str(e),
            "suggestions": [
                "建议1：检查参数格式",
                "建议2：验证输入范围",
                "建议3：参考文档"
            ]
        }
        return json.dumps(error_result, ensure_ascii=False, indent=2)
```

---

## 总结

GeoWorld v2 的工具系统体现了现代 AI 应用的最佳实践：
- 清晰的工具分类和优先级
- 详细的元数据和可发现性
- 智能的 LLM 驱动选择
- 完善的评估和监控体系
- 优雅的降级机制（DummyLLM）
- 专业的 CLI 用户体验

这为 Phase 9 的扩展提供了坚实的基础。
