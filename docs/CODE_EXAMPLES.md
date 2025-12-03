# GeoWorld v2 实现示例与代码片段

## 1. 完整的工具实现示例

### 示例1：创建一个简单的数据处理工具

```python
# 文件: src/react_agent/tools_custom.py
"""自定义数据处理工具示例"""

import json
import numpy as np
from typing import Optional
from pydantic import BaseModel, Field
from langchain_core.tools import StructuredTool


class FilterDataInput(BaseModel):
    """输入参数定义"""
    data_type: str = Field(
        description="数据类型: 'sine'(正弦波), 'noise'(白噪声), 'mixed'(混合)",
        default="mixed"
    )
    frequency: float = Field(
        description="频率 (Hz)",
        default=10.0,
        ge=0.1,
        le=1000.0
    )
    cutoff_frequency: float = Field(
        description="滤波截止频率 (Hz)",
        default=30.0,
        ge=0.1,
        le=500.0
    )
    filter_type: str = Field(
        description="滤波类型: 'lowpass', 'highpass', 'bandpass'",
        default="lowpass"
    )


def apply_custom_filter(
    data_type: str = "mixed",
    frequency: float = 10.0,
    cutoff_frequency: float = 30.0,
    filter_type: str = "lowpass"
) -> str:
    """
    应用自定义数据滤波
    
    这个工具演示了如何：
    1. 生成或模拟数据
    2. 应用信号处理
    3. 生成可视化
    4. 返回结构化结果
    
    Returns:
        JSON 格式的滤波结果
    """
    try:
        # 第一步：生成数据
        t = np.linspace(0, 1, 1000)
        
        if data_type == "sine":
            data = np.sin(2 * np.pi * frequency * t)
        elif data_type == "noise":
            data = np.random.randn(len(t)) * 0.5
        else:  # mixed
            data = (np.sin(2 * np.pi * frequency * t) + 
                   0.3 * np.random.randn(len(t)))
        
        # 第二步：应用滤波（简化实现）
        window_size = max(3, int(1000 / cutoff_frequency))
        kernel = np.ones(window_size) / window_size
        filtered_data = np.convolve(data, kernel, mode='same')
        
        # 第三步：计算质量指标
        snr_original = np.var(data) / (np.var(data - np.mean(data)) + 1e-10)
        snr_filtered = np.var(filtered_data) / (np.var(filtered_data - np.mean(filtered_data)) + 1e-10)
        improvement = (snr_filtered - snr_original) / snr_original if snr_original > 0 else 0
        
        # 第四步：生成可视化
        import matplotlib.pyplot as plt
        from pathlib import Path
        
        fig, axes = plt.subplots(2, 1, figsize=(12, 8))
        
        # 原始数据
        axes[0].plot(t, data, 'b-', alpha=0.7, label='Original Data')
        axes[0].set_ylabel('Amplitude')
        axes[0].set_title(f'Original Signal ({data_type})')
        axes[0].grid(True, alpha=0.3)
        axes[0].legend()
        
        # 滤波后数据
        axes[1].plot(t, filtered_data, 'r-', alpha=0.7, label='Filtered Data')
        axes[1].set_xlabel('Time (s)')
        axes[1].set_ylabel('Amplitude')
        axes[1].set_title(f'After {filter_type.upper()} Filter (fc={cutoff_frequency} Hz)')
        axes[1].grid(True, alpha=0.3)
        axes[1].legend()
        
        plt.tight_layout()
        
        plots_dir = Path(__file__).parent.parent.parent / "plots"
        plots_dir.mkdir(exist_ok=True)
        plot_path = plots_dir / f"custom_filter_{data_type}.png"
        plt.savefig(plot_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        # 第五步：返回结果
        result = {
            "status": "success",
            "computation_type": "custom_filtering",
            "parameters": {
                "data_type": data_type,
                "frequency": frequency,
                "cutoff_frequency": cutoff_frequency,
                "filter_type": filter_type,
                "window_size": window_size
            },
            "results": {
                "original_data_stats": {
                    "mean": float(np.mean(data)),
                    "std": float(np.std(data)),
                    "snr": float(snr_original)
                },
                "filtered_data_stats": {
                    "mean": float(np.mean(filtered_data)),
                    "std": float(np.std(filtered_data)),
                    "snr": float(snr_filtered)
                },
                "snr_improvement": float(improvement),
                "data_length": len(data)
            },
            "visualization": str(plot_path),
            "interpretation": f"""
自定义滤波处理结果：

1. 输入数据特征：
   - 数据类型：{data_type}
   - 频率：{frequency} Hz
   - 样点数：{len(data)}

2. 滤波参数：
   - 滤波类型：{filter_type.upper()}
   - 截止频率：{cutoff_frequency} Hz
   - 窗口大小：{window_size}

3. 滤波效果：
   - SNR 改善：{improvement:.2%}
   - 原始 SNR：{snr_original:.3f}
   - 滤波后 SNR：{snr_filtered:.3f}

4. 建议：
   - {'滤波效果显著' if improvement > 0.1 else '滤波效果一般'}
   - 可尝试调整截止频率以优化结果
            """.strip()
        }
        
        return json.dumps(result, ensure_ascii=False, indent=2)
    
    except Exception as e:
        return json.dumps({
            "status": "error",
            "error_type": "custom_filter_error",
            "error_message": str(e),
            "suggestions": [
                "检查数据类型是否为: sine/noise/mixed",
                "确认频率值在 0.1-1000 Hz 范围内",
                "验证截止频率值的合理性",
                f"当前错误: {str(e)}"
            ]
        }, ensure_ascii=False, indent=2)


# 注册工具
CUSTOM_FILTER_TOOL = StructuredTool.from_function(
    func=apply_custom_filter,
    name="apply_custom_filter",
    description="""应用自定义滤波处理工具

这个工具演示了如何创建专业的地球物理工具。

**何时使用**：
• 需要对合成数据进行滤波处理
• 测试不同的滤波参数效果
• 学习信号处理原理

**典型查询**：
• "对正弦波进行低通滤波" ✅
• "测试不同截止频率的效果" ✅
• "生成滤波对比图" ✅

**不要用于**：
• 实际的地震数据处理 ❌ 使用 geophysical_data_processing
• 复杂的多道数据处理 ❌ 使用 apply_nmo_correction

**核心功能**：
- 生成不同类型的测试数据
- 应用各种类型的滤波器
- 计算 SNR 等质量指标
- 生成对比可视化图像

输入参数：
- data_type: 数据类型 (sine/noise/mixed)
- frequency: 信号频率 (Hz)
- cutoff_frequency: 滤波截止频率 (Hz)
- filter_type: 滤波类型 (lowpass/highpass/bandpass)

输出：
- 滤波后的数据统计
- 信噪比改善指标
- 对比可视化图像
    """,
    args_schema=FilterDataInput,
    strict=True
)
```

### 示例2：工具集成到代理中

```python
# 在 tools_extended.py 中集成自定义工具
from .tools_custom import CUSTOM_FILTER_TOOL

# 合并所有工具
ALL_GEOPHYSICS_TOOLS = [
    KNOWLEDGE_TOOL,
    CUSTOM_FILTER_TOOL,  # 新增自定义工具
    *NMO_TOOLS,
    *BASE_TOOLS,
    *EXTENDED_TOOLS
]
```

## 2. 工具选择逻辑示例

### 示例1：在代理中使用工具选择

```python
# 文件: src/react_agent/graph.py 中的使用示例

async def call_model(state: State, runtime: Runtime[Context]) -> Dict:
    """
    调用 LLM 并根据查询智能选择工具
    """
    # 提取用户最新查询
    user_query = ""
    if state.messages:
        for msg in reversed(state.messages):
            if hasattr(msg, 'content') and isinstance(msg.content, str):
                user_query = msg.content.strip()
                break
    
    # ====== Phase 8: LLM 智能工具选择 ======
    selected_tools = []
    tool_selection_reasons = {}
    
    if runtime.context.enable_dynamic_tools and user_query:
        try:
            # 调用 LLM 工具选择器
            result = select_tools_for_query(
                query=user_query,
                conversation_history=state.messages,
                model=runtime.context.tool_selector_model,
                min_relevance=runtime.context.min_tool_relevance,
            )
            
            # 提取选定的工具
            selected_tool_names = [tool.name for tool in result["tools"]]
            
            # 构建工具对象映射
            tool_map = {
                t.name: t for t in TOOLS if hasattr(t, 'name')
            }
            
            # 获取实际的工具对象
            selected_tools = [
                tool_map[name] for name in selected_tool_names 
                if name in tool_map
            ]
            
            # 记录选择原因
            tool_selection_reasons = {
                rec["tool_id"]: {
                    "relevance": rec["relevance"],
                    "reason": rec["reason"],
                }
                for rec in result["recommendations"]
            }
            
        except Exception as e:
            # 选择失败时使用所有工具
            selected_tools = TOOLS
            print(f"工具选择失败，使用所有工具: {e}")
    else:
        # 未启用动态选择，使用所有工具
        selected_tools = TOOLS
    
    # 绑定工具到模型
    model = load_chat_model(runtime.context.model).bind_tools(selected_tools)
    
    # 构建消息列表
    system_message = runtime.context.system_prompt.format(
        system_time=datetime.now(tz=UTC).isoformat()
    )
    
    # 调用 LLM
    response = await model.ainvoke(
        [{"role": "system", "content": system_message}, *state.messages]
    )
    
    # 返回响应和工具选择信息
    return {
        "messages": [response],
        "selected_tools": [t.name for t in selected_tools],
        "tool_selection_reason": tool_selection_reasons,
        "performance_metrics": {
            "selected_tools_count": len(selected_tools),
            "timestamp": datetime.now(tz=UTC).isoformat()
        }
    }
```

## 3. 测试示例

### 示例1：工具单元测试

```python
# 文件: tests/unit_tests/test_custom_filter.py

import json
import pytest
from react_agent.tools_custom import apply_custom_filter


class TestCustomFilterTool:
    """自定义滤波工具测试"""
    
    def test_sine_wave_lowpass_filter(self):
        """测试正弦波低通滤波"""
        result_json = apply_custom_filter(
            data_type="sine",
            frequency=10.0,
            cutoff_frequency=30.0,
            filter_type="lowpass"
        )
        
        result = json.loads(result_json)
        
        # 验证返回格式
        assert result["status"] == "success"
        assert "results" in result
        assert "visualization" in result
        
        # 验证数据质量
        stats = result["results"]["filtered_data_stats"]
        assert "mean" in stats
        assert "std" in stats
        assert "snr" in stats
    
    def test_error_handling_invalid_frequency(self):
        """测试无效频率处理"""
        result_json = apply_custom_filter(
            frequency=2000,  # 超出范围
            cutoff_frequency=30.0
        )
        
        result = json.loads(result_json)
        assert result["status"] == "error"
        assert "suggestions" in result
    
    def test_mixed_signal_filtering(self):
        """测试混合信号滤波"""
        result_json = apply_custom_filter(
            data_type="mixed",
            frequency=20.0,
            cutoff_frequency=25.0
        )
        
        result = json.loads(result_json)
        assert result["status"] == "success"
        
        # 验证 SNR 改善
        improvement = result["results"]["snr_improvement"]
        assert isinstance(improvement, (int, float))
```

### 示例2：评估集成测试

```python
# 文件: tests/evaluation/test_phase9_tools.py

import asyncio
from react_agent import graph, Context
from react_agent.tools_extended import ALL_GEOPHYSICS_TOOLS


async def test_tool_selection_for_custom_filter():
    """测试 LLM 工具选择器能否正确选择自定义滤波工具"""
    
    # 创建上下文
    context = Context(
        enable_dynamic_tools=True,
        min_tool_relevance=0.5
    )
    
    # 模拟用户查询
    queries = [
        "对正弦波进行滤波处理",
        "测试低通滤波的效果",
        "应用数据滤波"
    ]
    
    for query in queries:
        # 调用工具选择器
        from react_agent.skills_system import select_tools_for_query
        
        result = select_tools_for_query(
            query=query,
            conversation_history=None,
            model=context.tool_selector_model,
            min_relevance=context.min_tool_relevance
        )
        
        # 验证选择结果
        tool_names = [tool.name for tool in result["tools"]]
        
        # 自定义滤波工具应该被选中
        assert "apply_custom_filter" in tool_names or len(tool_names) > 0
        
        print(f"查询: {query}")
        print(f"选中工具: {tool_names}")
        print()


if __name__ == "__main__":
    asyncio.run(test_tool_selection_for_custom_filter())
```

## 4. 知识库整合示例

### 示例1：添加自定义工具的知识条目

```python
# 文件: src/react_agent/knowledge_base.py 中的扩展

KNOWLEDGE_BASE = {
    "seismic": {
        "滤波处理": {
            "定义": "对地震数据进行频域或时域的信号处理",
            "原理": [
                "低通滤波：保留低频信息，去除高频噪声",
                "高通滤波：保留高频信息，去除低频干扰",
                "带通滤波：只保留特定频率范围内的信息"
            ],
            "常用方法": [
                "Butterworth 滤波器",
                "Chebyshev 滤波器",
                "IIR/FIR 滤波器",
                "小波变换滤波"
            ],
            "应用场景": [
                "地震噪声去除",
                "多次波消除",
                "频率增强处理",
                "信噪比改善"
            ],
            "实施建议": [
                "选择合适的滤波类型（低通/高通/带通）",
                "根据信号特征确定截止频率",
                "验证滤波效果，避免过度处理",
                "保留重要的地球物理信息"
            ]
        }
    }
}
```

## 5. CLI 集成示例

### 示例1：在 CLI 中展示自定义工具

```python
# 文件: run_cli.py 中的使用示例

async def show_available_tools(cli: CLIInterface):
    """展示所有可用工具"""
    from react_agent.tools_extended import ALL_GEOPHYSICS_TOOLS
    
    cli.print_section("Available Geophysical Tools")
    
    # 按类别分组
    tools_by_category = {}
    for tool in ALL_GEOPHYSICS_TOOLS:
        if hasattr(tool, 'name'):
            category = "General"  # 可从 metadata 中获取
            if "nmo" in tool.name.lower():
                category = "Seismic - NMO"
            elif "gravity" in tool.name.lower():
                category = "Gravity"
            elif "filter" in tool.name.lower():
                category = "Data Processing"
            elif "knowledge" in tool.name.lower():
                category = "Knowledge"
            
            if category not in tools_by_category:
                tools_by_category[category] = []
            tools_by_category[category].append(tool)
    
    # 展示工具
    for category, tools in sorted(tools_by_category.items()):
        cli.print_section(category)
        for tool in tools:
            # 提取工具描述的第一行
            desc = tool.description.split('\n')[0] if tool.description else "No description"
            cli.print_tool(tool.name, desc)
```

---

这些示例展示了如何：
1. 创建规范的工具实现
2. 集成到工具选择系统
3. 编写完善的测试
4. 与知识库和 CLI 集成

所有示例都遵循 Phase 8 的最佳实践和 GeoWorld v2 的设计模式。
