# 地震正演模拟 / Seismic Forward Modeling

> **ID**: `seismic_forward_modeling`
> **Category**: seismic
> **Version**: 1.0.0
> **Difficulty Level**: ** (2/5)
> **Computational Cost**: Medium (1-10s)

## Overview

基于射线理论的地震波形正演计算，生成合成地震记录和时距曲线

地震正演模拟工具实现了基于射线理论的简化地震波传播正演。
    主要功能包括：
    - 层状介质中的P波传播模拟
    - 反射波时距关系计算
    - 合成地震记录生成
    - 可视化时距曲线和地震剖面

    适用于教学演示、速度模型验证和正演建模研究。

## Physical Basis

- 射线理论
- 双曲线时距关系
- NMO方程

## Mathematical Formulation


```
t(x) = sqrt(t0^2 + x^2/v_rms^2)
```


## Parameters

| Parameter | Type | Required | Description | Default |
|-----------|------|----------|-------------|---------|
| `velocity_model` | `str` | Yes | 速度模型描述 (层状模型格式: 'layer1_vel,layer2_vel,...') | - |
| `source_depth` | `float` | No | 震源深度(km) | 1.0 |
| `receiver_depth` | `float` | No | 接收器深度(km) | 0.0 |
| `offset_range` | `str` | No | 炮检距范围(km) '起始,结束,间隔' | '0,5,0.1' |
| `dominant_frequency` | `float` | No | 主频(Hz) | 30.0 |
| `time_length` | `float` | No | 记录长度(s) | 2.0 |

## Output Format


```json
{
  "status": "success",
  "computation_type": "seismic_forward_modeling",
  "parameters": { ... },  // 输入参数回显
  "results": {
    "travel_times": [...],      // 旅行时数组
    "offsets": [...],           // 炮检距数组
    "synthetic_data_shape": [n_traces, n_samples],
    "time_axis_info": { "dt": 0.001, "nt": 2000, "max_time": 2.0 }
  },
  "visualization": "/path/to/plot.png",
  "interpretation": "结果解释文本"
}
```


## Usage Examples

### Example 1: 简单三层模型正演

**Use Case**: 教学演示

**Parameters**:
```python
velocity_model="2000,3000,4000"
source_depth=1.0
offset_range="0,5,0.1"
```

**Expected Output**: 合成地震记录和时距曲线图


## Assumptions and Limitations

### Assumptions

- 水平层状介质
- 小炮检距近似

### Limitations

- 不适用于复杂构造
- 不考虑多次波

## Dependencies

**Required:**
- numpy
- matplotlib

**Optional:**
- (无可选依赖)

## Quality Metrics

- 时距曲线拟合度
- 合成记录质量

## References


- Telford, W.M., Geldart, L.P., Sheriff, R.E. (1990). Applied Geophysics. Cambridge University Press.
- Sheriff, R.E., Geldart, L.P. (1995). Exploration Seismology. Cambridge University Press.
- Blakely, R.J. (1996). Potential Theory in Gravity and Magnetic Applications. Cambridge University Press.


## Related Tools

- (无直接相关工具)

---

*Document generated from tool metadata on 2025-11-21 17:57:39*
