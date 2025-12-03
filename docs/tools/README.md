# GeoWorld V2 Tools Documentation

## Overview

This directory contains documentation for 7 geophysical tools available in GeoWorld V2.

## Tools by Category

### data_processing

- [地球物理数据处理](./geophysical_data_processing/TOOL.md) - 提供滤波、归一化、去趋势等常用数据处理功能

### gravity

- [重力场正演计算](./gravity_field_modeling/TOOL.md) - 计算不同几何体(球体、圆柱体、棱柱体)的重力异常响应

### knowledge

- [地球物理知识查询](./query_geophysical_knowledge/TOOL.md) - 查询地球物理学相关的专业知识和概念解释

### seismic

- [地震正演模拟](./seismic_forward_modeling/TOOL.md) - 基于射线理论的地震波形正演计算，生成合成地震记录和时距曲线
- [地震CMP道集模拟](./simulate_seismic_cmp_gather/TOOL.md) - 模拟共中心点(CMP)地震道集数据
- [NMO动校正](./apply_nmo_correction/TOOL.md) - 应用正常时差(NMO)动校正到地震道集

### visualization

- [地震道集可视化](./visualize_seismic_gather/TOOL.md) - 可视化地震道集数据的多种显示方式

## Quick Reference

| Tool ID | Name | Category | Difficulty |
|---------|------|----------|------------|
| `seismic_forward_modeling` | 地震正演模拟 | seismic | 2/5 |
| `gravity_field_modeling` | 重力场正演计算 | gravity | 3/5 |
| `geophysical_data_processing` | 地球物理数据处理 | data_processing | 2/5 |
| `simulate_seismic_cmp_gather` | 地震CMP道集模拟 | seismic | 3/5 |
| `apply_nmo_correction` | NMO动校正 | seismic | 3/5 |
| `visualize_seismic_gather` | 地震道集可视化 | visualization | 1/5 |
| `query_geophysical_knowledge` | 地球物理知识查询 | knowledge | 1/5 |

## Document Template

See [TEMPLATE.md](./TEMPLATE.md) for the documentation template structure.

---

*Generated on 2025-11-21 17:57:39*