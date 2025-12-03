# GeoWorld V2 Evaluation Report

**Generated**: 2025-11-21 18:08:53
**Total Queries**: 50
**K Values**: [1, 3, 5]

---

## Overall Performance

| Metric | Value |
|--------|-------|
| avg_average_precision | 0.6267 |
| avg_hit_rate | 0.8200 |
| avg_mrr | 0.6450 |
| avg_ndcg_at_1 | 0.4800 |
| avg_ndcg_at_3 | 0.5709 |
| avg_ndcg_at_5 | 0.6051 |
| avg_precision_at_1 | 0.4400 |
| avg_precision_at_3 | 0.2467 |
| avg_precision_at_5 | 0.1680 |
| avg_recall_at_1 | 0.4867 |
| avg_recall_at_3 | 0.7233 |
| avg_recall_at_5 | 0.8000 |
| map | 0.6267 |
| max_average_precision | 1.0000 |
| max_hit_rate | 1.0000 |
| max_mrr | 1.0000 |
| max_ndcg_at_1 | 1.0000 |
| max_ndcg_at_3 | 1.0000 |
| max_ndcg_at_5 | 1.0000 |
| max_precision_at_1 | 1.0000 |
| max_precision_at_3 | 0.6667 |
| max_precision_at_5 | 0.6000 |
| max_recall_at_1 | 1.0000 |
| max_recall_at_3 | 1.0000 |
| max_recall_at_5 | 1.0000 |
| min_average_precision | 0.0000 |
| min_hit_rate | 0.0000 |
| min_mrr | 0.0000 |
| min_ndcg_at_1 | 0.0000 |
| min_ndcg_at_3 | 0.0000 |
| min_ndcg_at_5 | 0.0000 |
| min_precision_at_1 | 0.0000 |
| min_precision_at_3 | 0.0000 |
| min_precision_at_5 | 0.0000 |
| min_recall_at_1 | 0.0000 |
| min_recall_at_3 | 0.0000 |
| min_recall_at_5 | 0.0000 |
| overall_hit_rate | 0.8200 |

---

## Performance by Category

| Category | Count | P@1 | R@3 | MRR | Hit Rate |
|----------|-------|-----|-----|-----|----------|
| ambiguous | 1 | 0.00% | 100.00% | 1.000 | 100.00% |
| context_dependent | 1 | 0.00% | 100.00% | 1.000 | 100.00% |
| data_processing | 10 | 70.00% | 70.00% | 0.700 | 70.00% |
| gravity | 8 | 100.00% | 93.75% | 1.000 | 100.00% |
| knowledge | 11 | 27.27% | 45.45% | 0.386 | 54.55% |
| none | 2 | 0.00% | 100.00% | 1.000 | 100.00% |
| seismic | 16 | 25.00% | 72.92% | 0.500 | 93.75% |
| unsupported | 1 | 0.00% | 100.00% | 1.000 | 100.00% |

---

## Performance by Difficulty

| Difficulty | Count | P@1 | R@3 | MRR | Hit Rate |
|------------|-------|-----|-----|-----|----------|
| easy | 24 | 50.00% | 79.17% | 0.656 | 91.67% |
| edge | 5 | 0.00% | 100.00% | 1.000 | 100.00% |
| hard | 1 | 100.00% | 66.67% | 1.000 | 100.00% |
| medium | 20 | 45.00% | 57.50% | 0.525 | 65.00% |

---

## Failed Queries (No Hits)

### Query 5: 布格重力异常是怎么计算的...
- **Expected**: ['query_geophysical_knowledge']
- **Recommended**: ['gravity_field_modeling']

### Query 13: 计算反射波时距曲线...
- **Expected**: ['seismic_forward_modeling']
- **Recommended**: ['query_geophysical_knowledge']

### Query 22: 地震勘探中的多次波问题...
- **Expected**: ['query_geophysical_knowledge']
- **Recommended**: ['simulate_seismic_cmp_gather', 'apply_nmo_correction', 'seismic_forward_modeling']

### Query 26: 去除数据中的线性趋势...
- **Expected**: ['geophysical_data_processing']
- **Recommended**: ['query_geophysical_knowledge']

### Query 28: 压制数据中的噪声...
- **Expected**: ['geophysical_data_processing']
- **Recommended**: ['query_geophysical_knowledge']

### Query 37: 地球物理数据处理的常用方法有哪些...
- **Expected**: ['query_geophysical_knowledge']
- **Recommended**: ['geophysical_data_processing']

### Query 38: CMP道集的概念和用途...
- **Expected**: ['query_geophysical_knowledge']
- **Recommended**: ['simulate_seismic_cmp_gather', 'apply_nmo_correction', 'seismic_forward_modeling']

### Query 40: 层状介质的波场特征...
- **Expected**: ['query_geophysical_knowledge']
- **Recommended**: ['simulate_seismic_cmp_gather', 'apply_nmo_correction', 'seismic_forward_modeling']

### Query 45: 综合分析地震数据质量...
- **Expected**: ['geophysical_data_processing', 'visualize_seismic_gather']
- **Recommended**: ['simulate_seismic_cmp_gather', 'apply_nmo_correction', 'seismic_forward_modeling']
