# 地震道集可视化 / Seismic Gather Visualization

> **ID**: `visualize_seismic_gather`
> **Category**: visualization
> **Version**: 1.0.0
> **Difficulty Level**: * (1/5)
> **Computational Cost**: Low (< 1s)

## Overview

可视化地震道集数据的多种显示方式

地震道集可视化工具提供专业的地震数据显示。
    支持的显示方式：
    - 波形显示(Wiggle)
    - 密度显示
    - 波形+密度叠加

    帮助地球物理学家分析地震数据特征。

## Physical Basis

- (基于经验方法)

## Mathematical Formulation

(无显式数学公式)

## Parameters

| Parameter | Type | Required | Description | Default |
|-----------|------|----------|-------------|---------|
| `seismic_data` | `str` | No | 地震数据(JSON或'use_previous') | 'use_previous' |
| `display_type` | `str` | No | 显示类型: 'wiggle', 'image', 'both' | 'both' |
| `title` | `str` | No | 图像标题 | 'Seismic Gather' |
| `clip_percentile` | `float` | No | 振幅裁剪百分位 | 99 |

## Output Format


```json
{
  "status": "success",
  "visualization": "/path/to/plot.png",
  "display_info": {
    "display_type": "wiggle|image|both",
    "num_traces": int,
    "time_range": [start, end]
  }
}
```


## Usage Examples

### Example 1: 波形显示

**Use Case**: 数据质量检查

**Parameters**:
```python
display_type="wiggle"
trace_spacing=1
```

**Expected Output**: 道集可视化图


## Assumptions and Limitations

### Assumptions

- (无特殊假设)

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
