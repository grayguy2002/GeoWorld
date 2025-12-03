"""Model Building Tools for GeoWorld

This module provides LangChain tool wrappers for geophysical model building,
including density model construction and velocity model loading.

Tools:
1. density_model_builder - Build density models from velocity using empirical relations
2. velocity_model_loader - Load or create velocity models from various sources

These tools are designed to work with seismic forward modeling engines
(acoustic_wave_forward_2d, ray_tracing_solver, reflectivity_method_1d).

Author: GeoWorld Team
Date: 2025-11-25
"""

from __future__ import annotations

import json
import numpy as np
from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field, field_validator
from langchain_core.tools import StructuredTool

from .external.model_builder import (
    build_density_from_velocity,
    load_velocity_model,
    create_layered_model,
    create_gradient_model,
    get_standard_model
)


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
# Tool 1: Density Model Builder
# ============================================================================

class DensityModelBuilderInput(BaseModel):
    """Input schema for density_model_builder tool"""

    velocity_model_json: str = Field(
        description=(
            "速度模型JSON字符串，包含velocity数组。\n"
            "格式: {\"velocity\": [[v11, v12, ...], [v21, ...]], \"nx\": ..., \"nz\": ...}\n"
            "velocity单位：m/s"
        )
    )

    relation: Literal['gardner', 'ludwig_nafe', 'brocher', 'constant'] = Field(
        default='gardner',
        description=(
            "密度-速度经验关系式：\n"
            "- 'gardner': Gardner关系（默认，最常用）\n"
            "- 'ludwig_nafe': Ludwig-Nafe关系（海洋沉积物）\n"
            "- 'brocher': Brocher关系（地壳岩石）\n"
            "- 'constant': 常数密度"
        )
    )

    gardner_a: float = Field(
        default=1.741,
        description="Gardner关系系数a（仅当relation='gardner'时使用）",
        gt=0,
        le=5.0
    )

    gardner_b: float = Field(
        default=0.25,
        description="Gardner关系指数b（仅当relation='gardner'时使用）",
        gt=0,
        le=1.0
    )

    constant_density: float = Field(
        default=2200.0,
        description="常数密度值 kg/m³（仅当relation='constant'时使用）",
        gt=1000,
        le=5000
    )

    output_unit: Literal['kg/m3', 'g/cm3'] = Field(
        default='kg/m3',
        description="输出密度单位：'kg/m3' 或 'g/cm3'"
    )

    @field_validator('velocity_model_json')
    @classmethod
    def validate_velocity_json(cls, v):
        """Validate velocity_model_json is valid JSON

        支持两种格式：
        1. 2D网格: {"velocity": [[...]], ...}
        2. 1D层状: {"velocities": [...], "thicknesses": [...]}（来自velocity_model_builder）
        """
        try:
            data = json.loads(v)
            # 检查是否为2D网格模型
            has_2d = 'velocity' in data
            # 检查是否为1D层状模型
            has_1d = 'velocities' in data

            if not has_2d and not has_1d:
                raise ValueError(
                    "velocity_model_json must contain 'velocity' (2D) or "
                    "'velocities' (1D layered) key"
                )
            return v
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON format: {e}")


def density_model_builder_tool(
    velocity_model_json: str,
    relation: str = 'gardner',
    gardner_a: float = 1.741,
    gardner_b: float = 0.25,
    constant_density: float = 2200.0,
    output_unit: str = 'kg/m3'
) -> str:
    """密度模型构建工具

    根据速度模型使用经验关系式生成密度模型。

    物理原理：
    - Gardner关系：ρ = 1.741 × (vp/1000)^0.25 (vp in m/s, ρ in g/cm³)
    - Ludwig-Nafe关系：ρ = 1.0 + 0.7v (v in km/s, ρ in g/cm³)
    - Brocher关系：多项式拟合（适用于地壳岩石）

    适用场景：
    - 从速度模型自动生成密度模型（正演建模）
    - 缺少密度测井数据时的快速估算
    - AVO/AVA分析的模型准备

    Args:
        velocity_model_json: 速度模型JSON字符串
        relation: 经验关系式
        gardner_a: Gardner关系系数a
        gardner_b: Gardner关系指数b
        constant_density: 常数密度值(kg/m³)
        output_unit: 输出单位

    Returns:
        JSON字符串，包含：
        - status: 'success' 或 'error'
        - density_model: 密度模型JSON
        - statistics: 密度统计信息
        - interpretation: 中文解释
    """
    try:
        import sys
        print(f"\n[DEBUG] density_model_builder called", file=sys.stderr, flush=True)
        print(f"[DEBUG] velocity_model_json type: {type(velocity_model_json)}", file=sys.stderr, flush=True)
        print(f"[DEBUG] velocity_model_json (first 200 chars): {str(velocity_model_json)[:200]}", file=sys.stderr, flush=True)

        # Parse velocity model JSON with enhanced error handling
        try:
            velocity_model = json.loads(velocity_model_json)
            print(f"[DEBUG] json.loads successful, type: {type(velocity_model)}", file=sys.stderr, flush=True)

            # Check if we got a string instead of a dict (double encoding)
            if isinstance(velocity_model, str):
                print(f"[WARN] Double-encoded JSON detected, parsing again", file=sys.stderr, flush=True)
                velocity_model = json.loads(velocity_model)

        except (json.JSONDecodeError, TypeError) as e:
            print(f"[ERROR] JSON parsing failed: {e}", file=sys.stderr, flush=True)
            raise ValueError(
                f"❌ JSON 解析失败: {e}\n"
                f"收到的数据类型: {type(velocity_model_json)}\n"
                f"数据前100字符: {str(velocity_model_json)[:100]}"
            )

        print(f"[DEBUG] Parsed velocity_model keys: {list(velocity_model.keys())}", file=sys.stderr, flush=True)

        # 检测输入格式
        is_layered = 'velocities' in velocity_model
        is_2d = 'velocity' in velocity_model

        if is_layered:
            # 1D层状模型格式（来自velocity_model_builder）
            velocities = np.array(velocity_model['velocities'], dtype=np.float32)
            thicknesses = np.array(velocity_model['thicknesses'], dtype=np.float32)

            # 直接对velocities数组应用Gardner关系
            from .external.model_builder.density_builder import gardner_relation

            kwargs_local = {}
            if relation == 'gardner':
                kwargs_local = {'a': gardner_a, 'b': gardner_b}

            if relation == 'gardner':
                rho_gcm3 = gardner_relation(velocities, **kwargs_local)
            elif relation == 'constant':
                rho_gcm3 = np.full_like(velocities, constant_density / 1000.0)  # Convert to g/cm³
            else:
                return json.dumps({
                    'status': 'error',
                    'error': f"对于层状模型，当前仅支持 'gardner' 和 'constant' 关系",
                    'interpretation': f"❌ 不支持的关系式：{relation}"
                }, ensure_ascii=False, indent=2)

            # 转换单位
            if output_unit == 'kg/m3':
                densities = rho_gcm3 * 1000.0
            else:
                densities = rho_gcm3

            # 计算统计信息
            stats = {
                'min': float(np.min(densities)),
                'max': float(np.max(densities)),
                'mean': float(np.mean(densities)),
                'std': float(np.std(densities)),
                'shape': list(densities.shape)
            }

            # 构建层状密度模型（与velocity_model格式一致）
            density_model_data = {
                'densities': densities.tolist(),
                'thicknesses': thicknesses.tolist(),
                'depths': velocity_model.get('depths', []),
                'num_layers': len(densities),
                'total_depth': float(np.sum(thicknesses))
            }

            # 生成解释
            interpretation = f"""✅ 密度模型构建成功

📊 统计信息：
   - 密度范围：{stats['min']:.0f} - {stats['max']:.0f} {output_unit}
   - 平均密度：{stats['mean']:.0f} {output_unit}
   - 标准差：{stats['std']:.1f} {output_unit}
   - 层数：{len(densities)}

🔬 关系式：{relation.capitalize()}'s relation

💡 物理含义：
   - 密度与速度正相关
   - 典型沉积岩：2000-2500 kg/m³
   - 典型基岩：2500-3000 kg/m³

📝 使用说明：
   - 可视化: velocity_model_plotter(model_json=json.dumps(results字段))
   - 质量检查: model_quality_checker(model_json=json.dumps(results字段))

⚠️ **重要警告**:
   - 不要添加 'nx', 'nz' 等字段
   - 不要修改 'densities' 为嵌套列表 [[...]]
   - 直接使用 results 字段，不做任何转换！
"""

            return json.dumps({
                'status': 'success',
                'results': density_model_data,
                'statistics': stats,
                'relation': relation,
                'interpretation': interpretation
            }, ensure_ascii=False, indent=2)

        elif is_2d:
            # 2D网格模型格式（原有处理逻辑）
            kwargs = {}
            if relation == 'gardner':
                kwargs = {'a': gardner_a, 'b': gardner_b}
            elif relation == 'constant':
                kwargs = {'value': constant_density}

            result = build_density_from_velocity(
                velocity_model=velocity_model,
                relation=relation,
                output_unit=output_unit,
                **kwargs
            )

            if result['status'] == 'error':
                return json.dumps({
                    'status': 'error',
                    'error': result.get('error', 'Unknown error'),
                    'error_type': result.get('error_type', 'Unknown'),
                    'interpretation': f"❌ 密度模型构建失败：{result.get('error', 'Unknown error')}"
                }, ensure_ascii=False, indent=2)

            # Extract results
            stats = result['statistics']
            metadata = result['metadata']

            # Generate interpretation
            interpretation = f"""✅ 密度模型构建成功

📊 统计信息：
   - 密度范围：{stats['min']:.0f} - {stats['max']:.0f} {output_unit}
   - 平均密度：{stats['mean']:.0f} {output_unit}
   - 标准差：{stats['std']:.1f} {output_unit}
   - 模型形状：{stats['shape']}

🔬 关系式：{metadata['relation_description']}

💡 物理含义：
   - 密度与速度正相关
   - 典型沉积岩：2000-2500 kg/m³
   - 典型基岩：2500-3000 kg/m³
"""

            # Prepare density model for output (without full array to save tokens)
            density_model_summary = {
                'shape': stats['shape'],
                'unit': output_unit,
                'min': stats['min'],
                'max': stats['max'],
                'mean': stats['mean']
            }

            return json.dumps({
                'status': 'success',
                'density_model_summary': density_model_summary,
                'statistics': stats,
                'relation': relation,
                'metadata': metadata,
                'interpretation': interpretation
            }, ensure_ascii=False, indent=2)
        else:
            return json.dumps({
                'status': 'error',
                'error': "无效的velocity_model格式",
                'interpretation': "❌ 输入格式错误"
            }, ensure_ascii=False, indent=2)

    except Exception as e:
        import traceback
        return json.dumps({
            'status': 'error',
            'error': str(e),
            'error_type': type(e).__name__,
            'traceback': traceback.format_exc(),
            'interpretation': f"❌ 密度模型构建工具执行失败：{str(e)}"
        }, ensure_ascii=False, indent=2)


# Create StructuredTool
DENSITY_MODEL_BUILDER_TOOL = StructuredTool.from_function(
    func=density_model_builder_tool,
    name="density_model_builder",
    description="""密度模型构建器 - 从速度模型生成密度模型（Vp → ρ转换）

**何时使用此工具**：
- 需要从速度模型生成密度模型
- 进行Vp到ρ的转换
- 准备AVO/AVA分析所需的密度信息
- 缺少密度测井数据时的快速估算

**方法特点**：
- 基于经验关系式（Gardner/Ludwig-Nafe/Brocher）
- Gardner关系：ρ = a × (vp/1000)^b
- 支持多种地质环境（沉积岩/基岩/海洋）
- 极快计算（<0.1秒），无需迭代

**输入**：速度模型JSON（包含velocity数组）
**输出**：密度模型统计信息 + 关系式元数据 + 中文解释

**典型查询**：
- "我需要从速度模型生成密度模型"
- "用Gardner关系计算密度"
- "如何将vp转换为rho？"
- "我有速度模型，需要密度信息做AVO分析"

**典型流程**：
1. 使用velocity_model_loader加载速度模型（获得vp）
2. 使用density_model_builder生成密度模型（vp → ρ）
3. 将两者输入到正演引擎（acoustic_wave_forward_2d等）

**关键词**: density model, builder, vp, rho, ρ, 密度模型, 速度转密度,
Gardner relation, Gardner关系, velocity to density, vp to rho, AVO,
密度生成, 密度构建, 密度计算
""",
    args_schema=DensityModelBuilderInput,
    strict=True
)


# ============================================================================
# Tool 2: Velocity Model Loader
# ============================================================================

class VelocityModelLoaderInput(BaseModel):
    """Input schema for velocity_model_loader tool"""

    source: Literal['layered', 'gradient', 'standard', 'file', 'custom'] = Field(
        description=(
            "速度模型来源：\n"
            "- 'layered': 创建层状模型（需要layers）\n"
            "- 'gradient': 创建梯度模型（需要gradient参数）\n"
            "- 'standard': 从标准库加载（需要model_name）\n"
            "- 'file': 从文件加载（需要filepath）\n"
            "- 'custom': 自定义均匀模型（需要velocity, nx, nz）"
        )
    )

    # Layered model parameters
    layers: Optional[List[List[float]]] = Field(
        default=None,
        description=(
            "层状模型参数（仅source='layered'时使用）。\n"
            "格式：[[velocity1, thickness1], [velocity2, thickness2], ...]\n"
            "velocity单位：m/s，thickness单位：m\n"
            "示例：[[2000, 100], [3000, 200]]表示2层模型"
        )
    )

    # Gradient model parameters
    v0: Optional[float] = Field(
        default=None,
        description="初始速度（仅source='gradient'时使用），单位：m/s",
        gt=0,
        le=10000
    )

    gradient: Optional[float] = Field(
        default=None,
        description=(
            "速度梯度（仅source='gradient'时使用）\n"
            "对于linear：dv/dz in (m/s)/m\n"
            "对于exponential：相对增长率 1/m"
        )
    )

    gradient_type: Literal['linear', 'exponential'] = Field(
        default='linear',
        description="梯度类型：'linear'或'exponential'"
    )

    # Standard model parameters
    model_name: Optional[str] = Field(
        default=None,
        description=(
            "标准模型名称（仅source='standard'时使用）：\n"
            "- 'two_layer': 两层模型\n"
            "- 'three_layer': 三层模型\n"
            "- 'gradient_simple': 简单梯度模型\n"
            "- 'homogeneous': 均匀模型"
        )
    )

    # File parameters
    filepath: Optional[str] = Field(
        default=None,
        description="文件路径（仅source='file'时使用），JSON格式"
    )

    # Custom uniform model parameters
    velocity: Optional[float] = Field(
        default=None,
        description="均匀速度值（仅source='custom'时使用），单位：m/s",
        gt=0,
        le=10000
    )

    # Common grid parameters
    nx: int = Field(
        default=100,
        description="X方向网格点数",
        ge=10,
        le=1000
    )

    nz: int = Field(
        default=100,
        description="Z方向网格点数",
        ge=10,
        le=1000
    )

    dx: float = Field(
        default=10.0,
        description="X方向网格间距（m）",
        gt=0,
        le=1000
    )

    dz: float = Field(
        default=10.0,
        description="Z方向网格间距（m）",
        gt=0,
        le=1000
    )

    @field_validator('layers')
    @classmethod
    def validate_layers(cls, v, info):
        """Validate layers format"""
        if v is not None:
            if len(v) < 1:
                raise ValueError("layers: 至少需要1层")
            for i, layer in enumerate(v):
                if len(layer) != 2:
                    raise ValueError(f"layers[{i}]: 每层必须是 [velocity, thickness] 格式")
                if layer[0] <= 0:
                    raise ValueError(f"layers[{i}]: velocity必须>0")
                if layer[1] <= 0:
                    raise ValueError(f"layers[{i}]: thickness必须>0")
        return v


def velocity_model_loader_tool(
    source: str,
    layers: Optional[List[List[float]]] = None,
    v0: Optional[float] = None,
    gradient: Optional[float] = None,
    gradient_type: str = 'linear',
    model_name: Optional[str] = None,
    filepath: Optional[str] = None,
    velocity: Optional[float] = None,
    nx: int = 100,
    nz: int = 100,
    dx: float = 10.0,
    dz: float = 10.0
) -> str:
    """速度模型加载工具

    从各种来源加载或创建速度模型。

    功能：
    1. 层状模型：指定各层速度和厚度
    2. 梯度模型：线性或指数梯度
    3. 标准模型：预定义的典型模型
    4. 文件加载：从JSON文件加载
    5. 自定义模型：均匀速度模型

    适用场景：
    - 为正演建模准备速度模型
    - 创建理论模型进行测试
    - 从文件加载实际测量的速度模型

    Args:
        source: 模型来源
        layers: 层状模型参数
        v0: 初始速度
        gradient: 速度梯度
        gradient_type: 梯度类型
        model_name: 标准模型名称
        filepath: 文件路径
        velocity: 均匀速度值
        nx, nz: 网格点数
        dx, dz: 网格间距

    Returns:
        JSON字符串，包含：
        - status: 'success' 或 'error'
        - velocity_model: 速度模型JSON
        - statistics: 速度统计信息
        - interpretation: 中文解释
    """
    try:
        # Load/create velocity model based on source
        if source == 'layered':
            if layers is None:
                raise ValueError("source='layered'需要提供layers参数")
            layers_tuples = [(layer[0], layer[1]) for layer in layers]
            result = create_layered_model(layers=layers_tuples, nx=nx, dx=dx, dz=dz)

        elif source == 'gradient':
            if v0 is None or gradient is None:
                raise ValueError("source='gradient'需要提供v0和gradient参数")
            result = create_gradient_model(
                v0=v0,
                gradient=gradient,
                nz=nz,
                nx=nx,
                dx=dx,
                dz=dz,
                gradient_type=gradient_type
            )

        elif source == 'standard':
            if model_name is None:
                raise ValueError("source='standard'需要提供model_name参数")
            result = get_standard_model(name=model_name)

        elif source == 'file':
            if filepath is None:
                raise ValueError("source='file'需要提供filepath参数")
            result = load_velocity_model(source='file', filepath=filepath)

        elif source == 'custom':
            if velocity is None:
                raise ValueError("source='custom'需要提供velocity参数")
            velocity_array = np.full((nz, nx), velocity, dtype=np.float32)
            result = load_velocity_model(
                source='array',
                array=velocity_array,
                dx=dx,
                dz=dz,
                model_type='custom_uniform'
            )

        else:
            raise ValueError(f"Unknown source: {source}")

        if result['status'] == 'error':
            return json.dumps({
                'status': 'error',
                'error': result.get('error', 'Unknown error'),
                'error_type': result.get('error_type', 'Unknown'),
                'interpretation': f"❌ 速度模型加载失败：{result.get('error', 'Unknown error')}"
            }, ensure_ascii=False, indent=2)

        # Extract results
        velocity_array = result['velocity']
        v_min = float(np.min(velocity_array))
        v_max = float(np.max(velocity_array))
        v_mean = float(np.mean(velocity_array))

        # Generate interpretation
        interpretation = f"""✅ 速度模型加载成功

📊 模型信息：
   - 形状：{nz} × {nx} (nz × nx)
   - 网格间距：dx={dx}m, dz={dz}m
   - 模型尺寸：{nx*dx}m × {nz*dz}m

📈 速度统计：
   - 速度范围：{v_min:.0f} - {v_max:.0f} m/s
   - 平均速度：{v_mean:.0f} m/s

📁 来源：{source}
"""

        if source == 'layered' and layers:
            interpretation += f"\n🏔️ 层数：{len(layers)}层"
        elif source == 'gradient':
            interpretation += f"\n📐 梯度类型：{gradient_type}"

        # Prepare velocity model JSON
        velocity_model_json = {
            'velocity': velocity_array.tolist(),
            'nx': int(result['nx']),
            'nz': int(result['nz']),
            'dx': float(result['dx']),
            'dz': float(result['dz']),
            'metadata': convert_numpy_to_python(result.get('metadata', {}))
        }

        # For output, provide summary instead of full array
        velocity_model_summary = {
            'shape': [int(result['nz']), int(result['nx'])],
            'nx': int(result['nx']),
            'nz': int(result['nz']),
            'dx': float(result['dx']),
            'dz': float(result['dz']),
            'v_min': v_min,
            'v_max': v_max,
            'v_mean': v_mean
        }

        return json.dumps({
            'status': 'success',
            'velocity_model_json': json.dumps(velocity_model_json),
            'velocity_model_summary': velocity_model_summary,
            'interpretation': interpretation
        }, ensure_ascii=False, indent=2)

    except Exception as e:
        import traceback
        return json.dumps({
            'status': 'error',
            'error': str(e),
            'error_type': type(e).__name__,
            'traceback': traceback.format_exc(),
            'interpretation': f"❌ 速度模型加载工具执行失败：{str(e)}"
        }, ensure_ascii=False, indent=2)


# Create StructuredTool
VELOCITY_MODEL_LOADER_TOOL = StructuredTool.from_function(
    func=velocity_model_loader_tool,
    name="velocity_model_loader",
    description="""速度模型加载器 - 创建或加载各种类型的速度模型

**何时使用此工具**：
- 创建层状速度模型（layered）
- 创建梯度速度模型（gradient）
- 创建均匀速度场（custom/uniform）
- 加载标准速度模型（marmousi等）
- 准备正演建模的速度输入

**方法特点**：
- 支持5种模型来源（layered/gradient/standard/file/custom）
- 层状模型：指定每层速度和厚度
- 梯度模型：线性或指数梯度
- 自定义模型：均匀速度场
- 极快计算（<0.1秒）

**输入**：模型参数（layers/gradient/velocity等）+ 网格参数（nx, nz, dx, dz）
**输出**：速度模型JSON + 统计信息 + 中文解释

**典型查询**：
- "建立一个层状速度模型"
- "创建3层速度模型用于正演模拟"
- "加载marmousi标准速度模型"
- "我想要一个均匀速度场，速度是3000m/s"
- "构建一个速度随深度线性增加的模型"
- "我需要准备一个速度模型作为正演建模的输入"

**典型流程**：
1. 使用velocity_model_loader创建速度模型
2. （可选）使用density_model_builder生成密度模型
3. （可选）使用model_quality_checker进行QC
4. 将模型输入到正演引擎（acoustic_wave_forward_2d等）

**关键词**: velocity model, loader, 速度模型, 速度场, layered model, 层状模型,
gradient model, 梯度模型, uniform velocity, 均匀速度, velocity field,
正演输入, 模型创建, 模型加载, marmousi, vp model
""",
    args_schema=VelocityModelLoaderInput,
    strict=True
)


# ============================================================================
# Export Tools
# ============================================================================

MODEL_BUILDER_TOOLS = [
    DENSITY_MODEL_BUILDER_TOOL,
    VELOCITY_MODEL_LOADER_TOOL
]

__all__ = [
    'DENSITY_MODEL_BUILDER_TOOL',
    'VELOCITY_MODEL_LOADER_TOOL',
    'MODEL_BUILDER_TOOLS',
    'density_model_builder_tool',
    'velocity_model_loader_tool',
    'DensityModelBuilderInput',
    'VelocityModelLoaderInput'
]
