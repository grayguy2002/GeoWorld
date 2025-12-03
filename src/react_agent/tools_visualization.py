"""Visualization Tools for GeoWorld

This module provides LangChain tool wrappers for visualizing geophysical models and data.

Tools:
1. velocity_model_plotter - Visualize 2D velocity/density models
2. seismogram_plotter - Visualize seismic traces (wiggle plots)

Author: GeoWorld Team
Date: 2025-11-25
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Optional
from pathlib import Path
from datetime import datetime

import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import numpy as np
from pydantic import BaseModel, Field, field_validator
from langchain_core.tools import StructuredTool
import warnings

# 在模块导入时立即抑制字体警告（最高优先级）
warnings.filterwarnings('ignore', category=UserWarning, message='.*Glyph.*missing from font.*')
warnings.filterwarnings('ignore', category=UserWarning, module='matplotlib')


# ============================================================================
# Matplotlib中文字体配置
# ============================================================================

def configure_chinese_font():
    """配置matplotlib支持中文字体，避免字体警告"""
    try:
        # 抑制字体缺失警告（Glyph missing from font）
        # 使用 message 参数匹配特定警告，更可靠
        warnings.filterwarnings('ignore', category=UserWarning, message='.*Glyph.*missing from font.*')
        warnings.filterwarnings('ignore', category=UserWarning, module='matplotlib')

        # 尝试常见的中文字体（增加更多Noto字体变体）
        chinese_fonts = [
            'Noto Sans CJK SC',      # 思源黑体简体 (Linux/跨平台)
            'Noto Sans CJK TC',      # 思源黑体繁体
            'Noto Sans CJK JP',      # 思源黑体日文
            'Noto Sans Mono CJK SC', # 思源等宽简体
            'SimHei',                # 黑体 (Windows)
            'Microsoft YaHei',       # 微软雅黑 (Windows)
            'WenQuanYi Zen Hei',     # 文泉驿正黑 (Linux)
            'AR PL UMing CN',        # AR PL UMing (Linux)
        ]

        # 获取系统可用字体
        available_fonts = set(f.name for f in fm.fontManager.ttflist)

        # 选择第一个可用的中文字体
        selected_font = None
        for font in chinese_fonts:
            if font in available_fonts:
                selected_font = font
                break

        if selected_font:
            plt.rcParams['font.sans-serif'] = [selected_font, 'DejaVu Sans']
            plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
            # 刷新字体缓存
            fm.fontManager.findfont(selected_font, rebuild_if_missing=True)
        else:
            # 如果没有找到中文字体，使用默认字体并抑制警告
            plt.rcParams['font.sans-serif'] = ['DejaVu Sans']
            plt.rcParams['axes.unicode_minus'] = False

    except Exception:
        # 如果配置失败，至少抑制警告
        warnings.filterwarnings('ignore', category=UserWarning, module='matplotlib')
        pass

# 在模块加载时配置字体
configure_chinese_font()


# ============================================================================
# 输出目录配置
# ============================================================================

def get_output_directory() -> Path:
    """获取输出目录路径，如果不存在则创建

    Returns:
        输出目录的Path对象
    """
    # 使用项目根目录下的outputs文件夹
    project_root = Path(__file__).parent.parent.parent
    output_dir = project_root / 'outputs' / 'visualizations'
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


# ============================================================================
# Utility Functions
# ============================================================================

def convert_numpy_to_python(obj: Any) -> Any:
    """Recursively convert numpy types to Python native types"""
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.bool_):
        return bool(obj)
    elif isinstance(obj, dict):
        return {key: convert_numpy_to_python(value) for key, value in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [convert_numpy_to_python(item) for item in obj]
    else:
        return obj


# ============================================================================
# Tool 1: Velocity Model Plotter
# ============================================================================

class VelocityModelPlotterInput(BaseModel):
    """Input schema for velocity_model_plotter tool"""

    model_json: str = Field(
        description=(
            "模型JSON字符串。\n"
            "**CRITICAL**: 从 velocity_model_builder 或 density_model_builder 的输出中提取 'results' 字段，\n"
            "然后将其转换为JSON字符串传递给此工具。DO NOT modify or convert the format.\n\n"
            "示例:\n"
            "1. velocity_model_builder输出: {\"status\": \"success\", \"results\": {...}, ...}\n"
            "2. 提取 results 字段: {...}  \n"
            "3. 转换为JSON字符串: json.dumps(results)\n"
            "4. 传递给此工具\n\n"
            "支持的格式:\n"
            "- 层状模型: {\"velocities\": [...], \"thicknesses\": [...], \"depths\": [...], ...}\n"
            "- 2D网格: {\"velocity\": [[...]], \"nx\": ..., \"nz\": ..., ...}\n"
            "密度模型使用 'densities' 或 'density'。"
        )
    )

    output_path: Optional[str] = Field(
        default=None,
        description="输出图像路径（PNG格式）。如果不指定，将保存到临时文件"
    )

    title: Optional[str] = Field(
        default=None,
        description="图像标题"
    )

    cmap: str = Field(
        default='jet',
        description="颜色映射方案（如'jet', 'viridis', 'seismic'等）"
    )

    @field_validator('model_json')
    @classmethod
    def validate_model_json(cls, v):
        """Validate model_json is valid JSON

        支持两种格式：
        1. 2D网格: {"velocity": [[...]], ...} 或 {"density": [[...]], ...}
        2. 1D层状: {"velocities": [...], "thicknesses": [...], ...}
        """
        try:
            data = json.loads(v)
            # 检查是否为2D网格模型
            has_2d = 'velocity' in data or 'density' in data
            # 检查是否为1D层状模型
            has_1d = 'velocities' in data or 'densities' in data

            if not has_2d and not has_1d:
                raise ValueError(
                    "model_json must contain 'velocity'/'density' (2D) or "
                    "'velocities'/'densities' (1D layered)"
                )
            return v
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON format: {e}")


def _convert_layered_to_2d(model_data: dict, model_type: str, nx: int = 100, dz: float = 1.0) -> tuple:
    """将1D层状模型转换为2D网格模型

    Args:
        model_data: 层状模型数据 {"velocities": [...], "thicknesses": [...], ...}
        model_type: 'velocity' 或 'density'
        nx: 水平网格数（用于生成伪2D显示）
        dz: 深度采样间隔 (m)

    Returns:
        (model_2d, nz, nx, dx, dz, total_depth) 元组
    """
    import sys
    print(f"\n[DEBUG] _convert_layered_to_2d called with model_type={model_type}", file=sys.stderr, flush=True)
    print(f"[DEBUG] model_data keys: {list(model_data.keys())}", file=sys.stderr, flush=True)

    if model_type == 'velocity':
        values = np.array(model_data['velocities'], dtype=np.float32)
    else:
        values = np.array(model_data['densities'], dtype=np.float32)

    thicknesses = np.array(model_data['thicknesses'], dtype=np.float32)
    print(f"[DEBUG] values: {values}", file=sys.stderr, flush=True)
    print(f"[DEBUG] thicknesses: {thicknesses}", file=sys.stderr, flush=True)
    total_depth = float(np.sum(thicknesses))

    # 自动调整 dz，确保每层至少有 5 个网格点
    min_thickness = float(np.min(thicknesses))
    dz = min(dz, min_thickness / 5.0)
    dz = max(dz, total_depth / 1000.0)  # 最多 1000 个网格点

    # 计算深度采样点数
    nz = int(np.ceil(total_depth / dz))
    nz = max(nz, 10)  # 至少 10 个点

    # 生成深度数组
    depths = np.arange(nz) * dz

    # 计算层界面深度
    layer_depths = np.zeros(len(thicknesses) + 1)
    layer_depths[1:] = np.cumsum(thicknesses)

    # 为每个深度点分配速度/密度值
    model_1d = np.zeros(nz)
    for i, d in enumerate(depths):
        # 找到该深度所在的层
        layer_idx = np.searchsorted(layer_depths, d, side='right') - 1
        layer_idx = min(max(layer_idx, 0), len(values) - 1)
        model_1d[i] = values[layer_idx]

    # 扩展为 2D（水平方向均匀）
    model_2d = np.tile(model_1d.reshape(-1, 1), (1, nx))

    # dx 设为总宽度的 1/nx（假设宽度 = 深度）
    dx = total_depth / nx

    return model_2d, nz, nx, dx, dz, total_depth


def velocity_model_plotter_tool(
    model_json: str,
    output_path: Optional[str] = None,
    title: Optional[str] = None,
    cmap: str = 'jet'
) -> str:
    """速度/密度模型可视化工具

    生成2D速度或密度模型的彩色图像。

    支持两种输入格式：
    1. 2D网格模型: {"velocity": [[...]], "nx": ..., "nz": ..., "dx": ..., "dz": ...}
    2. 1D层状模型: {"velocities": [...], "thicknesses": [...], ...}（来自velocity_model_builder）

    功能：
    - 2D彩色图（pcolormesh）
    - 颜色条（colorbar）
    - 坐标轴标注（物理单位：米）
    - 自动检测模型类型（velocity/density）

    适用场景：
    - 检查模型结构
    - 验证模型构建
    - 报告和演示
    - 质量检查可视化

    Args:
        model_json: 模型JSON字符串
        output_path: 输出图像路径（可选）
        title: 图像标题（可选）
        cmap: 颜色映射方案

    Returns:
        JSON字符串，包含图像路径和模型统计信息
    """
    try:
        import sys
        print(f"\n[DEBUG] velocity_model_plotter_tool called", file=sys.stderr, flush=True)
        print(f"[DEBUG] Raw input (first 500 chars): {model_json[:500]}", file=sys.stderr, flush=True)

        # Parse model JSON
        model_data = json.loads(model_json)
        print(f"[DEBUG] Parsed model_data keys: {list(model_data.keys())}", file=sys.stderr, flush=True)

        # If it's wrapped in a results field, extract it
        if 'results' in model_data:
            print(f"[DEBUG] Detected 'results' wrapper, extracting inner data", file=sys.stderr, flush=True)
            model_data = model_data['results']
            print(f"[DEBUG] After extraction, keys: {list(model_data.keys())}", file=sys.stderr, flush=True)

        # 检测输入格式类型
        is_layered_model = 'velocities' in model_data or 'densities' in model_data
        is_2d_model = 'velocity' in model_data or 'density' in model_data
        print(f"[DEBUG] is_layered_model={is_layered_model}, is_2d_model={is_2d_model}", file=sys.stderr, flush=True)

        # 修复错误的嵌套列表格式（LLM有时会错误地嵌套）
        if is_layered_model:
            if 'densities' in model_data:
                densities = model_data['densities']
                # 检测并修复嵌套列表: [[2000, 3000]] -> [2000, 3000]
                if isinstance(densities, list) and len(densities) > 0 and isinstance(densities[0], list):
                    print(f"[DEBUG] Fixing nested densities list", file=sys.stderr, flush=True)
                    model_data['densities'] = densities[0]
            if 'velocities' in model_data:
                velocities = model_data['velocities']
                if isinstance(velocities, list) and len(velocities) > 0 and isinstance(velocities[0], list):
                    print(f"[DEBUG] Fixing nested velocities list", file=sys.stderr, flush=True)
                    model_data['velocities'] = velocities[0]

        if is_layered_model:
            # 1D 层状模型格式（来自 velocity_model_builder）
            if 'velocities' in model_data:
                model_type = 'velocity'
                default_title = 'Velocity Model (Layered)'
                cbar_label = 'Velocity (m/s)'
            else:
                model_type = 'density'
                default_title = 'Density Model (Layered)'
                cbar_label = 'Density (kg/m³)'

            # 验证必需字段
            if 'thicknesses' not in model_data:
                # 检查是否是错误的手动转换格式（有nx, nz但无thicknesses）
                if 'nx' in model_data and 'nz' in model_data:
                    # 尝试自动恢复：假设等厚度层
                    nz_val = model_data.get('nz', 3)
                    if model_type == 'velocity':
                        values = model_data.get('velocities', [])
                    else:
                        values = model_data.get('densities', [])

                    # 如果values是嵌套列表，展平
                    if isinstance(values, list) and len(values) > 0 and isinstance(values[0], list):
                        values = values[0]

                    num_layers = len(values) if values else nz_val

                    if num_layers > 0:
                        # 自动恢复：假设等厚度层，总深度600m
                        default_total_depth = 600.0
                        auto_thickness = default_total_depth / num_layers
                        auto_thicknesses = [auto_thickness] * num_layers
                        auto_depths = [0.0] + [auto_thickness * (i+1) for i in range(num_layers)]

                        print(f"\n[WARN] 检测到错误格式，尝试自动恢复...", file=sys.stderr, flush=True)
                        print(f"[WARN] 假设等厚度层: {auto_thicknesses}", file=sys.stderr, flush=True)

                        # 修复model_data
                        model_data['thicknesses'] = auto_thicknesses
                        model_data['depths'] = auto_depths
                        model_data['num_layers'] = num_layers
                        model_data['total_depth'] = default_total_depth
                        if model_type == 'velocity':
                            model_data['velocities'] = values
                        else:
                            model_data['densities'] = values
                        # 删除错误的字段
                        model_data.pop('nx', None)
                        model_data.pop('nz', None)

                        print(f"[WARN] 自动恢复成功，继续可视化", file=sys.stderr, flush=True)
                    else:
                        error_msg = (
                            f"❌ 检测到错误的格式转换，且无法自动恢复。\n\n"
                            f"**问题**: 你手动添加了 'nx' 和 'nz' 字段，但这是不正确的。\n\n"
                            f"**正确做法**:\n"
                            f"1. 从 density_model_builder 的输出中找到 'results' 字段\n"
                            f"2. 将整个 'results' 对象转为JSON字符串传递给此工具\n"
                            f"3. **不要**添加、删除或修改任何字段\n\n"
                            f"**示例**:\n"
                            f"```python\n"
                            f"# density_model_builder 返回:\n"
                            f'# {{"status": "success", "results": {{"densities": [...], "thicknesses": [...], ...}}, ...}}\n\n'
                            f"# 提取 results:\n"
                            f"results = output['results']\n\n"
                            f"# 传递给 velocity_model_plotter:\n"
                            f"velocity_model_plotter(model_json=json.dumps(results))\n"
                            f"```\n\n"
                            f"当前收到的字段: {list(model_data.keys())}\n"
                            f"期望的字段: ['densities', 'thicknesses', 'depths', 'num_layers', 'total_depth']"
                        )
                        print(f"\n[ERROR] {error_msg}", file=sys.stderr, flush=True)
                        return json.dumps({
                            'status': 'error',
                            'error': error_msg,
                            'interpretation': error_msg
                        }, ensure_ascii=False, indent=2)
                else:
                    error_msg = (
                        f"❌ 缺少必需字段 'thicknesses'。\n"
                        f"请直接传递 velocity_model_builder 或 density_model_builder 的 'results' 字段，无需手动转换。\n"
                        f"当前收到的字段: {list(model_data.keys())}\n"
                        f"期望的字段: ['velocities'/'densities', 'thicknesses', 'depths', 'num_layers', ...]"
                    )
                    print(f"\n[ERROR] {error_msg}", file=sys.stderr, flush=True)
                    return json.dumps({
                        'status': 'error',
                        'error': error_msg,
                        'interpretation': error_msg
                    }, ensure_ascii=False, indent=2)

            # 转换为 2D 网格
            model, nz, nx, dx, dz, total_depth = _convert_layered_to_2d(
                model_data, model_type, nx=100, dz=1.0
            )

        elif is_2d_model:
            # 2D 网格模型格式
            if 'velocity' in model_data:
                model = np.array(model_data['velocity'], dtype=np.float32)
                model_type = 'velocity'
                default_title = 'Velocity Model'
                cbar_label = 'Velocity (m/s)'
            else:
                model = np.array(model_data['density'], dtype=np.float32)
                model_type = 'density'
                default_title = 'Density Model'
                cbar_label = 'Density (kg/m³)'

            nz, nx = model.shape
            dx = model_data.get('dx', 10.0)
            dz = model_data.get('dz', 10.0)
        else:
            raise ValueError(
                "model_json must contain 'velocity'/'density' (2D) or "
                "'velocities'/'densities' (1D layered) key"
            )

        # Create figure
        fig, ax = plt.subplots(figsize=(10, 6))

        # Create coordinate arrays
        x = np.arange(nx) * dx
        z = np.arange(nz) * dz

        # Plot model
        im = ax.pcolormesh(x, z, model, cmap=cmap, shading='auto')

        # Add colorbar
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label(cbar_label, rotation=270, labelpad=20)

        # Labels and title
        ax.set_xlabel('Distance (m)')
        ax.set_ylabel('Depth (m)')
        ax.set_title(title if title else default_title)
        ax.invert_yaxis()  # Depth increases downward

        # Tight layout
        plt.tight_layout()

        # Determine output path
        if output_path is None:
            # Use project outputs directory
            output_dir = get_output_directory()
            # Generate unique filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = str(output_dir / f'{model_type}_model_{timestamp}.png')
        else:
            # Ensure directory exists
            os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        # Save figure
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)

        # Compute statistics
        model_min = float(np.min(model))
        model_max = float(np.max(model))
        model_mean = float(np.mean(model))
        model_std = float(np.std(model))

        # Generate interpretation
        interpretation = f"""✅ {model_type.capitalize()} 模型可视化完成

📐 模型尺寸：
   - 网格：{nz} × {nx} (nz × nx)
   - 物理尺寸：{nz*dz:.0f}m × {nx*dx:.0f}m
   - 网格间距：dx={dx}m, dz={dz}m

📊 模型统计：
   - 最小值：{model_min:.2f}
   - 最大值：{model_max:.2f}
   - 平均值：{model_mean:.2f}
   - 标准差：{model_std:.2f}

💾 图像信息：
   - 保存路径：{output_path}
   - 颜色映射：{cmap}
   - 图像尺寸：1500×900像素（150 DPI）
"""

        # Prepare results
        results = {
            'status': 'success',
            'model_type': model_type,
            'output_path': output_path,
            'model_info': {
                'shape': [nz, nx],
                'nx': nx,
                'nz': nz,
                'dx': dx,
                'dz': dz,
                'width_m': nx * dx,
                'depth_m': nz * dz
            },
            'statistics': {
                'min': model_min,
                'max': model_max,
                'mean': model_mean,
                'std': model_std
            },
            'plot_info': {
                'colormap': cmap,
                'title': title if title else default_title,
                'dpi': 150
            },
            'interpretation': interpretation
        }

        return json.dumps(convert_numpy_to_python(results), ensure_ascii=False, indent=2)

    except Exception as e:
        import traceback
        return json.dumps({
            'status': 'error',
            'error': str(e),
            'error_type': type(e).__name__,
            'traceback': traceback.format_exc(),
            'interpretation': f"❌ 模型可视化失败：{str(e)}"
        }, ensure_ascii=False, indent=2)


# Create StructuredTool
VELOCITY_MODEL_PLOTTER_TOOL = StructuredTool.from_function(
    func=velocity_model_plotter_tool,
    name="velocity_model_plotter",
    description="""速度/密度模型可视化器 - 生成2D模型彩色图（pcolormesh）

**何时使用此工具**：
- 可视化速度模型或密度模型（输入参数，而非地震记录）
- 查看模型的空间结构和参数分布
- 生成模型的PNG图像
- 检查velocity model/density model是否构建正确

**数据类型**：2D模型数组（velocity或density）

**功能特点**：
- 彩色图像（pcolormesh）+ 颜色条（colorbar）
- 支持多种colormap（jet, viridis, seismic等）
- 坐标轴标注（物理单位：米）
- 输出PNG格式高清图像（150 DPI）

**输出**：图像文件路径 + 模型统计信息（min/max/mean/std）+ 中文解释

**典型查询**：
- "可视化速度模型"
- "绘制2D速度场的彩色图"
- "生成密度模型的PNG图像"
- "我想看看我的velocity model长什么样"
- "用jet colormap显示速度分布"

**与seismogram_plotter的区别**：
- 本工具：可视化模型（velocity/density，输入参数）
- seismogram_plotter：可视化地震记录（traces，输出数据）

**关键词**: velocity model, density model, visualization, plot, colormap, jet, viridis,
PNG, image, 可视化, 画, 绘制, 显示, 看, 速度模型, 密度模型, 彩色图, 图像,
速度场, 速度分布, 模型可视化, pcolormesh
""",
    args_schema=VelocityModelPlotterInput,
    strict=True
)


# ============================================================================
# Tool 2: Seismogram Plotter
# ============================================================================

class SeismogramPlotterInput(BaseModel):
    """Input schema for seismogram_plotter tool"""

    seismogram_json: str = Field(
        description=(
            "地震记录JSON字符串。\n"
            "格式: {\"traces\": [[trace1], [trace2], ...], \"dt\": ..., \"dx\": ...}\n"
            "或 {\"trace\": [single_trace], \"dt\": ...}（单道）"
        )
    )

    output_path: Optional[str] = Field(
        default=None,
        description="输出图像路径（PNG格式）。如果不指定，将保存到临时文件"
    )

    title: Optional[str] = Field(
        default=None,
        description="图像标题"
    )

    plot_type: str = Field(
        default='wiggle',
        description="绘图类型：'wiggle'（波形图）或'image'（彩色图）或'both'（两者）"
    )

    clip_percentile: float = Field(
        default=99.0,
        description="振幅截断百分位数（用于彩色图，避免极值影响）",
        ge=90.0,
        le=100.0
    )

    @field_validator('seismogram_json')
    @classmethod
    def validate_seismogram_json(cls, v):
        """Validate seismogram_json is valid JSON"""
        try:
            data = json.loads(v)
            if 'traces' not in data and 'trace' not in data and 'first_trace' not in data:
                raise ValueError("seismogram_json must contain 'traces', 'trace', or 'first_trace' key")
            return v
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON: {e}")

    @field_validator('plot_type')
    @classmethod
    def validate_plot_type(cls, v):
        """Validate plot_type"""
        if v not in ['wiggle', 'image', 'both']:
            raise ValueError("plot_type must be 'wiggle', 'image', or 'both'")
        return v


def seismogram_plotter_tool(
    seismogram_json: str,
    output_path: Optional[str] = None,
    title: Optional[str] = None,
    plot_type: str = 'wiggle',
    clip_percentile: float = 99.0
) -> str:
    """地震记录可视化工具

    生成地震记录的波形图或彩色图。

    功能：
    - Wiggle plot（波形图）
    - Image plot（彩色图）
    - 两者结合
    - 自动振幅缩放

    适用场景：
    - 查看地震记录
    - 检查正演结果
    - 分析波场传播
    - 报告和演示

    Args:
        seismogram_json: 地震记录JSON字符串
        output_path: 输出图像路径（可选）
        title: 图像标题（可选）
        plot_type: 绘图类型
        clip_percentile: 振幅截断百分位数

    Returns:
        JSON字符串，包含图像路径和数据统计信息
    """
    try:
        # Parse seismogram JSON
        seis_data = json.loads(seismogram_json)

        # 检测是否是精简格式（仅包含统计信息和第一道）
        # 支持精简格式：使用 first_trace 绘制单道波形图
        if 'first_trace' in seis_data and 'traces' not in seis_data:
            print(f"[INFO] Detected compact format, using first_trace for visualization", file=sys.stderr)
            trace = np.array(seis_data['first_trace'], dtype=np.float32)
            traces = trace.reshape(-1, 1)  # Convert to 2D array (single trace)
            n_traces = 1
            nt = len(trace)
            dt = seis_data.get('time_axis_dt', seis_data.get('dt', 0.001))
            dx = seis_data.get('dx', 10.0)

            # Add note to title
            if title is None:
                title = "地震记录（第一道）"
            else:
                title = f"{title}（第一道）"
        # Determine if single trace or multiple traces
        elif 'trace' in seis_data:
            # Single trace
            trace = np.array(seis_data['trace'], dtype=np.float32)
            traces = trace.reshape(-1, 1)  # Convert to 2D array
            n_traces = 1
            nt = traces.shape[0]
            dt = seis_data.get('dt', 0.001)
            dx = seis_data.get('dx', 10.0)
        elif 'traces' in seis_data:
            # Multiple traces
            traces = np.array(seis_data['traces'], dtype=np.float32)
            if traces.ndim == 1:
                traces = traces.reshape(-1, 1)
            n_traces = traces.shape[1]
            nt = traces.shape[0]
            dt = seis_data.get('dt', 0.001)
            dx = seis_data.get('dx', 10.0)
        else:
            raise ValueError("seismogram_json must contain 'trace', 'traces', or 'first_trace' key")

        # Create time array
        time = np.arange(nt) * dt

        # Create offset array (for multiple traces)
        if n_traces > 1:
            offsets = np.arange(n_traces) * dx
        else:
            offsets = np.array([0.0])

        # Create figure
        if plot_type == 'both':
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        else:
            fig, ax = plt.subplots(figsize=(10, 6))

        # Plot based on type
        if plot_type in ['wiggle', 'both']:
            plot_ax = ax1 if plot_type == 'both' else ax

            if n_traces == 1:
                # Single trace: simple line plot
                plot_ax.plot(traces[:, 0], time, 'k-', linewidth=0.5)
                plot_ax.set_xlabel('Amplitude')
                plot_ax.fill_betweenx(time, 0, traces[:, 0], where=(traces[:, 0] > 0),
                                      color='black', alpha=0.5)
            else:
                # Multiple traces: wiggle plot
                for i, offset in enumerate(offsets):
                    trace_normalized = traces[:, i] / (np.max(np.abs(traces)) + 1e-10)
                    trace_scaled = trace_normalized * (dx * 0.8) + offset
                    plot_ax.plot(trace_scaled, time, 'k-', linewidth=0.5)
                    # Fill positive amplitudes
                    plot_ax.fill_betweenx(time, offset, trace_scaled,
                                         where=(trace_scaled > offset),
                                         color='black', alpha=0.5)
                plot_ax.set_xlabel('Offset (m)')

            plot_ax.set_ylabel('Time (s)')
            plot_ax.set_title(title if title else 'Seismogram (Wiggle)')
            plot_ax.invert_yaxis()
            plot_ax.grid(True, alpha=0.3)

        if plot_type in ['image', 'both']:
            plot_ax = ax2 if plot_type == 'both' else ax

            # Compute clip value
            clip_val = np.percentile(np.abs(traces), clip_percentile)

            # Plot image
            if n_traces == 1:
                # For single trace, plot as 1D heatmap
                im = plot_ax.imshow(traces, aspect='auto', cmap='seismic',
                                   vmin=-clip_val, vmax=clip_val,
                                   extent=[0, 1, time[-1], time[0]])
                plot_ax.set_xlabel('Trace')
            else:
                im = plot_ax.imshow(traces.T, aspect='auto', cmap='seismic',
                                   vmin=-clip_val, vmax=clip_val,
                                   extent=[time[0], time[-1], offsets[-1], offsets[0]])
                plot_ax.set_xlabel('Time (s)')
                plot_ax.set_ylabel('Offset (m)')

            plot_ax.set_title(title if title else 'Seismogram (Image)')
            cbar = plt.colorbar(im, ax=plot_ax)
            cbar.set_label('Amplitude', rotation=270, labelpad=20)

        # Tight layout
        plt.tight_layout()

        # Determine output path
        if output_path is None:
            # Use project outputs directory
            output_dir = get_output_directory()
            # Generate unique filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = str(output_dir / f'seismogram_{plot_type}_{timestamp}.png')
        else:
            os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        # Save figure
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)

        # Compute statistics
        amp_min = float(np.min(traces))
        amp_max = float(np.max(traces))
        amp_rms = float(np.sqrt(np.mean(traces**2)))

        # Generate interpretation
        interpretation = f"""✅ 地震记录可视化完成

📐 数据尺寸：
   - 时间采样点数：{nt}
   - 道数：{n_traces}
   - 时间采样间隔：{dt*1000:.2f} ms
   - 记录长度：{time[-1]:.3f} s
   {"   - 道间距：" + f"{dx}m" if n_traces > 1 else ""}

📊 振幅统计：
   - 最小值：{amp_min:.6e}
   - 最大值：{amp_max:.6e}
   - RMS振幅：{amp_rms:.6e}

💾 图像信息：
   - 保存路径：{output_path}
   - 绘图类型：{plot_type}
   - 图像尺寸：{'1500×900' if plot_type != 'both' else '2100×900'}像素（150 DPI）
"""

        # Prepare results
        results = {
            'status': 'success',
            'output_path': output_path,
            'data_info': {
                'nt': nt,
                'n_traces': n_traces,
                'dt': dt,
                'dx': dx if n_traces > 1 else None,
                'duration': float(time[-1]),
                'sampling_rate': 1.0 / dt
            },
            'statistics': {
                'min': amp_min,
                'max': amp_max,
                'rms': amp_rms
            },
            'plot_info': {
                'plot_type': plot_type,
                'clip_percentile': clip_percentile,
                'title': title if title else f'Seismogram ({plot_type.capitalize()})',
                'dpi': 150
            },
            'interpretation': interpretation
        }

        return json.dumps(convert_numpy_to_python(results), ensure_ascii=False, indent=2)

    except Exception as e:
        import traceback
        return json.dumps({
            'status': 'error',
            'error': str(e),
            'error_type': type(e).__name__,
            'traceback': traceback.format_exc(),
            'interpretation': f"❌ 地震记录可视化失败：{str(e)}"
        }, ensure_ascii=False, indent=2)


# Create StructuredTool
SEISMOGRAM_PLOTTER_TOOL = StructuredTool.from_function(
    func=seismogram_plotter_tool,
    name="seismogram_plotter",
    description="""地震记录可视化器 - 生成地震道的wiggle图或image图

**何时使用此工具**：
- 可视化地震记录/地震道（正演输出数据，而非输入模型）
- 查看合成地震记录（synthetic seismogram）
- 绘制CMP道集、接收点记录
- 检查正演模拟的波场传播效果

**数据类型**：地震道时间序列（traces，nt × n_traces）

**功能特点**：
- Wiggle plot（波形图，经典地震道显示）
- Image plot（彩色图，密集数据显示）
- Both模式（同时显示两种）
- 支持单道或多道地震记录

**输出**：图像文件路径 + 数据统计信息（min/max/RMS）+ 中文解释

**典型查询**：
- "画出地震道的wiggle图"
- "可视化合成地震记录"
- "生成24道CMP道集的image plot"
- "我想看seismogram的波形和彩色图"
- "绘制接收点记录，要wiggle和image两种形式"

**与velocity_model_plotter的区别**：
- 本工具：可视化地震记录（traces，正演输出数据）
- velocity_model_plotter：可视化模型（velocity/density，输入参数）

**关键词**: seismogram, traces, wiggle, wiggle plot, image plot, seismic trace, CMP,
地震道, 地震记录, 波形图, 彩色图, 合成地震记录, synthetic, 道集, 接收点,
正演结果, 画, 可视化, 绘制, 显示, seismogram visualization
""",
    args_schema=SeismogramPlotterInput,
    strict=True
)


# ============================================================================
# Export Tools
# ============================================================================

VISUALIZATION_TOOLS = [
    VELOCITY_MODEL_PLOTTER_TOOL,
    SEISMOGRAM_PLOTTER_TOOL
]

__all__ = [
    'VELOCITY_MODEL_PLOTTER_TOOL',
    'SEISMOGRAM_PLOTTER_TOOL',
    'VISUALIZATION_TOOLS',
    'velocity_model_plotter_tool',
    'seismogram_plotter_tool',
    'VelocityModelPlotterInput',
    'SeismogramPlotterInput'
]
