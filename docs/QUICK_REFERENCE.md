# GeoWorld v2 工具系统快速参考指南

## 1. 工具位置速查表

| 工具名称 | 文件位置 | 类型 | 优先级 | 用途 |
|---------|--------|------|------|------|
| query_geophysical_knowledge | tools_knowledge.py | 知识查询 | 最高 | 专业知识查询 |
| simulate_seismic_cmp_gather | tools_nmo.py | NMO 专用 | 高 | 生成 CMP 道集 |
| apply_nmo_correction | tools_nmo.py | NMO 专用 | 高 | 执行 NMO 校正 |
| visualize_seismic_gather | tools_nmo.py | NMO 专用 | 高 | 地震数据可视化 |
| search | tools.py | 基础 | 低 | Web 搜索 |
| seismic_forward_modeling | tools_extended.py | 扩展 | 中 | 地震正演 |
| gravity_field_modeling | tools_extended.py | 扩展 | 中 | 重力异常计算 |
| geophysical_data_processing | tools_extended.py | 扩展 | 中 | 数据处理 |

## 2. 添加新工具的完整清单

### Step 1: 创建输入模型
```python
from pydantic import BaseModel, Field

class MyToolInput(BaseModel):
    param1: str = Field(description="参数描述")
    param2: float = Field(description="浮点数", default=1.0)
```

### Step 2: 实现工具函数
```python
def my_tool_function(param1: str, param2: float = 1.0) -> str:
    """
    工具功能描述
    
    Returns:
        JSON 字符串
    """
    try:
        # 实现逻辑
        result = {"status": "success", "data": {...}}
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({
            "status": "error",
            "error_message": str(e),
            "suggestions": ["建议1", "建议2"]
        }, ensure_ascii=False, indent=2)
```

### Step 3: 注册工具
```python
from langchain_core.tools import StructuredTool

MY_TOOLS = [
    StructuredTool.from_function(
        func=my_tool_function,
        name="my_tool",
        description="""详细描述...
        
⚠️ 关键说明

**何时使用**:
• 场景1
• 场景2

**典型查询**:
• "例子1" ✅
• "例子2" ✅

**不要用于**:
• "错误1" ❌ 使用 other_tool
• "错误2" ❌ 使用 another_tool
        """,
        args_schema=MyToolInput,
        strict=True
    )
]
```

### Step 4: 添加到工具列表
```python
# 在 tools_extended.py 底部
ALL_GEOPHYSICS_TOOLS = [KNOWLEDGE_TOOL] + NMO_TOOLS + BASE_TOOLS + EXTENDED_TOOLS + MY_TOOLS
```

### Step 5: 编写测试用例
```python
# 在 tests/evaluation/ 中
def test_my_tool():
    result = json.loads(my_tool_function("param1", 1.0))
    assert result["status"] == "success"
    assert "data" in result
```

## 3. 关键文件导航

### 代理核心
- **graph.py**: ReAct 对话图定义
  - `call_model()`: 调用 LLM + 工具选择逻辑
  
- **state.py**: 对话状态
  - `State.selected_tools`: 选中的工具列表
  - `State.performance_metrics`: 性能指标
  
- **context.py**: 运行时配置
  - `enable_dynamic_tools`: 启用 LLM 工具选择
  - `min_tool_relevance`: 相关性阈值

### 工具系统
- **tools_extended.py**: 工具整合点（导入所有工具并注册）
- **tools_nmo.py**: NMO 三件套 + 数据缓存机制
- **tools_knowledge.py**: 知识库查询接口
- **tools.py**: 基础搜索工具

### 技能系统
- **skills_system/llm_tool_selector.py**: LLM 工具选择器（Phase 8 核心）
- **skills_system/metadata.py**: 技能元数据模型
- **skills_system/registry.py**: 技能注册表

### CLI 和用户界面
- **cli_styles.py**: Codex 风格 CLI 组件
- **claude_code_style.py**: Claude Code 风格交互
- **run_cli.py**: CLI 应用入口

### 评估系统
- **tests/evaluation/eval_runner.py**: 评估运行器
- **tests/evaluation/metrics.py**: 评估指标

## 4. LLM 工具选择流程

```
用户输入 + 对话历史
    ↓
graph.py: call_model() 
    ├─ 检查 context.enable_dynamic_tools
    ├─ 调用 select_tools_for_query()
    │   ├─ LLMToolSelector._format_tools_catalog()
    │   ├─ LLMToolSelector._format_conversation_history()
    │   └─ LLM 调用（带 ToolSelectionResult schema）
    ├─ 过滤 relevance ≥ min_tool_relevance
    ├─ 绑定工具到 LLM 模型
    └─ 返回选择结果 + 性能指标
```

## 5. 返回值格式标准

所有工具都应返回 JSON 字符串：

```json
{
  "status": "success",
  "computation_type": "tool_type",
  "parameters": {...},
  "results": {...},
  "quality_metrics": {...},
  "visualization": "/path/to/plot.png",
  "interpretation": "人类可读的结果解释"
}
```

错误情况：

```json
{
  "status": "error",
  "error_type": "specific_type",
  "error_message": "错误信息",
  "suggestions": [
    "建议1",
    "建议2",
    "建议3"
  ]
}
```

## 6. 知识查询 vs 操作任务区分

### 知识查询（使用 query_geophysical_knowledge）
- "什么是 NMO 校正？"
- "重力异常怎么计算？"
- "地震波传播原理"
- "有哪些数据处理方法？"

### 操作任务（使用对应工具）
- "生成 CMP 道集" → simulate_seismic_cmp_gather
- "执行 NMO 校正" → apply_nmo_correction
- "计算重力异常" → gravity_field_modeling
- "对数据做滤波" → geophysical_data_processing

## 7. 配置参数速查

在 `context.py` 中配置：

```python
context = Context(
    # LLM 工具选择配置（Phase 8）
    enable_dynamic_tools=True,           # 启用智能选择
    tool_selector_model="gpt-4o-mini",  # 选择器使用的模型
    min_tool_relevance=0.6,              # 相关性阈值
    show_tool_recommendations=True,      # 展示选择过程
    show_performance_metrics=True,       # 展示性能指标
    
    # 代理主模型配置
    model="openai/gpt-4o-mini",
    system_prompt=...
)
```

## 8. 常用操作命令

### 运行 CLI
```bash
cd v2
python3 run_cli.py
# 或使用启动脚本
../start_geoworld.sh  (Linux/WSL2)
```

### 运行评估
```bash
python tests/evaluation/eval_runner.py
python tests/evaluation/eval_runner.py --output reports/eval_report.json
```

### 运行测试
```bash
pytest tests/
pytest tests/unit_tests/
pytest tests/integration_tests/
pytest tests/evaluation/
```

## 9. 错误排查

### 工具选择失败
检查：
1. `context.enable_dynamic_tools = True` 是否启用
2. `OPENAI_API_KEY` 是否设置
3. 工具描述是否清晰
4. `min_tool_relevance` 是否过高

### 工具执行失败
检查：
1. 输入参数格式是否正确
2. 是否提供了必需的参数
3. 工具函数的 try-except 是否完善
4. 返回值是否为有效的 JSON

### CLI 显示问题
检查：
1. 终端是否支持 ANSI 颜色（Linux/macOS/WSL2）
2. `TERM` 环境变量是否设置
3. 字体是否支持 emoji 字符

## 10. Phase 9 扩展点

1. **多模态输出**
   - 文件：tools_extended.py
   - 扩展：支持图像、视频、3D 模型输出

2. **工具链编排**
   - 文件：graph.py
   - 扩展：自动组合多个工具的工作流

3. **参数优化**
   - 文件：llm_tool_selector.py
   - 扩展：基于反馈自动调整参数

4. **知识融合**
   - 文件：tools_knowledge.py
   - 扩展：跨领域知识综合分析

5. **性能缓存**
   - 文件：context.py + graph.py
   - 扩展：智能缓存工具选择结果
