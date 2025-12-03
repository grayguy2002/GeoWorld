"""地震正演引擎工具库 (Seismic Forward Modeling Engines)

Phase 10: 专业2D地震正演工具

本模块包含基于专业库的地震正演引擎工具：
1. acoustic_wave_forward_2d - 2D声波方程FDTD正演（Devito）
2. ray_tracing_solver - 射线追踪求解器（PyKonal）
3. reflectivity_method_1d - 1D反射率法合成地震记录

工具设计原则：
- 统一的JSON返回格式
- 完整的参数验证（Pydantic）
- CFL稳定性自动检查
- 计算量预警（大模型提示）
- 详细的P0/P1元数据

参考：
- Phase 10计划: docs/plan/SEISMIC_FORWARD_TOOLKIT_EXPANSION.md
"""

from __future__ import annotations

import json
import numpy as np
from typing import List, Tuple, Dict, Any, Optional
from pydantic import BaseModel, Field, field_validator
from langchain_core.tools import StructuredTool

# Import external adapters
from .external.devito import acoustic_forward_2d as _acoustic_forward_2d
from .external.devito import check_cfl_stability
from .external.pykonal import ray_tracing_2d as _ray_tracing_2d
from .external.reflectivity import reflectivity_1d as _reflectivity_1d, LayerModel


# ============================================================================
# Helper Functions
# ============================================================================

def convert_numpy_to_python(obj: Any) -> Any:
    """Convert numpy types to native Python types for JSON serialization

    Compatible with NumPy 2.0+ (np.float_ and np.int_ removed).

    Args:
        obj: Object that may contain numpy types

    Returns:
        Object with all numpy types converted to Python types
    """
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
        return type(obj)(convert_numpy_to_python(item) for item in obj)
    else:
        return obj


# ============================================================================
# Pydantic Schemas
# ============================================================================

class AcousticWaveForward2DInput(BaseModel):
    """2D声波方程FDTD正演输入参数

    这个工具使用Devito库执行2D声波方程时域有限差分（FDTD）正演建模。

    适用场景：
    - 复杂2D地质模型的波场模拟
    - 偏移成像算法验证
    - 地震波传播机制研究
    - 教学演示（小模型）

    不适用：
    - 3D模型（仅支持2D）
    - 弹性波模拟（仅声波）
    - 快速原型（计算量大）
    """

    velocity_model_json: str = Field(
        description=(
            "速度模型的JSON字符串，必须包含以下字段：\n"
            "  - 'nx': x方向网格点数 (int)\n"
            "  - 'nz': z方向网格点数 (int)\n"
            "  - 'velocity': 2D速度数组 (m/s)，形状为(nx, nz)\n"
            "示例：'{\"nx\": 200, \"nz\": 200, \"velocity\": [[3000, ...], ...]}'\n"
            "通常从 velocity_model_builder 工具获取"
        )
    )

    source_x: float = Field(
        description="震源X坐标（网格索引），范围 [0, nx-1]",
        ge=0
    )

    source_z: float = Field(
        description="震源Z深度（网格索引），范围 [0, nz-1]",
        ge=0
    )

    receiver_x_list: List[float] = Field(
        description=(
            "接收器X坐标列表（网格索引）。\n"
            "例如：[0, 10, 20, 30, ...190] 表示沿X方向等间隔分布的接收器"
        ),
        min_length=1
    )

    receiver_z: float = Field(
        description="接收器Z深度（网格索引），通常为固定值",
        ge=0
    )

    time_range: Tuple[float, float] = Field(
        default=(0.0, 1.0),
        description=(
            "时间范围 (t_start, t_end) in seconds。\n"
            "默认 (0.0, 1.0) 表示记录1秒。\n"
            "建议：根据模型深度和速度确定，一般 0.5-2.0秒"
        )
    )

    dt: float = Field(
        default=0.001,
        description=(
            "时间采样间隔 (s)。必须满足CFL稳定性条件。\n"
            "典型值：0.0005 - 0.002 s。\n"
            "⚠️ CFL条件：c_max * dt * sqrt(1/dx² + 1/dz²) ≤ 0.707"
        ),
        gt=0
    )

    spacing_x: float = Field(
        default=10.0,
        description="X方向网格间距 (m)。典型值：5-20m",
        gt=0
    )

    spacing_z: float = Field(
        default=10.0,
        description="Z方向网格间距 (m)。典型值：5-20m",
        gt=0
    )

    source_frequency: float = Field(
        default=15.0,
        description=(
            "震源Ricker子波主频 (Hz)。\n"
            "低频：5-15 Hz（深部勘探）\n"
            "高频：20-40 Hz（浅部勘探）"
        ),
        gt=0,
        le=100
    )

    snapshot_interval: int = Field(
        default=20,
        description=(
            "波场快照保存间隔（时间步数）。\n"
            "例如：20 表示每20个时间步保存一次波场。\n"
            "较大值可减少内存占用"
        ),
        gt=0
    )

    boundary_damping: int = Field(
        default=40,
        description=(
            "边界衰减层宽度（网格点数）。\n"
            "用于吸收边界反射。典型值：30-50。\n"
            "设为0则禁用边界衰减"
        ),
        ge=0
    )

    @field_validator('time_range')
    @classmethod
    def validate_time_range(cls, v):
        t_start, t_end = v
        if t_start >= t_end:
            raise ValueError(f"t_end ({t_end}) must be > t_start ({t_start})")
        if t_end - t_start > 5.0:
            raise ValueError(
                f"Time range too large: {t_end - t_start:.2f}s. "
                "Recommended: < 5.0s to control computation time"
            )
        return v


# ============================================================================
# Tool Functions
# ============================================================================

def acoustic_wave_forward_2d_tool(
    velocity_model_json: str,
    source_x: float,
    source_z: float,
    receiver_x_list: List[float],
    receiver_z: float,
    time_range: Tuple[float, float] = (0.0, 1.0),
    dt: float = 0.001,
    spacing_x: float = 10.0,
    spacing_z: float = 10.0,
    source_frequency: float = 15.0,
    snapshot_interval: int = 20,
    boundary_damping: int = 40
) -> str:
    """2D声波方程FDTD正演建模工具（基于Devito）

    这个工具执行专业的2D声波波动方程正演，使用时域有限差分（FDTD）方法
    求解声波方程：∂²p/∂t² = c²∇²p

    物理原理：
    - 声波近似（忽略S波）
    - 各向同性介质
    - 时域有限差分（FDTD）数值求解
    - 吸收边界条件

    适用场景：
    - 复杂2D地质结构的波场模拟
    - 地震偏移成像算法验证
    - 波场传播机制研究
    - 合成地震记录生成

    Args:
        velocity_model_json: 速度模型JSON字符串
        source_x: 震源X坐标（网格索引）
        source_z: 震源Z深度（网格索引）
        receiver_x_list: 接收器X坐标列表
        receiver_z: 接收器Z深度
        time_range: 时间范围 (t_start, t_end) in seconds
        dt: 时间步长 (s)
        spacing_x: X方向网格间距 (m)
        spacing_z: Z方向网格间距 (m)
        source_frequency: 震源主频 (Hz)
        snapshot_interval: 波场快照间隔
        boundary_damping: 边界衰减层宽度

    Returns:
        JSON字符串，包含：
        - status: "success" 或 "error"
        - wavefield_snapshots: 波场快照列表（如需可视化）
        - seismograms: 地震记录
        - metadata: 模拟参数和质量指标
        - warnings: 警告信息列表
        - interpretation: 中文解释和建议

    Example:
        >>> # 先构建速度模型
        >>> vm_result = velocity_model_builder([2000, 3000], [500, 800])
        >>> vm_json = json.loads(vm_result)["results"]
        >>>
        >>> # 执行2D FDTD正演
        >>> result = acoustic_wave_forward_2d_tool(
        ...     velocity_model_json=json.dumps(vm_json),
        ...     source_x=100,
        ...     source_z=20,
        ...     receiver_x_list=[10, 30, 50, 70, 90],
        ...     receiver_z=20,
        ...     time_range=(0.0, 1.0),
        ...     dt=0.001
        ... )
        >>> print(json.loads(result)["status"])
        success
    """
    try:
        # 解析速度模型JSON
        try:
            velocity_model_dict = json.loads(velocity_model_json)
        except json.JSONDecodeError as e:
            return json.dumps({
                "status": "error",
                "error": f"Invalid JSON: {str(e)}",
                "error_type": "JSONDecodeError",
                "interpretation": "❌ 速度模型JSON格式错误，请检查输入"
            }, ensure_ascii=False, indent=2)

        # 验证必需字段
        required_fields = ['nx', 'nz', 'velocity']
        for field in required_fields:
            if field not in velocity_model_dict:
                return json.dumps({
                    "status": "error",
                    "error": f"Missing required field: {field}",
                    "error_type": "ValidationError",
                    "interpretation": f"❌ 速度模型缺少必需字段: {field}"
                }, ensure_ascii=False, indent=2)

        # 构建velocity_model参数
        velocity_model = {
            'nx': int(velocity_model_dict['nx']),
            'nz': int(velocity_model_dict['nz']),
            'velocity': np.array(velocity_model_dict['velocity'], dtype=np.float32)
        }

        nx, nz = velocity_model['nx'], velocity_model['nz']

        # 验证坐标范围
        if not (0 <= source_x < nx):
            return json.dumps({
                "status": "error",
                "error": f"source_x ({source_x}) out of range [0, {nx-1}]",
                "error_type": "ValidationError"
            }, ensure_ascii=False, indent=2)

        if not (0 <= source_z < nz):
            return json.dumps({
                "status": "error",
                "error": f"source_z ({source_z}) out of range [0, {nz-1}]",
                "error_type": "ValidationError"
            }, ensure_ascii=False, indent=2)

        # 构建接收器位置列表
        receiver_positions = [(float(x), float(receiver_z)) for x in receiver_x_list]

        # 调用底层FDTD求解器
        result = _acoustic_forward_2d(
            velocity_model=velocity_model,
            source_position=(float(source_x), float(source_z)),
            receiver_positions=receiver_positions,
            time_range=time_range,
            dt=dt,
            spacing=(float(spacing_x), float(spacing_z)),
            source_frequency=float(source_frequency),
            snapshot_interval=int(snapshot_interval),
            boundary_damping=int(boundary_damping)
        )

        # 检查结果状态
        if result['status'] == 'error':
            error_dict = {
                **result,
                "interpretation": f"❌ FDTD正演失败：{result.get('error', 'Unknown error')}"
            }
            error_dict = convert_numpy_to_python(error_dict)
            return json.dumps(error_dict, ensure_ascii=False, indent=2)

        # 成功：生成解释文本
        metadata = result['metadata']
        warnings_list = result.get('warnings', [])

        interpretation = f"""✅ 2D声波FDTD正演完成

📊 模拟参数：
  - 模型尺寸: {nx} × {nz} 网格点
  - 网格间距: {spacing_x} × {spacing_z} m
  - 时间步长: {dt} s
  - 总时间步: {metadata['n_time_steps']}
  - 震源频率: {source_frequency} Hz

🎯 CFL稳定性：
  - CFL数: {metadata['cfl_number']:.4f}
  - 状态: {'✓ 稳定' if metadata['cfl_stable'] else '✗ 不稳定'}

📡 数据采集：
  - 接收器数量: {metadata['n_receivers']}
  - 波场快照数: {metadata['n_snapshots']}

🔍 速度模型：
  - 速度范围: {metadata['velocity_range'][0]:.0f} - {metadata['velocity_range'][1]:.0f} m/s
"""

        if warnings_list:
            interpretation += "\n⚠️ 警告信息：\n"
            for warning in warnings_list:
                interpretation += f"  - {warning}\n"

        interpretation += "\n💡 建议：\n"
        if nx * nz < 100 * 100:
            interpretation += "  - ✓ 小模型，计算快速\n"
        elif nx * nz < 300 * 300:
            interpretation += "  - 中等模型，计算时间约30秒-2分钟\n"
        else:
            interpretation += "  - ⚠️ 大模型，计算时间可能较长（>2分钟）\n"

        interpretation += "  - 可使用 visualize_wavefield 工具查看波场传播动画\n"
        interpretation += "  - 可使用 wavefield_analyzer 工具分析地震记录"

        # 生成地震记录摘要
        seismogram_summary = {
            "n_receivers": len(result['seismograms'].receiver_positions),
            "n_time_samples": len(result['seismograms'].time_axis),
            "time_range": (float(result['seismograms'].time_axis[0]),
                          float(result['seismograms'].time_axis[-1]))
        }

        # 生成波场快照摘要
        wavefield_summary = {
            "n_snapshots": len(result['wavefield_snapshots']),
            "snapshot_times": [float(snap.time) for snap in result['wavefield_snapshots']]
        }

        # 准备序列化结果（简化版，不包含大数组）
        result_dict = {
            "status": "success",
            "seismogram_summary": seismogram_summary,
            "wavefield_summary": wavefield_summary,
            "metadata": metadata,
            "warnings": warnings_list,
            "interpretation": interpretation,
            # 注意：完整数据（波场快照、地震记录）存储在内部，
            # 可通过后续可视化工具访问
        }

        # 转换numpy类型为Python原生类型
        result_dict = convert_numpy_to_python(result_dict)

        return json.dumps(result_dict, ensure_ascii=False, indent=2)

    except Exception as e:
        import traceback
        return json.dumps({
            "status": "error",
            "error": str(e),
            "error_type": type(e).__name__,
            "traceback": traceback.format_exc(),
            "interpretation": f"❌ 未知错误：{str(e)}"
        }, ensure_ascii=False, indent=2)


# ============================================================================
# StructuredTool Wrappers
# ============================================================================

ACOUSTIC_WAVE_FORWARD_2D_TOOL = StructuredTool.from_function(
    func=acoustic_wave_forward_2d_tool,
    name="acoustic_wave_forward_2d",
    description="""2D声波方程FDTD正演工具 - 专业波场模拟（基于Devito）

⚠️ **这是专业的2D FDTD正演工具，计算量较大，适用于复杂地质模型研究**

**何时使用此工具**（专业研究场景）：
• 复杂2D地质结构的精确波场模拟
• 地震偏移成像算法验证
• 波场传播机制深入研究
• 合成地震记录生成（用于专业研究）
• 需要波场快照可视化的场景

**典型用户查询**：
• "用FDTD方法模拟2D声波传播" ✅ 使用此工具
• "计算盐丘模型的波场" ✅ 使用此工具
• "生成波场快照动画" ✅ 使用此工具
• "精确模拟地震波在复杂构造中的传播" ✅ 使用此工具

**不要用于**（使用其他工具）：
• "快速验证速度模型" ❌ 应使用 seismic_forward_1d（更快）
• "生成CMP道集" ❌ 应使用 simulate_seismic_cmp_gather
• "3D波场模拟" ❌ 不支持（仅2D）
• "弹性波模拟" ❌ 不支持（仅声波）

**工作流**:
1. velocity_model_builder → 构建2D速度模型
2. forward_model_qc → 检查CFL稳定性（可选）
3. acoustic_wave_forward_2d → 执行FDTD正演
4. visualize_wavefield → 波场可视化
5. wavefield_analyzer → 波场分析

**核心特性**：
- 物理方法：时域有限差分（FDTD）
- 波动方程：∂²p/∂t² = c²∇²p（2D声波）
- 边界条件：吸收边界层（减少反射）
- 计算成本：高（建议模型<500x500）
- 输出格式：JSON（包含波场快照和地震记录元数据）

**计算量估算**：
- 小模型（100x100）：~5-10秒
- 中等模型（300x300）：~30秒-2分钟
- 大模型（500x500）：~2-5分钟
- 超大模型（>500x500）：⚠️ 不推荐，时间过长

**P0: 假设与限制**：
- 假设：声波近似、各向同性、2D平面波、恒定密度
- 限制：仅2D（无3D）、无弹性波、CPU计算（无GPU）、大模型慢""",
    args_schema=AcousticWaveForward2DInput,
    strict=True
)


# ============================================================================
# 2. RAY TRACING SOLVER (PyKonal Fast Marching Method)
# ============================================================================

class RayTracingSolverInput(BaseModel):
    """射线追踪求解器输入参数 (Ray Tracing Solver)

    基于PyKonal的Fast Marching Method求解Eikonal方程，计算走时场和射线路径。

    适用场景：
    - 初至波走时计算
    - 射线路径可视化
    - 速度模型质量检查
    - 快速正演（比FDTD快10-100倍）

    不适用：
    - 波形细节模拟（仅走时，无振幅）
    - 多次波分析（仅初至波）
    - 复杂波动现象（绕射、散射等）

    物理方程: |∇T| = 1/c (Eikonal equation)
    """
    velocity_model_json: str = Field(
        description="速度模型JSON字符串，格式: {nx, nz, velocity}。"
                   "velocity为2D数组 (nx行 × nz列)，单位m/s"
    )

    source_x: float = Field(
        ge=0,
        description="震源X坐标（网格索引）"
    )

    source_z: float = Field(
        ge=0,
        description="震源Z坐标（网格索引，通常为深度）"
    )

    receiver_x_list: List[float] = Field(
        min_length=1,
        description="接收器X坐标列表（网格索引）"
    )

    receiver_z: float = Field(
        ge=0,
        description="接收器Z坐标（网格索引，所有接收器共享）"
    )

    spacing_x: float = Field(
        default=10.0,
        gt=0,
        description="X方向网格间距（米）"
    )

    spacing_z: float = Field(
        default=10.0,
        gt=0,
        description="Z方向网格间距（米）"
    )

    trace_rays: bool = Field(
        default=True,
        description="是否追踪射线路径（False时仅计算走时场）"
    )

    @field_validator('velocity_model_json')
    @classmethod
    def validate_velocity_json(cls, v: str) -> str:
        """验证速度模型JSON格式"""
        try:
            model = json.loads(v)
            if 'nx' not in model or 'nz' not in model or 'velocity' not in model:
                raise ValueError("velocity_model_json must contain 'nx', 'nz', 'velocity'")
            return v
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON format: {e}")


def ray_tracing_solver_tool(
    velocity_model_json: str,
    source_x: float,
    source_z: float,
    receiver_x_list: List[float],
    receiver_z: float,
    spacing_x: float = 10.0,
    spacing_z: float = 10.0,
    trace_rays: bool = True
) -> str:
    """射线追踪求解器 - Fast Marching Method求解Eikonal方程

    基于PyKonal库的Fast Marching Method，快速计算初至波走时场和射线路径。

    Args:
        velocity_model_json: 速度模型JSON字符串
        source_x: 震源X坐标（网格索引）
        source_z: 震源Z坐标（网格索引）
        receiver_x_list: 接收器X坐标列表
        receiver_z: 接收器Z坐标
        spacing_x: X方向网格间距（米）
        spacing_z: Z方向网格间距（米）
        trace_rays: 是否追踪射线路径

    Returns:
        JSON字符串，包含走时场、射线路径、到达时间等信息
    """
    try:
        # 解析速度模型
        velocity_model = json.loads(velocity_model_json)
        nx = velocity_model['nx']
        nz = velocity_model['nz']

        # 构建接收器位置列表
        receiver_positions = [(float(x), float(receiver_z)) for x in receiver_x_list]

        # 调用底层Eikonal求解器
        result = _ray_tracing_2d(
            velocity_model=velocity_model,
            source_position=(float(source_x), float(source_z)),
            receiver_positions=receiver_positions,
            spacing=(float(spacing_x), float(spacing_z))
        )

        # 检查结果状态
        if result['status'] == 'error':
            error_dict = {
                **result,
                "interpretation": f"❌ 射线追踪失败：{result.get('error', 'Unknown error')}"
            }
            error_dict = convert_numpy_to_python(error_dict)
            return json.dumps(error_dict, ensure_ascii=False, indent=2)

        # 成功：生成解释文本
        metadata = result['metadata']
        warnings_list = result.get('warnings', [])
        arrival_times = result.get('arrival_times', {})
        ray_paths = result.get('ray_paths', [])

        interpretation = f"""✅ 射线追踪求解完成 (Fast Marching Method)

📊 模型参数：
  - 模型尺寸: {nx} × {nz} 网格点
  - 网格间距: {spacing_x} × {spacing_z} m
  - 震源位置: ({source_x}, {source_z})
  - 接收器数量: {metadata['n_receivers']}

🎯 走时计算：
  - 成功追踪射线: {metadata['n_rays_traced']} 条
  - 走时范围: {metadata['traveltime_range'][0]:.4f} - {metadata['traveltime_range'][1]:.4f} s
  - 速度范围: {metadata['velocity_range'][0]:.0f} - {metadata['velocity_range'][1]:.0f} m/s

📍 到达时间："""

        if arrival_times:
            interpretation += "\n"
            for rec_idx, time in sorted(arrival_times.items())[:10]:  # 最多显示10个
                interpretation += f"  - 接收器 {rec_idx}: {time:.4f} s\n"
            if len(arrival_times) > 10:
                interpretation += f"  - ... ({len(arrival_times) - 10} 更多接收器)\n"

        if warnings_list:
            interpretation += "\n⚠️ 警告信息：\n"
            for warning in warnings_list:
                interpretation += f"  - {warning}\n"

        interpretation += "\n💡 建议：\n"
        if metadata['n_rays_traced'] < metadata['n_receivers']:
            interpretation += f"  - ⚠️ {metadata['n_receivers'] - metadata['n_rays_traced']} 条射线未成功追踪\n"
        if nx * nz < 500 * 500:
            interpretation += "  - ✓ 模型尺寸适中，计算快速（<1s）\n"
        else:
            interpretation += "  - 模型较大，但射线追踪通常<5s\n"

        interpretation += "  - 可使用 visualize_ray_paths 工具可视化射线路径\n"
        interpretation += "  - 走时场可用于后续偏移成像或层析成像"

        # 生成射线路径摘要
        ray_summary = []
        for ray in ray_paths[:20]:  # 最多返回20条射线摘要
            ray_summary.append({
                "source": ray.source,
                "receiver": ray.receiver,
                "traveltime": ray.traveltime,
                "path_length": ray.path_length,
                "n_points": len(ray.path_x)
            })

        # 生成走时场摘要
        traveltime_summary = {
            "min_traveltime": metadata['traveltime_range'][0],
            "max_traveltime": metadata['traveltime_range'][1],
            "grid_shape": (nx, nz),
            "source_position": [source_x, source_z]
        }

        # 序列化结果
        result_dict = {
            "status": "success",
            "traveltime_summary": traveltime_summary,
            "ray_paths_summary": ray_summary,
            "arrival_times": arrival_times,
            "metadata": metadata,
            "warnings": warnings_list,
            "interpretation": interpretation,
        }

        # 转换numpy类型为Python原生类型
        result_dict = convert_numpy_to_python(result_dict)

        return json.dumps(result_dict, ensure_ascii=False, indent=2)

    except Exception as e:
        import traceback
        return json.dumps({
            "status": "error",
            "error": str(e),
            "error_type": type(e).__name__,
            "traceback": traceback.format_exc(),
            "interpretation": f"❌ 未知错误：{str(e)}"
        }, ensure_ascii=False, indent=2)


RAY_TRACING_SOLVER_TOOL = StructuredTool.from_function(
    func=ray_tracing_solver_tool,
    name="ray_tracing_solver",
    description="""射线追踪求解器 - Fast Marching Method（基于PyKonal）

📍 **这是快速走时计算工具，适用于初至波分析和射线路径可视化**

**何时使用此工具**（快速走时计算场景）：
• 初至波走时计算（比FDTD快10-100倍）
• 射线路径可视化和分析
• 速度模型质量检查
• 层析成像和偏移成像的走时输入
• 大模型快速正演（>500x500网格）

**典型用户查询**：
• "计算初至波到达时间" ✅ 使用此工具
• "用射线追踪方法分析速度模型" ✅ 使用此工具
• "显示射线路径图" ✅ 使用此工具
• "快速正演大模型" ✅ 使用此工具

**何时不使用此工具**（需要波形细节时）：
• "模拟完整波形" ✗ 使用 acoustic_wave_forward_2d
• "分析多次波" ✗ 射线法仅适用于初至波
• "研究波场干涉" ✗ 需要FDTD方法
• "精确振幅分析" ✗ 射线法无振幅信息

**方法对比**：
- Ray Tracing: 快速(1s)，仅初至波，无波形细节 → 此工具
- FDTD: 慢(5-120s)，完整波场，精确波形 → acoustic_wave_forward_2d

**输入参数**：
- velocity_model_json: 速度模型（同FDTD格式）
- source_x, source_z: 震源位置（网格索引）
- receiver_x_list: 接收器X坐标列表
- receiver_z: 接收器Z坐标
- spacing_x, spacing_z: 网格间距（米）
- trace_rays: 是否追踪射线路径（默认True）

**输出内容**：
- 走时场摘要（最小/最大走时）
- 射线路径摘要（source, receiver, traveltime, path_length）
- 到达时间字典（receiver_index → traveltime）
- 元数据（模型参数、求解器信息）

**计算量估算**：
- 小模型（100x100）：<1秒
- 中等模型（500x500）：1-3秒
- 大模型（1000x1000）：3-10秒
- 超大模型（>2000x2000）：⚠️ 不推荐，但仍比FDTD快

**P0: 假设与限制**：
- 假设：高频近似（几何光学）、初至波、各向同性
- 限制：仅2D、无波形振幅、无多次波、射线法近似在复杂构造中可能不准确""",
    args_schema=RayTracingSolverInput,
    strict=True
)


# ============================================================================
# 3. Reflectivity Method 1D Tool
# ============================================================================

class ReflectivityMethod1DInput(BaseModel):
    """1D反射率法输入参数

    反射率法是一种频率域方法，用于计算层状介质中的合成地震记录。

    适用场景：
    - 层状地质模型的合成地震记录
    - 理论地震记录生成
    - AVO/AVA分析预研究
    - 教学演示

    不适用：
    - 复杂2D/3D地质结构
    - 横向变速度
    - 非弹性介质（需Q值）
    """

    layer_vp: List[float] = Field(
        description=(
            "各层P波速度 (m/s)，至少2层。\n"
            "例如：[2000, 3000, 4000] 表示3层模型\n"
            "最后一层为半无限空间（基底）"
        ),
        min_length=2
    )

    layer_vs: List[float] = Field(
        description=(
            "各层S波速度 (m/s)。\n"
            "当前仅P波模式，vs参数保留但不使用。\n"
            "建议设置为 vp/1.73 （泊松比=0.25）"
        ),
        min_length=2
    )

    layer_rho: List[float] = Field(
        description=(
            "各层密度 (kg/m³)。\n"
            "典型值：2000-2500 (沉积岩), 2500-2800 (变质岩), 2800-3000 (火成岩)"
        ),
        min_length=2
    )

    layer_thickness: List[float] = Field(
        description=(
            "各层厚度 (m)。最后一层应为 'inf' 或很大的数（如1e10）表示半无限空间。\n"
            "例如：[100, 200, 1e10]"
        ),
        min_length=2
    )

    time_samples: int = Field(
        default=1000,
        description="时间采样点数。典型值：1000-2000",
        ge=100,
        le=10000
    )

    dt: float = Field(
        default=0.001,
        description=(
            "时间采样间隔 (s)。典型值：0.0005 - 0.002 s。\n"
            "采样率 = 1/dt (Hz)"
        ),
        gt=0,
        le=0.1
    )

    source_frequency: float = Field(
        default=30.0,
        description=(
            "震源Ricker子波主频 (Hz)。\n"
            "低频：5-20 Hz（深部勘探）\n"
            "高频：30-60 Hz（浅部勘探）"
        ),
        gt=0,
        le=500
    )

    max_multiples: int = Field(
        default=3,
        description=(
            "包含的最大多次波阶数。\n"
            "0 = 仅初至波，1-3 = 包含多次波。\n"
            "较大值会增加计算时间"
        ),
        ge=0,
        le=10
    )

    @field_validator('layer_vp', 'layer_vs', 'layer_rho')
    @classmethod
    def validate_positive_properties(cls, v, info):
        """Validate that velocities and densities are positive"""
        if any(x <= 0 for x in v):
            field_name = info.field_name
            raise ValueError(f"{field_name}: All values must be > 0")
        return v

    @field_validator('layer_thickness')
    @classmethod
    def validate_layer_thickness(cls, v):
        """Validate layer thicknesses"""
        # All except last must be positive
        if any(x <= 0 for x in v[:-1]):
            raise ValueError("layer_thickness: All values except last must be > 0")

        # Last layer should be very large (half-space)
        if v[-1] < 1000:
            raise ValueError(
                f"Last layer thickness ({v[-1]}) should be very large (>1000m) or inf. "
                f"Use float('inf') or 1e10 to represent half-space."
            )
        return v


def reflectivity_method_1d_tool(
    layer_vp: List[float],
    layer_vs: List[float],
    layer_rho: List[float],
    layer_thickness: List[float],
    time_samples: int = 1000,
    dt: float = 0.001,
    source_frequency: float = 30.0,
    max_multiples: int = 3
) -> str:
    """1D反射率法合成地震记录工具

    使用反射率法（Reflectivity Method）计算层状介质中的合成地震记录。
    这是一种精确的频率域方法，包含所有多次反射和转换波。

    物理原理：
    - 反射系数：R = (Z₂ - Z₁) / (Z₂ + Z₁)
    - 阻抗：Z = ρ × vₚ
    - 频率域计算 + 逆FFT

    适用场景：
    - 层状地质模型的理论地震记录
    - AVO/AVA分析前期研究
    - 地震解释辅助（正演建模）
    - 教学演示（波的传播）

    方法对比：
    - Reflectivity: 快速(<1s)，精确，仅层状模型
    - FDTD: 慢(5-120s)，通用，支持复杂模型

    Args:
        layer_vp: 各层P波速度 (m/s)
        layer_vs: 各层S波速度 (m/s) [当前版本不使用]
        layer_rho: 各层密度 (kg/m³)
        layer_thickness: 各层厚度 (m) [最后一层应为inf]
        time_samples: 时间采样点数
        dt: 时间采样间隔 (s)
        source_frequency: 震源频率 (Hz)
        max_multiples: 最大多次波阶数

    Returns:
        JSON字符串，包含：
        - status: 'success' 或 'error'
        - seismogram_summary: 地震记录摘要
        - reflectivity_summary: 反射系数摘要
        - metadata: 计算元数据
        - interpretation: 中文解释
        - warnings: 警告信息列表
    """
    try:
        # 验证输入参数（即使绕过Pydantic也要验证）
        if len(layer_vp) < 2 or len(layer_vs) < 2 or len(layer_rho) < 2 or len(layer_thickness) < 2:
            raise ValueError("至少需要2层（每个参数数组长度≥2）")

        if any(v <= 0 for v in layer_vp):
            raise ValueError("layer_vp: 所有值必须 > 0")

        if any(v <= 0 for v in layer_vs):
            raise ValueError("layer_vs: 所有值必须 > 0")

        if any(r <= 0 for r in layer_rho):
            raise ValueError("layer_rho: 所有值必须 > 0")

        if any(t <= 0 for t in layer_thickness[:-1]):
            raise ValueError("layer_thickness: 除最后一层外所有值必须 > 0")

        if layer_thickness[-1] < 1000:
            raise ValueError(
                f"layer_thickness: 最后一层厚度 ({layer_thickness[-1]}) 应该很大 (>1000m) 或为inf。"
                f"使用 float('inf') 或 1e10 来表示半无限空间。"
            )

        # 创建层状模型
        layer_model = LayerModel(
            vp=layer_vp,
            vs=layer_vs,
            rho=layer_rho,
            thickness=layer_thickness
        )

        # 调用底层反射率法求解器
        result = _reflectivity_1d(
            layer_model=layer_model,
            source_depth=0.0,
            receiver_depth=0.0,
            time_samples=time_samples,
            dt=dt,
            source_frequency=source_frequency,
            max_multiples=max_multiples
        )

        # 检查结果状态
        if result['status'] == 'error':
            error_dict = {
                **result,
                "interpretation": f"❌ 反射率法计算失败：{result.get('error', 'Unknown error')}"
            }
            error_dict = convert_numpy_to_python(error_dict)
            return json.dumps(error_dict, ensure_ascii=False, indent=2)

        # 成功：生成解释文本
        metadata = result['metadata']
        warnings_list = result.get('warnings', [])

        interpretation = f"""✅ 1D反射率法合成地震记录完成

📊 模型参数：
  - 层数: {metadata['n_layers']}
  - 界面数: {metadata['n_interfaces']}
  - 速度范围: {metadata['velocity_range'][0]:.0f} - {metadata['velocity_range'][1]:.0f} m/s
  - 阻抗范围: {metadata['impedance_range'][0]:.0f} - {metadata['impedance_range'][1]:.0f} kg/(m²·s)

📡 地震记录：
  - 时间采样点: {metadata['time_samples']}
  - 采样间隔: {metadata['dt']} s
  - 记录时长: {metadata['duration']:.3f} s
  - 采样率: {metadata['sampling_rate']:.0f} Hz

🎯 震源参数：
  - 主频: {metadata['source_frequency']} Hz
  - 多次波阶数: {metadata['max_multiples']}

🔍 反射特征：
  - 反射系数范围: {metadata['rc_range'][0]:.4f} - {metadata['rc_range'][1]:.4f}
  - 主要反射数: {metadata['n_primaries']}
"""

        if warnings_list:
            interpretation += "\n⚠️ 警告信息：\n"
            for warning in warnings_list:
                interpretation += f"  - {warning}\n"

        interpretation += "\n💡 建议：\n"
        if metadata['n_layers'] < 5:
            interpretation += "  - ✓ 简单模型，计算快速\n"
        elif metadata['n_layers'] < 20:
            interpretation += "  - 中等复杂度模型\n"
        else:
            interpretation += "  - ⚠️ 复杂模型，可能需要简化\n"

        interpretation += "  - 可使用 seismogram_analyzer 工具分析合成记录\n"
        interpretation += "  - 可与实际地震记录对比，进行模型标定"

        # 生成地震记录摘要（简化版，不包含完整波形）
        seismogram = result['seismogram']
        seismogram_summary = {
            "n_samples": len(seismogram),
            "time_range": (float(result['time_axis'][0]), float(result['time_axis'][-1])),
            "amplitude_range": (float(np.min(seismogram)), float(np.max(seismogram))),
            "max_amplitude_time": float(result['time_axis'][np.argmax(np.abs(seismogram))]),
            # 提取前10个最大振幅的时间（主要事件）
            "major_events": [
                float(result['time_axis'][i])
                for i in np.argsort(np.abs(seismogram))[-10:][::-1]
            ]
        }

        # 反射系数摘要
        refl_series = result['reflectivity_series']
        non_zero_indices = np.where(refl_series != 0)[0]
        reflectivity_summary = {
            "n_reflections": int(np.sum(refl_series != 0)),
            "reflection_times": [float(result['time_axis'][i]) for i in non_zero_indices[:20]],  # 前20个
            "reflection_coefficients": [float(refl_series[i]) for i in non_zero_indices[:20]]
        }

        # 准备序列化结果
        result_dict = {
            "status": "success",
            "seismogram_summary": seismogram_summary,
            "reflectivity_summary": reflectivity_summary,
            "metadata": metadata,
            "warnings": warnings_list,
            "interpretation": interpretation,
            # 注意：完整波形数据存储在内部，可通过后续分析工具访问
        }

        # 转换numpy类型为Python原生类型
        result_dict = convert_numpy_to_python(result_dict)

        return json.dumps(result_dict, ensure_ascii=False, indent=2)

    except Exception as e:
        import traceback
        return json.dumps({
            "status": "error",
            "error": str(e),
            "error_type": type(e).__name__,
            "traceback": traceback.format_exc(),
            "interpretation": f"❌ 反射率法工具执行失败：{str(e)}"
        }, ensure_ascii=False, indent=2)


# 创建StructuredTool包装
REFLECTIVITY_METHOD_1D_TOOL = StructuredTool.from_function(
    func=reflectivity_method_1d_tool,
    name="reflectivity_method_1d",
    description="""1D反射率法 - 层状介质合成地震记录

**何时使用此工具**：
• 层状地质模型的理论地震记录生成
• AVO/AVA分析前期研究
• 地震解释辅助（正演建模验证）
• 快速合成记录（教学演示）

**方法特点**：
- 频率域精确计算
- 包含多次反射和转换波
- 仅适用于水平层状模型
- 计算速度快（<1秒）

**与其他方法对比**：
- vs FDTD: 更快但仅层状模型
- vs Ray Tracing: 包含波形和多次波

**输入要求**：
- 至少2层（最后一层为半无限空间）
- 每层需要：vp, vs, rho, thickness
- 时间采样参数：dt, time_samples
- 震源参数：source_frequency

**计算量估算**：
- 任意层数：<1秒（频率域计算）
- 与FDTD相比快100倍以上
""",
    args_schema=ReflectivityMethod1DInput,
    strict=True
)


# ============================================================================
# 工具列表（用于批量导入）
# ============================================================================

SEISMIC_ENGINE_TOOLS = [
    ACOUSTIC_WAVE_FORWARD_2D_TOOL,
    RAY_TRACING_SOLVER_TOOL,
    REFLECTIVITY_METHOD_1D_TOOL,
]

__all__ = [
    'acoustic_wave_forward_2d_tool',
    'ACOUSTIC_WAVE_FORWARD_2D_TOOL',
    'ray_tracing_solver_tool',
    'RAY_TRACING_SOLVER_TOOL',
    'reflectivity_method_1d_tool',
    'REFLECTIVITY_METHOD_1D_TOOL',
    'SEISMIC_ENGINE_TOOLS',
]
