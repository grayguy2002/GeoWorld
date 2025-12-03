# GeoWorld V2 架构改造任务书
## 基于 OpenAI Codex 设计理念的轻量化代理实现

---

## 📋 任务概述

**目标**：将 GeoWorld V2 改造为类 Codex 的"提案-批复-执行"代理系统，统一现有双轨执行路径，引入最小化安全层，并确保 DeepSeek 模型兼容性。

**参考项目**：
- 🔗 **OpenAI Codex 官方仓库**：https://github.com/openai/codex
- 📖 **Codex CLI 文档**：https://developers.openai.com/codex/cli/
- 🔧 **关键文档索引**：
  - 审批与沙箱：https://github.com/openai/codex/blob/main/docs/sandbox.md
  - 执行策略：https://github.com/openai/codex/blob/main/docs/execpolicy.md
  - 配置系统：https://github.com/openai/codex/blob/main/docs/config.md
  - 非交互模式：https://github.com/openai/codex/blob/main/docs/exec.md

**关键决策点**（已确认）：
1. ✅ 合并工作流分支，引入"提案-批复/自动"循环
2. ✅ 参照 Codex 源码，引入最小 Planner
3. ✅ 着重关注 DeepSeek 实践需要适配的代码细节
4. ✅ 安全层按 Codex 的最小集合落地

---

## 🎯 核心改造目标

### 当前架构问题
| 问题类别 | 现状 | Codex 参考方案 |
|---------|------|---------------|
| **执行路径双轨** | 工作流编排 + ReAct 回环并存，状态割裂 | 单一交互式循环（`codex` 命令主入口） |
| **缺少计划层** | 直接调用工具，无提案生成 | Planner 生成补丁/命令提案再执行 |
| **安全缺失** | 无审批、无沙箱、无命令策略 | 三档审批 + 沙箱 + execpolicy |
| **工具选择不一致** | CLI 推荐与实际绑定分离 | MCP 标准化工具协议 |
| **DeepSeek 集成未标准化** | 硬编码模型调用，缺少工具调用协议 | `model_providers` 配置 + 工具调用适配 |

### 目标架构
```
用户输入
    ↓
[Planner] 生成执行提案（工具调用序列）
    ↓
[Approver] 审批策略判断（auto/ask/forbidden）
    ↓
[Executor] 按提案调用工具（MCP/Skills System）
    ↓
[Verifier] 验证结果，失败则重试/回退
    ↓
用户回复
```

---

## 📦 Phase 1: 合并执行路径，引入提案-批复循环

### 1.1 移除工作流分支，统一主入口

**文件**：`src/react_agent/graph.py`

**任务**：
- [ ] **移除** `route_after_intent` 中的工作流分支判断
  - 当前逻辑：`if state.current_workflow_id: return "workflow_executor"`
  - 目标：所有任务统一走 Planner 生成提案

- [ ] **废弃** `workflow_executor` 节点
  - 当前：固定步骤序列执行
  - 原因：Planner 可动态生成等效步骤，更灵活

- [ ] **保留并改造** `call_model` 节点为 Planner 节点（详见 Phase 2）

**参考**：
- Codex 单一主循环：https://github.com/openai/codex/blob/main/docs/advanced.md

**验证标准**：
- `route_after_intent` 永远返回 `"planner"`
- 9步地震正演工作流可通过 Planner 自动拆解为等效提案

---

### 1.2 引入审批策略配置

**文件**：`src/react_agent/context.py`

**新增配置项**（仿 Codex `config.toml` 格式）：
```python
@dataclass
class Context:
    # ... 现有字段 ...

    # Phase 1: 审批策略
    approval_policy: Literal["auto", "ask", "never"] = "ask"
    # - "auto": 完全自动执行（等同 Codex 的 full-auto）
    # - "ask": 提案后等待用户确认（默认，等同 Codex 的 read-only）
    # - "never": 仅生成提案不执行（用于预览）

    # Phase 4: 沙箱模式（后续实现）
    sandbox_mode: Literal["disabled", "read-only", "workspace-write"] = "disabled"
```

**环境变量映射**：
```bash
# .env 文件示例
GEOWORLD_APPROVAL_POLICY=ask      # auto|ask|never
GEOWORLD_SANDBOX_MODE=disabled    # 暂不启用
```

**参考**：
- Codex 审批配置：https://github.com/openai/codex/blob/main/docs/sandbox.md#approval-policies

---

### 1.3 实现 Approver 审批逻辑

**新建文件**：`src/react_agent/approver.py`

**核心接口**：
```python
from typing import Literal, List
from pydantic import BaseModel

class ExecutionProposal(BaseModel):
    """执行提案（Planner 的输出）"""
    plan_id: str
    description: str  # 人类可读的计划说明
    steps: List[dict]  # [{"tool": "tool_name", "args": {...}}, ...]
    risk_level: Literal["safe", "medium", "high"]  # 风险评估

class ApprovalDecision(BaseModel):
    """审批决策"""
    decision: Literal["approve", "reject", "modify"]
    reason: str
    modified_proposal: ExecutionProposal | None = None

class Approver:
    """审批器：根据策略决定是否执行提案"""

    def __init__(self, policy: Literal["auto", "ask", "never"]):
        self.policy = policy

    async def review(self, proposal: ExecutionProposal) -> ApprovalDecision:
        """审批提案"""
        if self.policy == "auto":
            return ApprovalDecision(decision="approve", reason="自动审批模式")

        elif self.policy == "never":
            return ApprovalDecision(decision="reject", reason="仅预览模式")

        elif self.policy == "ask":
            # CLI 交互：显示提案，等待用户确认
            return await self._interactive_approval(proposal)

    async def _interactive_approval(self, proposal: ExecutionProposal) -> ApprovalDecision:
        """交互式审批（CLI 输入）"""
        # TODO: 集成 run_cli.py 的用户输入接口
        pass
```

**参考**：
- Codex 审批流程：https://github.com/openai/codex/blob/main/docs/sandbox.md

---

## 📦 Phase 2: 引入 Planner（计划生成器）

### 2.1 设计 Planner 架构

**参考 Codex 的设计理念**：
- Codex Planner 隐含在交互式循环中，LLM 生成"补丁提案"或"命令序列"
- GeoWorld 需要显式 Planner，因为地震正演任务有多步依赖

**Planner 核心职责**：
1. **解析用户意图** → 转化为工具调用序列
2. **依赖分析** → 确保步骤顺序正确（如：建模 → 正演 → 可视化）
3. **工具选择** → 调用 Skills System 的 `select_tools_for_query`
4. **生成提案** → 输出 `ExecutionProposal` 对象

---

### 2.2 实现 Planner 模块

**新建文件**：`src/react_agent/planner.py`

**核心接口**：
```python
from typing import List
from langchain_core.messages import BaseMessage
from react_agent.context import Context
from react_agent.approver import ExecutionProposal
from react_agent.skills_system import select_tools_for_query

class Planner:
    """计划生成器：将用户查询转化为工具调用提案"""

    def __init__(self, context: Context):
        self.context = context
        self.llm = None  # TODO: 从 utils.get_llm() 获取

    async def create_proposal(
        self,
        query: str,
        conversation_history: List[BaseMessage]
    ) -> ExecutionProposal:
        """生成执行提案"""

        # Step 1: 工具选择（复用 Skills System）
        selected_tools_result = await select_tools_for_query(
            query=query,
            conversation_history=conversation_history,
            max_tools=5
        )
        tools = selected_tools_result.get("tools", [])

        # Step 2: LLM 生成步骤序列（使用 DeepSeek）
        planning_prompt = self._build_planning_prompt(query, tools)
        plan_response = await self.llm.ainvoke(planning_prompt)

        # Step 3: 解析 LLM 输出为结构化提案
        proposal = self._parse_plan_to_proposal(plan_response, tools)

        return proposal

    def _build_planning_prompt(self, query: str, tools: List) -> str:
        """构建规划提示词（针对 DeepSeek 优化）"""
        tool_descriptions = "\n".join([
            f"- {t.name}: {t.description}" for t in tools
        ])

        return f"""你是一个地球物理分析任务规划器。用户请求：{query}

可用工具：
{tool_descriptions}

请生成一个执行计划，包含：
1. 步骤序列（按依赖顺序）
2. 每步的工具名称和参数
3. 风险评估（safe/medium/high）

输出 JSON 格式：
{{
  "description": "计划摘要",
  "steps": [
    {{"tool": "tool_name", "args": {{"param": "value"}}}},
    ...
  ],
  "risk_level": "safe"
}}"""

    def _parse_plan_to_proposal(self, llm_output, tools) -> ExecutionProposal:
        """解析 LLM 输出为提案对象"""
        # TODO: JSON 解析 + 验证
        pass
```

**DeepSeek 适配要点**：
- **结构化输出**：DeepSeek 支持 JSON 模式，需在 `utils.get_llm()` 中配置 `response_format={"type": "json_object"}`
- **工具调用协议**：DeepSeek 不完全兼容 OpenAI Function Calling，需手动解析 JSON
- **提示词优化**：明确要求 JSON 输出格式，提供 schema 示例

**参考**：
- Codex 计划生成（推测实现）：https://github.com/openai/codex/blob/main/docs/exec.md
- DeepSeek API 文档：https://platform.deepseek.com/docs

---

### 2.3 集成 Planner 到主循环

**文件**：`src/react_agent/graph.py`

**改造 `call_model` 节点为 `plan_and_execute`**：
```python
async def plan_and_execute(state: State, config: RunnableConfig) -> State:
    """Planner + Approver + Executor 的组合节点"""
    runtime = get_runtime(config)
    context = runtime.context

    # Step 1: 创建 Planner
    planner = Planner(context)
    proposal = await planner.create_proposal(
        query=state.messages[-1].content,
        conversation_history=state.messages
    )

    # Step 2: 审批
    approver = Approver(policy=context.approval_policy)
    decision = await approver.review(proposal)

    if decision.decision == "reject":
        return {
            "messages": [
                AIMessage(content=f"执行被拒绝：{decision.reason}")
            ]
        }

    # Step 3: 执行提案（调用工具）
    executor = ProposalExecutor()
    results = await executor.execute(proposal, state)

    return results

# 修改图结构
graph.add_node("planner", plan_and_execute)  # 替换原 call_model
graph.add_edge("route_after_intent", "planner")
```

**参考**：
- Codex 执行循环：https://github.com/openai/codex/blob/main/README.md

---

## 📦 Phase 3: DeepSeek 适配与工具调用标准化

### 3.1 创建 DeepSeek 适配层

**新建文件**：`src/react_agent/deepseek_adapter.py`

**核心问题**：
- DeepSeek 不支持 OpenAI 的 `tools` 参数格式
- 需要手动实现"函数调用"解析逻辑

**适配器接口**：
```python
from typing import List, Dict, Any
from langchain_core.tools import BaseTool

class DeepSeekAdapter:
    """DeepSeek 工具调用适配器"""

    @staticmethod
    def convert_tools_to_prompt(tools: List[BaseTool]) -> str:
        """将工具列表转换为提示词（DeepSeek 无原生工具调用）"""
        tool_specs = []
        for tool in tools:
            tool_specs.append({
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.args_schema.schema() if tool.args_schema else {}
            })

        return f"""可用工具：
{json.dumps(tool_specs, ensure_ascii=False, indent=2)}

调用工具请返回 JSON 格式：
{{"tool": "tool_name", "args": {{"param": "value"}}}}"""

    @staticmethod
    def parse_tool_call(llm_output: str) -> Dict[str, Any] | None:
        """从 LLM 输出解析工具调用"""
        try:
            # 尝试提取 JSON（支持 Markdown 代码块）
            import re
            json_match = re.search(r'```json\s*(\{.*?\})\s*```', llm_output, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))

            # 直接解析 JSON
            return json.loads(llm_output)
        except:
            return None
```

**参考**：
- Codex 模型提供商配置：https://github.com/openai/codex/blob/main/docs/config.md#model-providers
- DeepSeek API 限制：https://platform.deepseek.com/docs

---

### 3.2 修改 LLM 工厂函数

**文件**：`utils.py`（在 v2 根目录，如不存在则创建）

**增强 `get_llm()` 以支持 DeepSeek 配置**：
```python
def get_llm(
    model: str | None = None,
    temperature: float = 0.0,
    max_tokens: int | None = None,
    response_format: dict | None = None,  # 新增：支持 JSON 模式
    **kwargs
) -> BaseChatModel:
    """统一 LLM 工厂函数（支持 DeepSeek）"""

    # 从环境变量读取配置
    model_name = model or os.getenv("OPENAI_MODEL", "deepseek-chat")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com/v1")
    api_key = os.getenv("OPENAI_API_KEY", "")

    if not api_key:
        # 回退到 DummyLLM
        return DummyLLM()

    # DeepSeek 特殊配置
    llm_kwargs = {
        "model": model_name,
        "temperature": temperature,
        "base_url": base_url,
        "api_key": api_key,
        **kwargs
    }

    # JSON 模式（DeepSeek 支持）
    if response_format:
        llm_kwargs["model_kwargs"] = {"response_format": response_format}

    # 最大 token（DeepSeek 默认 4096）
    if max_tokens:
        llm_kwargs["max_tokens"] = max_tokens

    return ChatOpenAI(**llm_kwargs)
```

**环境变量配置**（`.env` 文件）：
```bash
# DeepSeek 配置
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxx
OPENAI_BASE_URL=https://api.deepseek.com/v1
OPENAI_MODEL=deepseek-chat

# 或使用 OpenAI
# OPENAI_BASE_URL=https://api.openai.com/v1
# OPENAI_MODEL=gpt-4o-mini
```

**参考**：
- Codex 自定义模型提供商：https://github.com/openai/codex/blob/main/docs/config.md#custom-model-providers

---

### 3.3 工具调用协议标准化（MCP 风格）

**问题**：当前 GeoWorld 的工具调用与 Codex 的 MCP（Model Context Protocol）不兼容

**解决方案**：轻量化 MCP 适配层

**新建文件**：`src/react_agent/mcp_adapter.py`

**核心接口**：
```python
from typing import List, Dict, Any
from langchain_core.tools import BaseTool

class MCPToolWrapper:
    """将 LangChain 工具包装为 MCP 兼容格式"""

    @staticmethod
    def to_mcp_schema(tool: BaseTool) -> Dict[str, Any]:
        """转换为 MCP 工具 schema"""
        return {
            "name": tool.name,
            "description": tool.description,
            "inputSchema": {
                "type": "object",
                "properties": tool.args_schema.schema()["properties"] if tool.args_schema else {},
                "required": tool.args_schema.schema().get("required", []) if tool.args_schema else []
            }
        }

    @staticmethod
    def execute_mcp_call(tool: BaseTool, mcp_request: Dict) -> Dict[str, Any]:
        """执行 MCP 工具调用"""
        try:
            result = tool.invoke(mcp_request["arguments"])
            return {
                "content": [{"type": "text", "text": str(result)}],
                "isError": False
            }
        except Exception as e:
            return {
                "content": [{"type": "text", "text": str(e)}],
                "isError": True
            }
```

**参考**：
- Codex MCP 集成：https://github.com/openai/codex/blob/main/docs/config.md#mcp-servers
- MCP 协议规范：https://spec.modelcontextprotocol.io/

---

## 📦 Phase 4: 安全层最小集合实现

### 4.1 执行策略（execpolicy）简化版

**Codex 参考**：使用 Starlark 规则语言定义命令策略

**GeoWorld 简化方案**：Python 配置文件 + 规则匹配

**新建文件**：`src/react_agent/execpolicy.py`

**规则定义**：
```python
from typing import Literal, List
from pydantic import BaseModel

class ExecRule(BaseModel):
    """执行规则"""
    tool_pattern: str  # 工具名称匹配（支持通配符）
    decision: Literal["allow", "prompt", "forbidden"]
    reason: str

# 默认策略
DEFAULT_EXEC_POLICY = [
    # 安全工具（自动允许）
    ExecRule(tool_pattern="search", decision="allow", reason="只读查询"),
    ExecRule(tool_pattern="get_*", decision="allow", reason="只读操作"),
    ExecRule(tool_pattern="visualize_*", decision="allow", reason="可视化无副作用"),

    # 需要确认的工具
    ExecRule(tool_pattern="create_*", decision="prompt", reason="创建资源需确认"),
    ExecRule(tool_pattern="build_*", decision="prompt", reason="构建操作需确认"),

    # 禁止的工具（暂无，留空）
]

class ExecPolicyChecker:
    """执行策略检查器"""

    def __init__(self, rules: List[ExecRule] = DEFAULT_EXEC_POLICY):
        self.rules = rules

    def check_tool(self, tool_name: str) -> Literal["allow", "prompt", "forbidden"]:
        """检查工具是否允许执行"""
        import fnmatch

        # 优先级：forbidden > prompt > allow
        decisions = []
        for rule in self.rules:
            if fnmatch.fnmatch(tool_name, rule.tool_pattern):
                decisions.append(rule.decision)

        if "forbidden" in decisions:
            return "forbidden"
        if "prompt" in decisions:
            return "prompt"
        if "allow" in decisions:
            return "allow"

        # 默认：需要提示
        return "prompt"
```

**配置文件**（用户可自定义）：
```python
# ~/.geoworld/execpolicy.py（可选）
from react_agent.execpolicy import ExecRule

CUSTOM_POLICY = [
    ExecRule(tool_pattern="acoustic_wave_forward_2d", decision="allow", reason="信任的地震工具"),
    ExecRule(tool_pattern="*", decision="prompt", reason="其他工具需确认"),
]
```

**参考**：
- Codex execpolicy：https://github.com/openai/codex/blob/main/docs/execpolicy.md

---

### 4.2 沙箱机制（延后实现，仅预留接口）

**当前阶段**：Phase 4 只需预留配置项和接口，不实现具体沙箱逻辑

**文件**：`src/react_agent/sandbox.py`

**接口定义**：
```python
class Sandbox:
    """沙箱执行环境（占位符，暂不实现）"""

    def __init__(self, mode: Literal["disabled", "read-only", "workspace-write"]):
        self.mode = mode

    async def execute_tool(self, tool, args):
        """在沙箱中执行工具（当前直接调用，无隔离）"""
        if self.mode == "disabled":
            return await tool.ainvoke(args)

        # TODO: 后续实现沙箱隔离（Docker/进程隔离等）
        raise NotImplementedError("沙箱模式尚未实现")
```

**参考**：
- Codex 沙箱实现：https://github.com/openai/codex/blob/main/docs/sandbox.md#platform-specific-implementations

---

## 📦 Phase 5: CLI 集成与用户体验优化

### 5.1 改造 CLI 主循环

**文件**：`run_cli.py`

**目标**：集成 Planner 提案预览 + 用户审批

**修改要点**：
```python
# 现有代码（简化）
async def main():
    while True:
        user_input = input("> ")

        # 旧方式：直接调用 agent
        response = agent.invoke({"messages": [HumanMessage(content=user_input)]})

        # 新方式：先生成提案，展示给用户
        planner = Planner(context)
        proposal = await planner.create_proposal(user_input, conversation_history)

        # 显示提案
        print(f"\n📋 执行计划：{proposal.description}")
        for i, step in enumerate(proposal.steps):
            print(f"  {i+1}. {step['tool']} - {step.get('args', {})}")

        # 审批（根据 approval_policy）
        if context.approval_policy == "ask":
            confirm = input("\n确认执行？(y/n): ")
            if confirm.lower() != 'y':
                continue

        # 执行
        executor = ProposalExecutor()
        results = await executor.execute(proposal, state)
        print(results)
```

**参考**：
- Codex TUI 界面：https://github.com/openai/codex#usage

---

### 5.2 提案可视化优化

**利用现有 CLI 美化组件**：`src/react_agent/cli_styles.py`

**增强提案显示**：
```python
from cli_styles import print_section_header, print_status

def display_proposal(proposal: ExecutionProposal):
    """美化提案显示"""
    print_section_header("执行计划", icon="📋")

    print(f"描述：{proposal.description}")
    print(f"风险等级：{proposal.risk_level}")

    print("\n步骤列表：")
    for i, step in enumerate(proposal.steps):
        print_status(f"{i+1}. {step['tool']}", "pending")
        print(f"   参数：{step.get('args', {})}")
```

---

## 📋 任务清单与时间估算

| Phase | 任务 | 文件 | 估算工时 | 优先级 |
|-------|------|------|---------|--------|
| **Phase 1** | 移除工作流分支 | `graph.py` | 2h | P0 |
| | 添加审批配置 | `context.py` | 1h | P0 |
| | 实现 Approver | `approver.py`（新建） | 3h | P0 |
| **Phase 2** | 设计 Planner 架构 | - | 2h | P0 |
| | 实现 Planner 模块 | `planner.py`（新建） | 6h | P0 |
| | 集成到主循环 | `graph.py` | 4h | P0 |
| **Phase 3** | DeepSeek 适配层 | `deepseek_adapter.py`（新建） | 4h | P1 |
| | 修改 LLM 工厂 | `utils.py` | 2h | P1 |
| | MCP 适配层 | `mcp_adapter.py`（新建） | 3h | P2 |
| **Phase 4** | execpolicy 实现 | `execpolicy.py`（新建） | 4h | P1 |
| | 沙箱接口预留 | `sandbox.py`（新建） | 1h | P2 |
| **Phase 5** | CLI 主循环改造 | `run_cli.py` | 3h | P0 |
| | 提案可视化 | `cli_styles.py` 扩展 | 2h | P2 |
| **测试** | 单元测试 | `tests/` | 8h | P1 |
| | 集成测试 | 端到端工作流 | 4h | P1 |

**总估算**：**45 小时**（约 1 周，单人全职）

---

## ✅ 验收标准

### 功能验收
1. ✅ **单一执行路径**：所有任务通过 Planner 生成提案，无工作流分支
2. ✅ **提案-审批循环**：
   - `approval_policy=ask` 时，CLI 展示提案并等待确认
   - `approval_policy=auto` 时，自动执行
   - `approval_policy=never` 时，仅展示提案不执行
3. ✅ **DeepSeek 兼容**：使用 DeepSeek API 可正常生成提案和工具调用
4. ✅ **execpolicy 生效**：配置的工具策略能正确拦截/放行

### 性能验收
- 单次提案生成时间 < 5 秒（DeepSeek API 调用）
- 9 步地震正演任务可在 2 分钟内完成（含用户确认时间）

### 兼容性验收
- 现有 21 个技能工具全部可用
- 外部引擎工具（Devito/PyKonal/Reflectivity）可被 Planner 调用
- 原有测试套件通过率 ≥ 90%

---

## 🔗 关键参考资源

### OpenAI Codex 官方资源
- 🏠 **主仓库**：https://github.com/openai/codex
- 📚 **CLI 文档**：https://developers.openai.com/codex/cli/
- 🔒 **安全机制**：https://github.com/openai/codex/blob/main/docs/sandbox.md
- ⚙️ **配置系统**：https://github.com/openai/codex/blob/main/docs/config.md
- 🛠️ **执行策略**：https://github.com/openai/codex/blob/main/docs/execpolicy.md
- 🚀 **非交互模式**：https://github.com/openai/codex/blob/main/docs/exec.md

### DeepSeek 相关
- 📖 **API 文档**：https://platform.deepseek.com/docs
- 🔧 **工具调用示例**：https://platform.deepseek.com/docs#function-calling

### LangChain 生态
- 🧩 **MCP 协议**：https://spec.modelcontextprotocol.io/
- 🪝 **LangGraph**：https://langchain-ai.github.io/langgraph/

---

## 📝 实施建议

### 分阶段交付策略
1. **第 1 周**：Phase 1 + Phase 2（核心 Planner）
   - 产出：可生成提案的最小可用版本
   - 验证：手动输入测试查询，检查提案是否合理

2. **第 2 周**：Phase 3 + Phase 4（DeepSeek 适配 + 安全层）
   - 产出：完整的审批 + 执行循环
   - 验证：端到端地震正演任务测试

3. **第 3 周**：Phase 5 + 测试（CLI 优化 + 完整测试）
   - 产出：生产就绪版本
   - 验证：完整测试覆盖 + 性能基准测试

### 风险缓解
| 风险 | 缓解措施 |
|------|---------|
| DeepSeek 工具调用不稳定 | 提供 OpenAI 回退选项，允许用户切换模型提供商 |
| Planner 生成错误计划 | 添加"计划验证器"，检查步骤依赖是否合理 |
| 审批流程影响效率 | 提供"信任工具列表"快速通道（execpolicy allow 规则） |
| 测试用例回归 | 优先修复核心测试，标记非关键失败为 TODO |

---

## 🎓 技术债务与未来扩展

### 当前暂不实现（明确排除）
- ❌ **完整沙箱隔离**（Docker/进程隔离）：等用户明确需求
- ❌ **Starlark 规则语言**：Python 配置文件足够
- ❌ **MCP 完整协议**：仅实现轻量适配层
- ❌ **分布式执行**：单机执行足够当前需求

### 未来可选扩展（Phase 6+）
- 🔮 **计划优化器**：自动调整步骤顺序以优化性能
- 🔮 **多模型集成**：同时支持 OpenAI/DeepSeek/Claude 并自动选择
- 🔮 **工具市场**：社区贡献的地球物理工具生态
- 🔮 **Web UI**：基于 Codex Cloud 的 Web 版本

---

## 📞 联系与支持

如有问题，请参考：
- GeoWorld 项目文档：`CLAUDE.md`
- Codex 官方 Discord：https://discord.gg/openai

**任务书版本**：v1.0.0
**最后更新**：2025-01-XX（待填写实际日期）
