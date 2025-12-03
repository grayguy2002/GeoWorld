# 地震CMP道集模拟 / Seismic CMP Gather Simulation

> **ID**: `simulate_seismic_cmp_gather`
> **Category**: seismic
> **Version**: 1.0.0
> **Difficulty Level**: *** (3/5)
> **Computational Cost**: Medium (1-10s)

## Overview

模拟共中心点(CMP)地震道集数据

CMP道集模拟工具生成含有反射同相轴的合成地震道集。
    功能特点：
    - 多层反射界面模拟
    - 时距曲线生成
    - 叠加速度分析

    用于NMO校正和速度分析的测试数据生成。

## Physical Basis

- 射线理论
- NMO方程

## Mathematical Formulation

(无显式数学公式)

## Parameters

| Parameter | Type | Required | Description | Default |
|-----------|------|----------|-------------|---------|
| `num_traces` | `int` | No | 道数 | 24 |
| `offset_min` | `float` | No | 最小偏移距(m) | 100 |
| `offset_max` | `float` | No | 最大偏移距(m) | 2400 |
| `t0_values` | `str` | No | 零偏移距时间(ms), 逗号分隔 | '500,1000,1500' |
| `velocities` | `str` | No | 层速度(m/s), 逗号分隔 | '2000,2500,3000' |
| `dt` | `float` | No | 采样间隔(ms) | 2.0 |
| `nt` | `int` | No | 采样点数 | 1000 |

## Output Format


```json
{
  "status": "success",
  "cmp_data": [[...]],          // 2D地震数据数组
  "offsets": [...],             // 偏移距数组
  "time_axis": [...],           // 时间轴数组
  "metadata": {
    "num_traces": int,
    "num_samples": int,
    "dt_ms": float
  },
  "visualization": "/path/to/plot.png"
}
```


## Usage Examples

### Example 1: 标准CMP道集

**Use Case**: 速度分析

**Parameters**:
```python
num_traces=24
offset_min=100
offset_max=2400
velocity=2000
```

**Expected Output**: CMP道集图像


## Assumptions and Limitations

### Assumptions

- 水平层状介质

### Limitations

- (无已知限制)

## Dependencies

**Required:**
- numpy
- matplotlib

**Optional:**
- (无可选依赖)

## Quality Metrics

- (待定义)

## References


- Telford, W.M., Geldart, L.P., Sheriff, R.E. (1990). Applied Geophysics. Cambridge University Press.
- Sheriff, R.E., Geldart, L.P. (1995). Exploration Seismology. Cambridge University Press.
- Blakely, R.J. (1996). Potential Theory in Gravity and Magnetic Applications. Cambridge University Press.


## Related Tools

- (无直接相关工具)

---

*Document generated from tool metadata on 2025-11-21 17:57:39*
