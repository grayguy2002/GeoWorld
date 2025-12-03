# NMO Evaluation 驱动的 TDD 实施计划

## 🎯 总体策略

采用 **测试驱动开发（TDD）** 方法，以 **NMO（Normal Moveout）校正**作为第一个 evaluation 案例，驱动 GeoWorld V2 知识库和工具库的构建。

---

## 📊 为什么选择 NMO 校正？

### ✅ 完美的测试案例

| 特点 | NMO 校正的优势 |
|------|---------------|
| **需要专业知识** | ✅ 涉及地震波传播理论、双曲线时距关系、速度分析 |
| **代码实现简单** | ✅ 核心公式：`t = sqrt(t0² + x²/v²)`，易于实现 |
| **知识+工具结合** | ✅ 既需要理论理解，又需要数值计算 |
| **基础且重要** | ✅ 地震数据处理的第一步，应用广泛 |
| **权威资源丰富** | ✅ SEG Wiki、GitHub 教程、学术文献 |
| **可评估性强** | ✅ 有明确的成功标准（同相轴是否拉平） |

### 📚 权威来源

- **pinga-lab/nmo-tutorial** (GitHub) - SEG 认可的教程
- **SEG Wiki** - 业界标准参考
- **nvinard/seismicToolBox** - Python 实现参考
- **ttcrpy** - 专业射线追踪库

---

## 🗂️ 已创建的文档

### 1. `eval_nmo_knowledge_requirements.md`
**内容**：定义了 6 个核心知识条目

| ID | 类型 | 标题 |
|----|------|------|
| nmo_theory_001 | Theory | NMO 基础理论 |
| velocity_analysis_001 | Method | 速度分析方法 |
| nmo_stretch_001 | Best Practice | 拉伸畸变处理 |
| nmo_algorithm_001 | Algorithm | NMO 校正算法 |
| nmo_case_land_001 | Case Study | 陆上地震案例 |
| nmo_workflow_template_001 | Code Template | 完整工作流模板 |

### 2. `eval_nmo_tool_requirements.md`
**内容**：定义了 5 个工具

| 优先级 | 工具名称 | 功能 |
|--------|---------|------|
| P0 | simulate_seismic_cmp_gather | 生成模拟地震数据 |
| P0 | apply_nmo_correction | 执行 NMO 校正 |
| P0 | visualize_seismic_gather | 可视化地震道集 |
| P1 | evaluate_nmo_quality | 评估校正质量 |
| P2 | velocity_spectrum_analysis | 速度谱分析 |

### 3. `eval_nmo_test.py`
**内容**：完整的 evaluation 测试套件

| Test ID | 测试名称 | 测试重点 |
|---------|---------|---------|
| nmo_001_theory | 理论知识查询 | 知识库检索 |
| nmo_002_simulation | 数据模拟任务 | 工具执行 |
| nmo_003_correction | NMO 校正执行 | 工具组合 |
| nmo_004_complex | 复杂综合任务 | 端到端流程 |
| nmo_005_troubleshooting | 问题诊断任务 | 专业能力 |

---

## 🚀 实施步骤（TDD 循环）

### Phase 1: Red（编写测试，预期失败）✅ 已完成

**目标**：创建 evaluation 测试框架

**产出**：
- ✅ `eval_nmo_test.py` - 5 个测试用例
- ✅ `eval_nmo_knowledge_requirements.md` - 知识需求规格
- ✅ `eval_nmo_tool_requirements.md` - 工具需求规格

**状态**：已完成，当前运行测试会失败（因为工具和知识尚未实现）

---

### Phase 2: Green（实现功能，让测试通过）⏳ 进行中

#### Step 2.1: 实现知识库内容（1-2天）

**任务清单**：
- [ ] 在 `knowledge_base.py` 中添加 6 个知识条目
- [ ] 实现知识库初始化函数
- [ ] 测试知识检索功能

**实现代码**：
```python
# src/react_agent/knowledge_base.py

def initialize_nmo_knowledge(db: KnowledgeDatabase):
    """初始化 NMO 相关知识"""

    # 1. NMO 理论
    nmo_theory = TheoryKnowledge(
        id="nmo_theory_001",
        title="正常时差校正（NMO）原理",
        type=KnowledgeType.THEORY,
        domain=GeophysicalDomain.SEISMIC,
        tags=["NMO", "时差校正", "双曲线时距"],
        summary="NMO 校正通过消除炮检距对反射波到时的影响...",
        content="""详细内容...""",
        physics_principles=["费马原理", "惠更斯原理"],
        mathematical_formulation="t(x) = sqrt(t₀² + x²/v²)",
        assumptions=["水平层状介质", "小炮检距"],
        limitations=["不适用于复杂构造", "速度横向变化大时失效"]
    )

    # 2-6. 其他知识条目...

    # 存储所有知识
    knowledge_entries = [nmo_theory, ...]
    for entry in knowledge_entries:
        db.store_knowledge(entry)
```

**验证方式**：
```bash
python -c "from react_agent.knowledge_base import setup_geoworld_knowledge_base; kb = setup_geoworld_knowledge_base(); print('知识库初始化成功')"
```

---

#### Step 2.2: 实现知识库工具（半天）

**任务清单**：
- [ ] 创建 `tools_knowledge.py`
- [ ] 实现 `query_geophysical_knowledge` 工具
- [ ] 集成到 `ALL_GEOPHYSICS_TOOLS`

**实现代码**：
```python
# src/react_agent/tools_knowledge.py

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

class KnowledgeQueryInput(BaseModel):
    query: str = Field(description="查询问题")
    domain: str = Field(description="领域", default="general")

async def query_geophysical_knowledge(query: str, domain: str = "general") -> str:
    kb = get_knowledge_base()
    result = await kb.query_for_agent(query, {'method_type': domain})
    return json.dumps({"status": "success", "knowledge": result})

KNOWLEDGE_TOOL = StructuredTool.from_function(
    func=query_geophysical_knowledge,
    name="query_geophysical_knowledge",
    description="查询地球物理专业知识库...",
    args_schema=KnowledgeQueryInput,
    coroutine=query_geophysical_knowledge
)
```

**验证方式**：
```bash
python3 eval_nmo_test.py --test nmo_001_theory
```

---

#### Step 2.3: 实现 P0 工具（2-3天）

**任务清单**：
- [ ] `simulate_seismic_cmp_gather` - 数据模拟
- [ ] `apply_nmo_correction` - NMO 校正
- [ ] `visualize_seismic_gather` - 可视化

**实现优先级**：
1. **simulate_seismic_cmp_gather** (最基础)
   - 输入：速度模型、反射层深度、炮检距范围
   - 输出：模拟地震道集 + 元数据
   - 核心算法：双曲线时距 + 雷克子波

2. **apply_nmo_correction** (核心功能)
   - 输入：地震数据、NMO 速度、拉伸阈值
   - 输出：校正后数据 + 质量指标
   - 核心算法：时间校正 + 插值重采样

3. **visualize_seismic_gather** (必需可视化)
   - 输入：地震数据、显示参数
   - 输出：可视化图像
   - 核心算法：Matplotlib 绘图

**实现模板**：
```python
# src/react_agent/tools_extended.py

def simulate_seismic_cmp_gather(
    velocity_model: str,
    reflector_depths: str,
    offset_range: str,
    sample_rate: float = 4.0,
    dominant_frequency: float = 30.0
) -> str:
    """生成模拟 CMP 道集"""
    try:
        # 1. 解析参数
        velocities = [float(v) for v in velocity_model.split(',')]
        depths = [float(d) for d in reflector_depths.split(',')]
        x_start, x_end, x_step = map(float, offset_range.split(','))

        # 2. 生成数据
        offsets = np.arange(x_start, x_end + x_step, x_step)
        dt = sample_rate / 1000  # ms to s
        n_samples = int(2.0 / dt)
        time = np.arange(n_samples) * dt

        data = np.zeros((len(offsets), n_samples))

        # 3. 添加反射事件
        for depth, vel in zip(depths, velocities):
            t0 = 2 * depth / vel  # 零炮检距时间
            for i, x in enumerate(offsets):
                t = np.sqrt(t0**2 + (x/vel)**2)  # 双曲线时距
                sample_idx = int(t / dt)
                if sample_idx < n_samples:
                    # 添加雷克子波
                    wavelet = generate_ricker_wavelet(dominant_frequency, dt, 50)
                    start_idx = max(0, sample_idx - 25)
                    end_idx = min(n_samples, sample_idx + 25)
                    wavelet_slice = wavelet[:end_idx - start_idx]
                    data[i, start_idx:end_idx] += wavelet_slice

        # 4. 可视化
        fig = plot_seismic_gather(data, time, offsets)
        plot_path = save_plot(fig, "cmp_gather_simulated")

        # 5. 返回结果
        return json.dumps({
            "status": "success",
            "data_shape": data.shape,
            "metadata": {...},
            "visualization": str(plot_path),
            "interpretation": "..."
        })

    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})
```

**验证方式**：
```bash
# 单元测试
pytest tests/test_nmo_tools.py

# 集成测试
python3 eval_nmo_test.py --test nmo_002_simulation
```

---

#### Step 2.4: 实现 P1 工具（1-2天）

**任务清单**：
- [ ] `evaluate_nmo_quality` - 质量评估

**验证方式**：
```bash
python3 eval_nmo_test.py --test nmo_003_correction
```

---

#### Step 2.5: 端到端测试（1天）

**任务清单**：
- [ ] 运行完整测试套件
- [ ] 确保所有 5 个测试用例通过
- [ ] 修复发现的问题

**验证方式**：
```bash
python3 eval_nmo_test.py  # 运行全部测试
```

**成功标准**：
- ✅ 5/5 测试用例通过
- ✅ 通过率 100%
- ✅ Agent 能够正确理解任务
- ✅ Agent 能够选择正确的工具
- ✅ Agent 提供专业的解释

---

### Phase 3: Refactor（重构优化）⏳ 后续

**目标**：在测试通过的基础上优化实现

**任务清单**：
- [ ] 代码重构和模块化
- [ ] 性能优化（向量化计算）
- [ ] 错误处理增强
- [ ] 添加更多边界测试
- [ ] 文档完善

---

## 📈 预期成果

### 完成 Phase 2 后，我们将拥有：

1. **完整的知识库**
   - 6+ 条 NMO 相关知识
   - 可扩展的知识检索机制
   - 知识查询工具集成到 ReAct

2. **完整的工具库**
   - 3个 P0 工具（模拟、校正、可视化）
   - 1个 P1 工具（质量评估）
   - 工具无缝集成到 LangGraph

3. **验证的 Evaluation**
   - 5个测试用例全部通过
   - 量化的质量指标
   - 可复现的测试流程

4. **可扩展的架构**
   - TDD 方法论验证
   - 清晰的扩展路径
   - 为下一个 eval 做好准备

---

## 🎓 学习价值

通过这个 NMO evaluation，我们验证了：

### ✅ 架构设计
- ✅ 知识库作为工具的可行性
- ✅ ReAct 循环的有效性
- ✅ LangGraph 的灵活性

### ✅ 工程实践
- ✅ TDD 驱动开发的价值
- ✅ Evaluation 先行的重要性
- ✅ 模块化设计的优势

### ✅ 领域能力
- ✅ 地震勘探专业知识
- ✅ 科学计算工程实现
- ✅ Agent 在专业领域的应用

---

## 🔄 迭代计划

### 短期（1-2周）
- [ ] 完成 Phase 2（让测试通过）
- [ ] 运行完整 evaluation
- [ ] 生成评估报告

### 中期（3-4周）
- [ ] 添加更多 NMO 相关知识（速度谱、AVO等）
- [ ] 实现 P2 工具（velocity_spectrum_analysis）
- [ ] 扩展测试用例（更复杂场景）

### 长期（2-3个月）
- [ ] 设计第二个 eval（重力/磁法）
- [ ] 复制 TDD 流程
- [ ] 建立完整的 evaluation 体系

---

## 🚀 立即开始

**下一步行动**：
```bash
# 1. 查看当前测试状态（预期失败）
cd /mnt/c/Users/盖/Desktop/Projects/MAS/GeoWorld/v2
python3 eval_nmo_test.py

# 2. 开始实现 Step 2.1（知识库）
# 编辑 src/react_agent/knowledge_base.py
# 添加 initialize_nmo_knowledge() 函数

# 3. 验证知识库
python3 -c "from react_agent.knowledge_base import setup_geoworld_knowledge_base; kb = setup_geoworld_knowledge_base()"

# 4. 继续 Step 2.2、2.3...
```

---

## 📚 参考资源

### GitHub 仓库
- https://github.com/pinga-lab/nmo-tutorial
- https://github.com/nvinard/seismicToolBox
- https://github.com/groupeLIAMG/ttcr

### 学术资源
- SEG Wiki: https://wiki.seg.org/
- Yilmaz, O. (2001). Seismic Data Analysis
- Sheriff, R. E. (2002). Encyclopedic Dictionary

### 在线教程
- PyLops NMO tutorial
- ObsPy seismic processing examples

---

## ✅ 总结

这个 **NMO Evaluation 驱动的 TDD 实施计划**提供了：

1. **清晰的目标** - 让 5 个测试用例通过
2. **详细的路线图** - 从知识库到工具库到测试
3. **可衡量的成功标准** - 100% 测试通过率
4. **可复制的方法论** - 为未来的 eval 提供模板

**现在，让我们开始实施！🚀**
