# 重力场正演计算 / Gravity Field Modeling

> **ID**: `gravity_field_modeling`
> **Category**: gravity
> **Version**: 1.0.0
> **Difficulty Level**: *** (3/5)
> **Computational Cost**: Low (< 1s)

## Overview

计算不同几何体(球体、圆柱体、棱柱体)的重力异常响应

重力场正演工具基于重力位理论，计算各种几何体的重力异常。
    支持的异常体类型：
    - 球体模型（矿体、岩体）
    - 圆柱体模型（管道、矿脉）
    - 棱柱体模型（断层、地质体）

    提供重力异常曲线和地质模型剖面可视化。

## Physical Basis

- 万有引力定律
- 重力位理论

## Mathematical Formulation


```
Δg = G * M * z / r^3
```


## Parameters

| Parameter | Type | Required | Description | Default |
|-----------|------|----------|-------------|---------|
| `anomaly_body_type` | `str` | No | 异常体类型: 'sphere'(球体), 'cylinder'(圆柱体), 'prism'(棱柱体) | 'sphere' |
| `density_contrast` | `float` | No | 密度差(g/cm^3) | 0.5 |
| `body_depth` | `float` | No | 异常体埋深(m) | 100.0 |
| `body_size` | `str` | No | 异常体尺寸参数, 球体:'半径', 棱柱体:'长,宽,高' | '50' |
| `survey_line` | `str` | No | 测线范围(m) '起始,结束,间隔' | '-500,500,10' |
| `background_gravity` | `float` | No | 背景重力值(mGal) | 9780000.0 |

## Output Format


```json
{
  "status": "success",
  "computation_type": "gravity_field_modeling",
  "parameters": { ... },
  "results": {
    "x_positions": [...],       // 测点位置数组
    "gravity_anomaly": [...],   // 重力异常数组 (mGal)
    "max_anomaly": float,       // 最大异常值
    "min_anomaly": float,       // 最小异常值
    "anomaly_amplitude": float, // 异常幅度
    "anomaly_width_estimate": float  // 异常宽度估计
  },
  "visualization": "/path/to/plot.png",
  "interpretation": "结果解释文本"
}
```


## Usage Examples

### Example 1: 球体重力异常

**Use Case**: 矿体重力异常模拟

**Parameters**:
```python
anomaly_body_type="sphere"
density_contrast=0.5
body_depth=100.0
body_size="50"
```

**Expected Output**: 重力异常曲线和地质剖面图


## Assumptions and Limitations

### Assumptions

- 点质量或简单几何体近似

### Limitations

- 忽略地形影响
- 不考虑区域背景

## Dependencies

**Required:**
- numpy
- matplotlib

**Optional:**
- (无可选依赖)

## Quality Metrics

- (待定义)

## References

- Telford, W.M. et al. (1990). Applied Geophysics.

## Related Tools

- (无直接相关工具)

---

*Document generated from tool metadata on 2025-11-21 17:57:39*
