# NMO动校正 / NMO Correction

> **ID**: `apply_nmo_correction`
> **Category**: seismic
> **Version**: 1.0.0
> **Difficulty Level**: *** (3/5)
> **Computational Cost**: Medium (1-10s)

## Overview

应用正常时差(NMO)动校正到地震道集

NMO动校正工具实现了地震数据处理中的关键步骤。
    主要功能：
    - 基于指定速度进行NMO校正
    - 校正前后对比
    - 支持多种速度模型

    是地震数据叠加前的必要处理步骤。

## Physical Basis

- 双曲线时距
- 速度分析

## Mathematical Formulation


```
t0 = sqrt(t^2 - x^2/v^2)
```


## Parameters

| Parameter | Type | Required | Description | Default |
|-----------|------|----------|-------------|---------|
| `cmp_data` | `str` | No | CMP数据(JSON或'use_previous'使用上一步结果) | 'use_previous' |
| `velocity` | `float` | No | NMO校正速度(m/s) | 2000 |
| `stretch_mute` | `float` | No | 拉伸切除阈值(百分比) | 30.0 |

## Output Format


```json
{
  "status": "success",
  "corrected_data": [[...]],    // 校正后的2D数据
  "correction_info": {
    "velocity_used": float,
    "stretch_mute_applied": bool,
    "muted_samples": int
  },
  "visualization": "/path/to/plot.png"
}
```


## Usage Examples

### Example 1: 标准NMO校正

**Use Case**: 地震数据叠加

**Parameters**:
```python
velocity=2000
apply_mute=True
```

**Expected Output**: 校正后的道集


## Assumptions and Limitations

### Assumptions

- 各向同性介质
- 水平层状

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
