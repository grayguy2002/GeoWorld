# GeoWorld v2 Tool Retrieval Evaluation System

## 概述

这个评估系统用于测量GeoWorld v2工具检索系统的准确性，主要评估指标是**P@1（Precision at 1）**，即检索到的第一个工具是否是正确工具的比例。

## 文件结构

```
tests/evaluation/
├── README.md                           # 本文档
├── tool_retrieval_queries.json         # 评估查询数据集（40个查询）
├── evaluate_tool_retrieval.py          # 评估脚本
├── baseline_results.json               # 基线评估结果
└── optimized_results.json              # 优化后评估结果
```

## 评估数据集

### tool_retrieval_queries.json

包含40个精心设计的查询，覆盖所有9个工具。

**查询分布**：
- Model Builders (10个): density_model_builder (4) + velocity_model_loader (6)
- Wavefield Analysis (10个): seismic_trace_analyzer (5) + wavefield_snapshot_analyzer (5)
- Quality Control (10个): model_quality_checker (5) + simulation_quality_validator (5)
- Visualization (10个): velocity_model_plotter (5) + seismogram_plotter (5)

**查询难度**：Easy (简单) / Medium (中等) / Hard (困难)
**查询类型**：Direct (直接) / Implicit (隐含) / Ambiguous (模糊)

## 使用方法

### 1. 设置环境

```bash
export OPENAI_API_KEY="your-api-key-here"
cd /path/to/GeoWorld/v2
source .venv/bin/activate
```

### 2. 运行评估

```bash
cd tests/evaluation
python evaluate_tool_retrieval.py --output baseline_results.json
```

### 3. 查看结果

评估脚本会打印详细报告并保存结果到JSON文件。

## 目标指标

- **优秀**: P@1 >= 90%
- **良好**: P@1 >= 80%
- **可接受**: P@1 >= 70%
- **需要改进**: P@1 < 70%

## 优化工作流

1. 运行基线评估
2. 分析失败的查询
3. 优化工具描述（description字段）
4. 重新评估并对比结果

详细使用说明请参见评估脚本中的文档字符串。
