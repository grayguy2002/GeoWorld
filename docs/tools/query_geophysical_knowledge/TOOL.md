# 地球物理知识查询 / Geophysical Knowledge Query

> **ID**: `query_geophysical_knowledge`
> **Category**: knowledge
> **Version**: 1.0.0
> **Difficulty Level**: * (1/5)
> **Computational Cost**: Low (< 1s)

## Overview

查询地球物理学相关的专业知识和概念解释

地球物理知识库查询工具提供专业知识检索。
    涵盖内容：
    - 地震学基础理论
    - 重磁勘探方法
    - 数据处理技术
    - 解释方法

    帮助用户快速获取专业知识。

## Physical Basis

- (基于经验方法)

## Mathematical Formulation

(无显式数学公式)

## Parameters

| Parameter | Type | Required | Description | Default |
|-----------|------|----------|-------------|---------|
| `query` | `str` | Yes | 查询问题 | - |
| `category` | `str` | No | 知识类别: 'seismic', 'gravity', 'magnetic', 'general' | 'general' |

## Output Format


```json
{
  "status": "success",
  "query": "原始查询",
  "answer": "知识库返回的答案",
  "related_topics": [...],
  "confidence": float
}
```


## Usage Examples

### Example 1: 查询NMO概念

**Use Case**: 概念学习

**Parameters**:
```python
query="什么是NMO校正"
```

**Expected Output**: 相关知识解释


## Assumptions and Limitations

### Assumptions

- (无特殊假设)

### Limitations

- (无已知限制)

## Dependencies

**Required:**
- (无额外依赖)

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
