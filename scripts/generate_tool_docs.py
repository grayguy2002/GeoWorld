#!/usr/bin/env python3
"""工具文档生成脚本

从 tool_metadatas.py 读取元数据，自动生成标准化的 TOOL.md 文档。

用法:
    python scripts/generate_tool_docs.py
    python scripts/generate_tool_docs.py --tool gravity_field_modeling
    python scripts/generate_tool_docs.py --all
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from react_agent.skills_system.tool_metadatas import (
    TOOL_METADATA_MAP,
    get_tool_metadata,
    get_all_tool_metadatas,
)
from react_agent.skills_system.metadata import SkillMetadata, ComputationalCost


# 工具参数定义 (从 tools_extended.py 和相关文件提取)
TOOL_PARAMETERS: Dict[str, List[Dict[str, Any]]] = {
    "seismic_forward_modeling": [
        {"name": "velocity_model", "type": "str", "required": True,
         "description": "速度模型描述 (层状模型格式: 'layer1_vel,layer2_vel,...')", "default": None},
        {"name": "source_depth", "type": "float", "required": False,
         "description": "震源深度(km)", "default": "1.0"},
        {"name": "receiver_depth", "type": "float", "required": False,
         "description": "接收器深度(km)", "default": "0.0"},
        {"name": "offset_range", "type": "str", "required": False,
         "description": "炮检距范围(km) '起始,结束,间隔'", "default": "'0,5,0.1'"},
        {"name": "dominant_frequency", "type": "float", "required": False,
         "description": "主频(Hz)", "default": "30.0"},
        {"name": "time_length", "type": "float", "required": False,
         "description": "记录长度(s)", "default": "2.0"},
    ],
    "gravity_field_modeling": [
        {"name": "anomaly_body_type", "type": "str", "required": False,
         "description": "异常体类型: 'sphere'(球体), 'cylinder'(圆柱体), 'prism'(棱柱体)", "default": "'sphere'"},
        {"name": "density_contrast", "type": "float", "required": False,
         "description": "密度差(g/cm^3)", "default": "0.5"},
        {"name": "body_depth", "type": "float", "required": False,
         "description": "异常体埋深(m)", "default": "100.0"},
        {"name": "body_size", "type": "str", "required": False,
         "description": "异常体尺寸参数, 球体:'半径', 棱柱体:'长,宽,高'", "default": "'50'"},
        {"name": "survey_line", "type": "str", "required": False,
         "description": "测线范围(m) '起始,结束,间隔'", "default": "'-500,500,10'"},
        {"name": "background_gravity", "type": "float", "required": False,
         "description": "背景重力值(mGal)", "default": "9780000.0"},
    ],
    "geophysical_data_processing": [
        {"name": "processing_type", "type": "str", "required": True,
         "description": "处理类型: 'filter'(滤波), 'normalize'(归一化), 'detrend'(去趋势)", "default": None},
        {"name": "data_description", "type": "str", "required": True,
         "description": "数据描述,格式: 'random:长度' 或 'sine:频率,长度'", "default": None},
        {"name": "filter_params", "type": "str", "required": False,
         "description": "滤波参数 '类型:截止频率' 如 'lowpass:50'", "default": "None"},
    ],
    "simulate_seismic_cmp_gather": [
        {"name": "num_traces", "type": "int", "required": False,
         "description": "道数", "default": "24"},
        {"name": "offset_min", "type": "float", "required": False,
         "description": "最小偏移距(m)", "default": "100"},
        {"name": "offset_max", "type": "float", "required": False,
         "description": "最大偏移距(m)", "default": "2400"},
        {"name": "t0_values", "type": "str", "required": False,
         "description": "零偏移距时间(ms), 逗号分隔", "default": "'500,1000,1500'"},
        {"name": "velocities", "type": "str", "required": False,
         "description": "层速度(m/s), 逗号分隔", "default": "'2000,2500,3000'"},
        {"name": "dt", "type": "float", "required": False,
         "description": "采样间隔(ms)", "default": "2.0"},
        {"name": "nt", "type": "int", "required": False,
         "description": "采样点数", "default": "1000"},
    ],
    "apply_nmo_correction": [
        {"name": "cmp_data", "type": "str", "required": False,
         "description": "CMP数据(JSON或'use_previous'使用上一步结果)", "default": "'use_previous'"},
        {"name": "velocity", "type": "float", "required": False,
         "description": "NMO校正速度(m/s)", "default": "2000"},
        {"name": "stretch_mute", "type": "float", "required": False,
         "description": "拉伸切除阈值(百分比)", "default": "30.0"},
    ],
    "visualize_seismic_gather": [
        {"name": "seismic_data", "type": "str", "required": False,
         "description": "地震数据(JSON或'use_previous')", "default": "'use_previous'"},
        {"name": "display_type", "type": "str", "required": False,
         "description": "显示类型: 'wiggle', 'image', 'both'", "default": "'both'"},
        {"name": "title", "type": "str", "required": False,
         "description": "图像标题", "default": "'Seismic Gather'"},
        {"name": "clip_percentile", "type": "float", "required": False,
         "description": "振幅裁剪百分位", "default": "99"},
    ],
    "query_geophysical_knowledge": [
        {"name": "query", "type": "str", "required": True,
         "description": "查询问题", "default": None},
        {"name": "category", "type": "str", "required": False,
         "description": "知识类别: 'seismic', 'gravity', 'magnetic', 'general'", "default": "'general'"},
    ],
    "search": [
        {"name": "query", "type": "str", "required": True,
         "description": "搜索关键词", "default": None},
    ],
}


# 工具输出格式描述
TOOL_OUTPUT_FORMATS: Dict[str, str] = {
    "seismic_forward_modeling": """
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
""",
    "gravity_field_modeling": """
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
""",
    "geophysical_data_processing": """
```json
{
  "status": "success",
  "computation_type": "geophysical_data_processing",
  "processing_type": "filter|normalize|detrend",
  "parameters": { ... },
  "results": {
    "original_stats": { "mean": float, "std": float, "min": float, "max": float },
    "processed_stats": { "mean": float, "std": float, "min": float, "max": float },
    "processing_effectiveness": {
      "correlation_with_original": float,
      "processing_effectiveness": float,
      "noise_reduction_ratio": float
    }
  },
  "visualization": "/path/to/plot.png",
  "interpretation": "结果解释文本"
}
```
""",
    "simulate_seismic_cmp_gather": """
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
""",
    "apply_nmo_correction": """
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
""",
    "visualize_seismic_gather": """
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
""",
    "query_geophysical_knowledge": """
```json
{
  "status": "success",
  "query": "原始查询",
  "answer": "知识库返回的答案",
  "related_topics": [...],
  "confidence": float
}
```
""",
    "search": """
```json
{
  "status": "success",
  "query": "搜索关键词",
  "results": [
    {"title": "...", "url": "...", "snippet": "..."},
    ...
  ]
}
```
""",
}


def format_parameters_table(tool_id: str) -> str:
    """生成参数表格"""
    params = TOOL_PARAMETERS.get(tool_id, [])
    if not params:
        return "| (无参数) | - | - | - | - |"

    lines = []
    for p in params:
        required = "Yes" if p["required"] else "No"
        default = p.get("default", "-") or "-"
        lines.append(f"| `{p['name']}` | `{p['type']}` | {required} | {p['description']} | {default} |")

    return "\n".join(lines)


def format_list_as_bullets(items: List[str], prefix: str = "-") -> str:
    """将列表转换为Markdown子弹列表"""
    if not items:
        return f"{prefix} (未指定)"
    return "\n".join(f"{prefix} {item}" for item in items)


def format_examples(examples: List[Any]) -> str:
    """格式化示例

    支持字典或 SkillExample 对象
    """
    if not examples:
        return "(暂无示例)"

    result = []
    for i, ex in enumerate(examples, 1):
        # 支持字典和 Pydantic 模型两种格式
        if hasattr(ex, 'description'):
            # Pydantic 模型
            desc = ex.description
            use_case = getattr(ex, 'use_case', 'General') or 'General'
            params = ex.parameters if hasattr(ex, 'parameters') else {}
            expected = getattr(ex, 'expected_output', 'N/A') or 'N/A'
        else:
            # 字典格式
            desc = ex.get('description', 'Unnamed')
            use_case = ex.get('use_case', 'General')
            params = ex.get("parameters", {})
            expected = ex.get('expected_output', 'N/A')

        result.append(f"### Example {i}: {desc}")
        result.append(f"\n**Use Case**: {use_case}")
        result.append("\n**Parameters**:")
        result.append("```python")
        for k, v in params.items():
            result.append(f'{k}="{v}"' if isinstance(v, str) else f"{k}={v}")
        result.append("```")
        result.append(f"\n**Expected Output**: {expected}")
        result.append("")

    return "\n".join(result)


def format_computational_cost(cost: ComputationalCost) -> str:
    """格式化计算成本"""
    cost_map = {
        ComputationalCost.LOW: "Low (< 1s)",
        ComputationalCost.MEDIUM: "Medium (1-10s)",
        ComputationalCost.HIGH: "High (10s-1min)",
        ComputationalCost.VERY_HIGH: "Very High (> 1min)",
    }
    return cost_map.get(cost, "Unknown")


def generate_tool_doc(metadata: SkillMetadata) -> str:
    """生成单个工具的文档"""

    # 格式化各个部分
    physical_basis = format_list_as_bullets(metadata.physical_basis) if metadata.physical_basis else "- (基于经验方法)"

    math_formula = metadata.mathematical_formulation or "(无显式数学公式)"
    math_content = f"""
```
{math_formula}
```
""" if math_formula and math_formula != "(无显式数学公式)" else math_formula

    params_table = format_parameters_table(metadata.id)
    output_format = TOOL_OUTPUT_FORMATS.get(metadata.id, "(输出格式待补充)")
    examples_content = format_examples(metadata.examples)

    assumptions = format_list_as_bullets(metadata.assumptions) if metadata.assumptions else "- (无特殊假设)"
    limitations = format_list_as_bullets(metadata.limitations) if metadata.limitations else "- (无已知限制)"

    deps = format_list_as_bullets(metadata.dependencies) if metadata.dependencies else "- (无额外依赖)"
    opt_deps = format_list_as_bullets(metadata.optional_dependencies) if metadata.optional_dependencies else "- (无可选依赖)"

    quality = format_list_as_bullets(metadata.quality_metrics) if metadata.quality_metrics else "- (待定义)"

    # 参考文献
    refs = metadata.references if metadata.references else []
    if not refs:
        refs_content = """
- Telford, W.M., Geldart, L.P., Sheriff, R.E. (1990). Applied Geophysics. Cambridge University Press.
- Sheriff, R.E., Geldart, L.P. (1995). Exploration Seismology. Cambridge University Press.
- Blakely, R.J. (1996). Potential Theory in Gravity and Magnetic Applications. Cambridge University Press.
"""
    else:
        refs_content = format_list_as_bullets(refs)

    # 相关工具
    related = metadata.related_skills if metadata.related_skills else []
    if not related:
        # 自动推断相关工具
        category_tools = {
            "SEISMIC": ["simulate_seismic_cmp_gather", "apply_nmo_correction", "visualize_seismic_gather", "seismic_forward_modeling"],
            "GRAVITY": ["gravity_field_modeling"],
            "DATA_PROCESSING": ["geophysical_data_processing"],
            "KNOWLEDGE": ["query_geophysical_knowledge"],
            "VISUALIZATION": ["visualize_seismic_gather"],
        }
        cat_name = metadata.category.name if hasattr(metadata.category, 'name') else str(metadata.category)
        related = [t for t in category_tools.get(cat_name, []) if t != metadata.id]

    related_content = format_list_as_bullets([f"`{r}`" for r in related]) if related else "- (无直接相关工具)"

    # 生成完整文档
    doc = f"""# {metadata.name} / {metadata.name_en}

> **ID**: `{metadata.id}`
> **Category**: {metadata.category.value if hasattr(metadata.category, 'value') else metadata.category}
> **Version**: {metadata.version}
> **Difficulty Level**: {'*' * metadata.difficulty_level + ' ' if metadata.difficulty_level else ''}({metadata.difficulty_level}/5)
> **Computational Cost**: {format_computational_cost(metadata.computational_cost)}

## Overview

{metadata.short_description}

{metadata.detailed_description.strip() if metadata.detailed_description else ''}

## Physical Basis

{physical_basis}

## Mathematical Formulation

{math_content}

## Parameters

| Parameter | Type | Required | Description | Default |
|-----------|------|----------|-------------|---------|
{params_table}

## Output Format

{output_format}

## Usage Examples

{examples_content}

## Assumptions and Limitations

### Assumptions

{assumptions}

### Limitations

{limitations}

## Dependencies

**Required:**
{deps}

**Optional:**
{opt_deps}

## Quality Metrics

{quality}

## References

{refs_content}

## Related Tools

{related_content}

---

*Document generated from tool metadata on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""

    return doc


def generate_index_readme(tool_ids: List[str]) -> str:
    """生成工具索引 README"""

    # 按类别分组
    categories: Dict[str, List[SkillMetadata]] = {}
    for tool_id in tool_ids:
        metadata = get_tool_metadata(tool_id)
        if metadata:
            cat_name = metadata.category.value if hasattr(metadata.category, 'value') else str(metadata.category)
            if cat_name not in categories:
                categories[cat_name] = []
            categories[cat_name].append(metadata)

    # 生成索引
    lines = [
        "# GeoWorld V2 Tools Documentation",
        "",
        "## Overview",
        "",
        f"This directory contains documentation for {len(tool_ids)} geophysical tools available in GeoWorld V2.",
        "",
        "## Tools by Category",
        "",
    ]

    for cat_name, tools in sorted(categories.items()):
        lines.append(f"### {cat_name}")
        lines.append("")
        for tool in tools:
            lines.append(f"- [{tool.name}](./{tool.id}/TOOL.md) - {tool.short_description}")
        lines.append("")

    lines.extend([
        "## Quick Reference",
        "",
        "| Tool ID | Name | Category | Difficulty |",
        "|---------|------|----------|------------|",
    ])

    for tool_id in tool_ids:
        metadata = get_tool_metadata(tool_id)
        if metadata:
            cat_name = metadata.category.value if hasattr(metadata.category, 'value') else str(metadata.category)
            lines.append(f"| `{metadata.id}` | {metadata.name} | {cat_name} | {metadata.difficulty_level}/5 |")

    lines.extend([
        "",
        "## Document Template",
        "",
        "See [TEMPLATE.md](./TEMPLATE.md) for the documentation template structure.",
        "",
        "---",
        "",
        f"*Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*",
    ])

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Generate tool documentation from metadata")
    parser.add_argument("--tool", type=str, help="Generate doc for specific tool ID")
    parser.add_argument("--all", action="store_true", help="Generate all tool docs")
    parser.add_argument("--output-dir", type=str, default=None, help="Output directory")
    args = parser.parse_args()

    # 确定输出目录
    output_dir = Path(args.output_dir) if args.output_dir else project_root / "docs" / "tools"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 要生成的工具列表
    if args.tool:
        tool_ids = [args.tool]
    else:
        # 默认生成所有工具（排除 search 外部工具）
        tool_ids = [tid for tid in TOOL_METADATA_MAP.keys() if tid != "search"]

    print(f"Generating documentation for {len(tool_ids)} tools...")
    print(f"Output directory: {output_dir}")
    print()

    generated = []
    for tool_id in tool_ids:
        metadata = get_tool_metadata(tool_id)
        if not metadata:
            print(f"  [SKIP] {tool_id}: metadata not found")
            continue

        # 创建工具目录
        tool_dir = output_dir / tool_id
        tool_dir.mkdir(exist_ok=True)

        # 生成文档
        doc_content = generate_tool_doc(metadata)
        doc_path = tool_dir / "TOOL.md"
        doc_path.write_text(doc_content, encoding="utf-8")

        print(f"  [OK] {tool_id}: {doc_path}")
        generated.append(tool_id)

    # 生成索引
    if len(generated) > 1 or args.all:
        readme_content = generate_index_readme(generated)
        readme_path = output_dir / "README.md"
        readme_path.write_text(readme_content, encoding="utf-8")
        print(f"\n  [OK] Index: {readme_path}")

    print(f"\nDone! Generated {len(generated)} tool documents.")


if __name__ == "__main__":
    main()
