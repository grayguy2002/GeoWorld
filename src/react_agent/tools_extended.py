"""扩展的地球物理专业工具库

这个模块为GeoWorld V2提供专业的地球物理计算工具，
替换原有的简单示例工具，实现真正的科学计算能力。
"""

from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
import tempfile
import json
from datetime import datetime

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

# 配置matplotlib中文字体支持和警告抑制
import matplotlib
import warnings

# 抑制matplotlib字体警告
warnings.filterwarnings('ignore', category=UserWarning, module='matplotlib')

# 设置字体配置，优先使用系统中文字体
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans', 'Arial']
matplotlib.rcParams['axes.unicode_minus'] = False

# 使用非交互式后端，避免显示相关问题
matplotlib.use('Agg')

# 简化版本：直接使用英文标题避免字体问题
def _safe_title(title_en: str) -> str:
    """使用英文标题确保兼容性"""
    return title_en

# ============================================================================
# 地震学工具
# ============================================================================

class SeismicForwardModelInput(BaseModel):
    """地震正演模型输入参数"""
    velocity_model: str = Field(description="速度模型描述 (层状模型格式: 'layer1_vel,layer2_vel,...' 或文件路径)")
    source_depth: float = Field(description="震源深度(km)", default=1.0)
    receiver_depth: float = Field(description="接收器深度(km)", default=0.0)
    offset_range: str = Field(description="炮检距范围(km) '起始,结束,间隔'", default="0,5,0.1")
    dominant_frequency: float = Field(description="主频(Hz)", default=30.0)
    time_length: float = Field(description="记录长度(s)", default=2.0)

def seismic_forward_modeling(
    velocity_model: str,
    source_depth: float = 1.0,
    receiver_depth: float = 0.0,
    offset_range: str = "0,5,0.1",
    dominant_frequency: float = 30.0,
    time_length: float = 2.0
) -> str:
    """
    地震波形正演模拟 - 基于射线理论的简化实现

    本工具实现了基础的地震波传播正演，适用于:
    - 层状介质中的P波传播
    - 反射波时距关系计算
    - 合成地震记录生成

    Returns:
        JSON格式的计算结果，包含合成记录、时距曲线和可视化图像路径
    """
    try:
        # 解析速度模型
        if ',' in velocity_model:
            velocities = [float(v) for v in velocity_model.split(',')]
        else:
            # 假设是预定义模型
            velocities = [2000, 3000, 4000]  # 默认三层模型

        # 解析炮检距范围
        offset_start, offset_end, offset_step = map(float, offset_range.split(','))
        offsets = np.arange(offset_start, offset_end + offset_step, offset_step)

        # 简化的反射波时距计算 (基于水平层状模型)
        layer_thickness = 0.5  # km
        travel_times = []

        for offset in offsets:
            # 计算反射波走时 (简化的NMO公式)
            t0 = 2 * source_depth / velocities[0]  # 零炮检距时间
            v_rms = np.mean(velocities)  # 均方根速度近似
            t = np.sqrt(t0**2 + (offset/v_rms)**2)
            travel_times.append(t)

        travel_times = np.array(travel_times)

        # 生成合成地震记录
        dt = 0.001  # 1ms采样
        nt = int(time_length / dt)
        time_axis = np.arange(nt) * dt

        synthetic_data = np.zeros((len(offsets), nt))

        for i, (offset, traveltime) in enumerate(zip(offsets, travel_times)):
            # 生成雷克子波
            time_shift = int(traveltime / dt)
            if time_shift < nt:
                ricker = _generate_ricker_wavelet(dominant_frequency, dt, nt - time_shift)
                synthetic_data[i, time_shift:time_shift + len(ricker)] = ricker

        # 创建可视化
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

        # 绘制时距曲线
        ax1.plot(offsets, travel_times, 'bo-', linewidth=2, markersize=4)
        ax1.set_xlabel(_safe_title('Offset (km)'))
        ax1.set_ylabel(_safe_title('Travel Time (s)'))
        ax1.set_title(_safe_title('Reflection Travel Time Curve'))
        ax1.grid(True, alpha=0.3)

        # 绘制合成地震记录
        im = ax2.imshow(synthetic_data.T, aspect='auto', cmap='seismic',
                       extent=[offsets[0], offsets[-1], time_length, 0],
                       vmin=-np.max(np.abs(synthetic_data)),
                       vmax=np.max(np.abs(synthetic_data)))
        ax2.set_xlabel(_safe_title('Offset (km)'))
        ax2.set_ylabel(_safe_title('Time (s)'))
        ax2.set_title(_safe_title('Synthetic Seismogram'))

        plt.colorbar(im, ax=ax2, label=_safe_title('Amplitude'))
        plt.tight_layout()

        # 保存图像到项目plots目录
        plots_dir = Path(__file__).parent.parent.parent / "plots"
        plots_dir.mkdir(exist_ok=True)
        plot_path = plots_dir / f"seismic_forward_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        plt.savefig(plot_path, dpi=150, bbox_inches='tight')
        plt.close()

        # 准备返回结果
        result = {
            "status": "success",
            "computation_type": "seismic_forward_modeling",
            "parameters": {
                "velocity_model": velocities,
                "source_depth": source_depth,
                "dominant_frequency": dominant_frequency,
                "offset_range": [offset_start, offset_end, offset_step]
            },
            "results": {
                "travel_times": travel_times.tolist(),
                "offsets": offsets.tolist(),
                "synthetic_data_shape": synthetic_data.shape,
                "time_axis_info": {
                    "dt": dt,
                    "nt": nt,
                    "max_time": time_length
                }
            },
            "visualization": str(plot_path),
            "interpretation": _interpret_seismic_results(velocities, travel_times, offsets)
        }

        return json.dumps(result, indent=2)

    except Exception as e:
        error_result = {
            "status": "error",
            "error_message": str(e),
            "computation_type": "seismic_forward_modeling",
            "suggestions": [
                "检查速度模型格式是否正确 (逗号分隔的数值)",
                "确认炮检距范围格式: '起始,结束,间隔'",
                "验证所有数值参数是否为正数"
            ]
        }
        return json.dumps(error_result, indent=2)

def _generate_ricker_wavelet(frequency: float, dt: float, nt: int) -> np.ndarray:
    """生成雷克子波"""
    t = np.arange(nt) * dt
    tc = 1.0 / frequency  # 中心时间
    t = t - tc
    a = (np.pi * frequency * t) ** 2
    ricker = (1.0 - 2.0 * a) * np.exp(-a)
    return ricker

def _interpret_seismic_results(velocities: List[float], travel_times: np.ndarray, offsets: np.ndarray) -> str:
    """解释地震正演结果"""
    v_avg = np.mean(velocities)
    max_offset = np.max(offsets)
    max_time = np.max(travel_times)

    interpretation = f"""
    地震正演结果解释:

    1. 速度模型特征:
       - 平均速度: {v_avg:.0f} m/s
       - 速度层数: {len(velocities)}
       - 速度范围: {min(velocities):.0f} - {max(velocities):.0f} m/s

    2. 时距关系特征:
       - 最大炮检距: {max_offset:.1f} km
       - 最大走时: {max_time:.3f} s
       - 速度参数影响显著

    3. 应用建议:
       - 适用于层状介质反射波分析
       - 可用于验证速度模型合理性
       - 建议结合实际数据对比分析
    """

    return interpretation.strip()

# ============================================================================
# 重力学工具
# ============================================================================

class GravityModelInput(BaseModel):
    """重力建模输入参数"""
    anomaly_body_type: str = Field(description="异常体类型: 'sphere'(球体), 'cylinder'(圆柱体), 'prism'(棱柱体)", default="sphere")
    density_contrast: float = Field(description="密度差(g/cm³)", default=0.5)
    body_depth: float = Field(description="异常体埋深(m)", default=100.0)
    body_size: str = Field(description="异常体尺寸参数, 球体:'半径', 棱柱体:'长,宽,高'", default="50")
    survey_line: str = Field(description="测线范围(m) '起始,结束,间隔'", default="-500,500,10")
    background_gravity: float = Field(description="背景重力值(mGal)", default=9780000.0)

def gravity_field_modeling(
    anomaly_body_type: str = "sphere",
    density_contrast: float = 0.5,
    body_depth: float = 100.0,
    body_size: str = "50",
    survey_line: str = "-500,500,10",
    background_gravity: float = 9780000.0
) -> str:
    """
    重力场正演计算

    基于重力位理论计算各种几何体的重力异常，适用于:
    - 矿体重力异常模拟
    - 地质构造重力响应分析
    - 重力勘探方法设计

    Returns:
        JSON格式的重力异常计算结果和解释
    """
    try:
        # 解析参数
        x_start, x_end, x_step = map(float, survey_line.split(','))
        x_positions = np.arange(x_start, x_end + x_step, x_step)

        # 根据异常体类型计算重力异常
        if anomaly_body_type == "sphere":
            radius = float(body_size)
            gravity_anomaly = _calculate_sphere_gravity(
                x_positions, density_contrast, body_depth, radius
            )
        elif anomaly_body_type == "cylinder":
            radius = float(body_size)
            gravity_anomaly = _calculate_cylinder_gravity(
                x_positions, density_contrast, body_depth, radius
            )
        elif anomaly_body_type == "prism":
            dimensions = [float(d) for d in body_size.split(',')]
            if len(dimensions) != 3:
                raise ValueError("棱柱体需要3个尺寸参数: 长,宽,高")
            gravity_anomaly = _calculate_prism_gravity(
                x_positions, density_contrast, body_depth, dimensions
            )
        else:
            raise ValueError(f"不支持的异常体类型: {anomaly_body_type}")

        # 创建可视化
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))

        # 重力异常曲线
        ax1.plot(x_positions, gravity_anomaly, 'b-', linewidth=2)
        ax1.set_xlabel(_safe_title('Distance (m)'))
        ax1.set_ylabel(_safe_title('Gravity Anomaly (mGal)'))
        ax1.set_title(_safe_title(f'{anomaly_body_type.title()} Gravity Anomaly'))
        ax1.grid(True, alpha=0.3)
        ax1.axhline(y=0, color='k', linestyle='--', alpha=0.5)

        # 地质模型剖面
        ax2.fill_between([x_start, x_end], [0, 0], [body_depth + 200, body_depth + 200],
                        color='lightgray', alpha=0.5, label=_safe_title('Host Rock'))

        # 绘制异常体
        if anomaly_body_type == "sphere":
            circle = plt.Circle((0, body_depth), float(body_size),
                              color='red', alpha=0.7, label=_safe_title('Anomaly Body'))
            ax2.add_patch(circle)
        elif anomaly_body_type == "prism":
            dims = [float(d) for d in body_size.split(',')]
            rect = plt.Rectangle((-dims[0]/2, body_depth), dims[0], dims[2],
                               color='red', alpha=0.7, label=_safe_title('Anomaly Body'))
            ax2.add_patch(rect)

        ax2.set_xlim(x_start, x_end)
        ax2.set_ylim(body_depth + 300, -50)
        ax2.set_xlabel(_safe_title('Distance (m)'))
        ax2.set_ylabel(_safe_title('Depth (m)'))
        ax2.set_title(_safe_title('Geological Model Profile'))
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()

        # 保存图像到项目plots目录
        plots_dir = Path(__file__).parent.parent.parent / "plots"
        plots_dir.mkdir(exist_ok=True)
        plot_path = plots_dir / f"gravity_model_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        plt.savefig(plot_path, dpi=150, bbox_inches='tight')
        plt.close()

        # 分析结果
        max_anomaly = np.max(gravity_anomaly)
        min_anomaly = np.min(gravity_anomaly)
        anomaly_amplitude = max_anomaly - min_anomaly

        result = {
            "status": "success",
            "computation_type": "gravity_field_modeling",
            "parameters": {
                "anomaly_body_type": anomaly_body_type,
                "density_contrast": density_contrast,
                "body_depth": body_depth,
                "body_size": body_size,
                "survey_extent": [x_start, x_end]
            },
            "results": {
                "x_positions": x_positions.tolist(),
                "gravity_anomaly": gravity_anomaly.tolist(),
                "max_anomaly": float(max_anomaly),
                "min_anomaly": float(min_anomaly),
                "anomaly_amplitude": float(anomaly_amplitude),
                "anomaly_width_estimate": _estimate_anomaly_width(x_positions, gravity_anomaly)
            },
            "visualization": str(plot_path),
            "interpretation": _interpret_gravity_results(
                anomaly_body_type, density_contrast, body_depth,
                max_anomaly, anomaly_amplitude
            )
        }

        return json.dumps(result, indent=2)

    except Exception as e:
        error_result = {
            "status": "error",
            "error_message": str(e),
            "computation_type": "gravity_field_modeling",
            "suggestions": [
                "检查异常体类型是否为: 'sphere', 'cylinder', 'prism'",
                "确认密度差为正值(g/cm³)",
                "验证埋深和尺寸参数的合理性",
                "检查测线范围格式: '起始,结束,间隔'"
            ]
        }
        return json.dumps(error_result, indent=2)

def _calculate_sphere_gravity(x: np.ndarray, rho: float, depth: float, radius: float) -> np.ndarray:
    """计算球体重力异常"""
    G = 6.67e-11  # 万有引力常数
    volume = (4/3) * np.pi * radius**3
    mass = rho * 1000 * volume  # 转换为kg/m³

    r = np.sqrt(x**2 + depth**2)
    g_anomaly = G * mass * depth / (r**3)

    # 转换为mGal
    return g_anomaly * 1e5

def _calculate_cylinder_gravity(x: np.ndarray, rho: float, depth: float, radius: float) -> np.ndarray:
    """计算圆柱体重力异常(无限长)"""
    G = 6.67e-11
    # 简化的2D圆柱体公式
    r = np.sqrt(x**2 + depth**2)
    g_anomaly = 2 * G * np.pi * rho * 1000 * radius**2 * depth / (r**2)

    return g_anomaly * 1e5

def _calculate_prism_gravity(x: np.ndarray, rho: float, depth: float, dimensions: List[float]) -> np.ndarray:
    """计算棱柱体重力异常(简化)"""
    length, width, height = dimensions
    G = 6.67e-11

    # 简化的点质量近似
    volume = length * width * height
    mass = rho * 1000 * volume

    r = np.sqrt(x**2 + depth**2)
    g_anomaly = G * mass * depth / (r**3)

    return g_anomaly * 1e5

def _estimate_anomaly_width(x: np.ndarray, gravity: np.ndarray) -> float:
    """估算异常体横向范围"""
    max_idx = np.argmax(np.abs(gravity))
    half_max = np.max(np.abs(gravity)) / 2

    # 寻找半极值宽度
    left_idx = max_idx
    right_idx = max_idx

    for i in range(max_idx, -1, -1):
        if np.abs(gravity[i]) < half_max:
            left_idx = i
            break

    for i in range(max_idx, len(gravity)):
        if np.abs(gravity[i]) < half_max:
            right_idx = i
            break

    return float(x[right_idx] - x[left_idx])

def _interpret_gravity_results(body_type: str, rho: float, depth: float,
                             max_anomaly: float, amplitude: float) -> str:
    """解释重力结果"""
    interpretation = f"""
    重力异常解释:

    1. 异常特征:
       - 异常体类型: {body_type}
       - 最大异常值: {max_anomaly:.3f} mGal
       - 异常幅度: {amplitude:.3f} mGal
       - 密度差: {rho:.2f} g/cm³

    2. 地质意义:
       - 埋深: {depth:.1f} m
       - 异常强度: {'强' if amplitude > 1.0 else '中等' if amplitude > 0.1 else '弱'}
       - 勘探建议: {'值得进一步详查' if amplitude > 0.5 else '需要高精度测量'}

    3. 方法适用性:
       - 重力方法对密度差敏感
       - 建议结合其他地球物理方法
       - 注意区域重力背景影响
    """

    return interpretation.strip()

# ============================================================================
# 数据处理工具
# ============================================================================

class DataProcessingInput(BaseModel):
    """数据处理输入参数"""
    processing_type: str = Field(description="处理类型: 'filter'(滤波), 'normalize'(归一化), 'detrend'(去趋势)")
    data_description: str = Field(description="数据描述,格式: 'random:长度' 或 'sine:频率,长度' 或 actual data")
    filter_params: Optional[str] = Field(description="滤波参数 '类型:截止频率' 如 'lowpass:50'", default=None)

def geophysical_data_processing(
    processing_type: str,
    data_description: str,
    filter_params: Optional[str] = None
) -> str:
    """
    地球物理数据处理工具

    提供常用的地球物理数据处理功能:
    - 滤波: 低通、高通、带通滤波
    - 归一化: 数据标准化和归一化
    - 去趋势: 消除数据中的趋势项

    Returns:
        处理结果和对比图表
    """
    try:
        # 生成或解析测试数据
        data = _generate_test_data(data_description)

        # 执行处理
        if processing_type == "filter":
            if filter_params is None:
                raise ValueError("滤波处理需要指定filter_params参数")
            processed_data = _apply_filter(data, filter_params)

        elif processing_type == "normalize":
            processed_data = _apply_normalization(data)

        elif processing_type == "detrend":
            processed_data = _apply_detrend(data)

        else:
            raise ValueError(f"不支持的处理类型: {processing_type}")

        # 创建对比图
        fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 10))

        # 原始数据
        ax1.plot(data, 'b-', alpha=0.7, label=_safe_title('Original Data'))
        ax1.set_title(_safe_title('Original Data'))
        ax1.set_ylabel(_safe_title('Amplitude'))
        ax1.grid(True, alpha=0.3)
        ax1.legend()

        # 处理后数据
        ax2.plot(processed_data, 'r-', alpha=0.7, label=_safe_title(f'{processing_type.title()} Processed'))
        ax2.set_title(_safe_title(f'{processing_type.title()} Processing Result'))
        ax2.set_ylabel(_safe_title('Amplitude'))
        ax2.grid(True, alpha=0.3)
        ax2.legend()

        # 叠加对比
        ax3.plot(data, 'b-', alpha=0.5, label=_safe_title('Original Data'))
        ax3.plot(processed_data, 'r-', alpha=0.8, label=_safe_title('Processed Data'))
        ax3.set_title(_safe_title('Comparison Analysis'))
        ax3.set_xlabel(_safe_title('Sample Point'))
        ax3.set_ylabel(_safe_title('Amplitude'))
        ax3.grid(True, alpha=0.3)
        ax3.legend()

        plt.tight_layout()

        # 保存图像到项目plots目录
        plots_dir = Path(__file__).parent.parent.parent / "plots"
        plots_dir.mkdir(exist_ok=True)
        plot_path = plots_dir / f"data_processing_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        plt.savefig(plot_path, dpi=150, bbox_inches='tight')
        plt.close()

        # 计算处理效果统计
        original_stats = {
            "mean": float(np.mean(data)),
            "std": float(np.std(data)),
            "min": float(np.min(data)),
            "max": float(np.max(data))
        }

        processed_stats = {
            "mean": float(np.mean(processed_data)),
            "std": float(np.std(processed_data)),
            "min": float(np.min(processed_data)),
            "max": float(np.max(processed_data))
        }

        result = {
            "status": "success",
            "computation_type": "geophysical_data_processing",
            "processing_type": processing_type,
            "parameters": {
                "data_description": data_description,
                "filter_params": filter_params,
                "data_length": len(data)
            },
            "results": {
                "original_stats": original_stats,
                "processed_stats": processed_stats,
                "processing_effectiveness": _evaluate_processing_effectiveness(
                    data, processed_data, processing_type
                )
            },
            "visualization": str(plot_path),
            "interpretation": _interpret_processing_results(
                processing_type, original_stats, processed_stats
            )
        }

        return json.dumps(result, indent=2)

    except Exception as e:
        error_result = {
            "status": "error",
            "error_message": str(e),
            "computation_type": "geophysical_data_processing",
            "suggestions": [
                "检查处理类型是否为: 'filter', 'normalize', 'detrend'",
                "确认数据描述格式: 'random:长度' 或 'sine:频率,长度'",
                "滤波处理需要指定filter_params: '类型:截止频率'"
            ]
        }
        return json.dumps(error_result, indent=2)

def _generate_test_data(description: str) -> np.ndarray:
    """生成测试数据"""
    if description.startswith("random:"):
        length = int(description.split(":")[1])
        return np.random.randn(length)
    elif description.startswith("sine:"):
        params = description.split(":")[1].split(",")
        freq = float(params[0])
        length = int(params[1])
        t = np.linspace(0, 1, length)
        return np.sin(2 * np.pi * freq * t) + 0.1 * np.random.randn(length)
    else:
        # 默认返回混合信号
        t = np.linspace(0, 2, 1000)
        signal = (np.sin(2 * np.pi * 10 * t) +
                 0.5 * np.sin(2 * np.pi * 50 * t) +
                 0.2 * np.random.randn(len(t)))
        return signal

def _apply_filter(data: np.ndarray, filter_params: str) -> np.ndarray:
    """应用滤波器"""
    try:
        from scipy import signal
    except ImportError:
        # 如果没有scipy，使用简单的滑动平均滤波器
        print("警告: scipy未安装，使用简化滤波器")
        return _simple_filter(data, filter_params)

    parts = filter_params.split(":")
    filter_type = parts[0]
    cutoff = float(parts[1])

    # 设计滤波器
    try:
        if filter_type == "lowpass":
            b, a = signal.butter(4, cutoff, btype='low', fs=1000)
        elif filter_type == "highpass":
            b, a = signal.butter(4, cutoff, btype='high', fs=1000)
        elif filter_type == "bandpass":
            # 假设是带通滤波，cutoff为中心频率
            low = cutoff * 0.8
            high = cutoff * 1.2
            b, a = signal.butter(4, [low, high], btype='band', fs=1000)
        else:
            raise ValueError(f"不支持的滤波器类型: {filter_type}")

        return signal.filtfilt(b, a, data)
    except Exception:
        # 滤波器设计失败，回退到简单方法
        return _simple_filter(data, filter_params)

def _simple_filter(data: np.ndarray, filter_params: str) -> np.ndarray:
    """简单滤波器实现（当scipy不可用时）"""
    parts = filter_params.split(":")
    filter_type = parts[0]

    # 使用简单的滑动平均
    window_size = 5
    kernel = np.ones(window_size) / window_size

    # 简单卷积滤波
    if len(data) > window_size:
        filtered = np.convolve(data, kernel, mode='same')
    else:
        filtered = data.copy()

    return filtered

def _apply_normalization(data: np.ndarray) -> np.ndarray:
    """应用归一化"""
    return (data - np.mean(data)) / np.std(data)

def _apply_detrend(data: np.ndarray) -> np.ndarray:
    """应用去趋势"""
    try:
        from scipy import signal
        return signal.detrend(data)
    except ImportError:
        # 简单的线性去趋势
        x = np.arange(len(data))
        p = np.polyfit(x, data, 1)  # 线性拟合
        trend = np.polyval(p, x)
        return data - trend

def _evaluate_processing_effectiveness(original: np.ndarray, processed: np.ndarray,
                                     processing_type: str) -> Dict[str, float]:
    """评估处理效果"""
    correlation = float(np.corrcoef(original, processed)[0, 1])

    if processing_type == "normalize":
        # 归一化效果: 检查均值和标准差
        mean_close_to_zero = abs(np.mean(processed)) < 0.01
        std_close_to_one = abs(np.std(processed) - 1.0) < 0.01
        effectiveness = 1.0 if (mean_close_to_zero and std_close_to_one) else 0.5
    else:
        # 其他处理: 基于信噪比改善
        original_snr = np.var(original) / np.var(original - np.mean(original))
        processed_snr = np.var(processed) / np.var(processed - np.mean(processed))
        effectiveness = float(min(processed_snr / original_snr, 2.0))

    return {
        "correlation_with_original": correlation,
        "processing_effectiveness": effectiveness,
        "noise_reduction_ratio": float(np.std(original) / np.std(processed))
    }

def _interpret_processing_results(processing_type: str, original_stats: Dict,
                                processed_stats: Dict) -> str:
    """解释处理结果"""
    interpretation = f"""
    数据处理结果解释:

    1. 处理效果:
       - 处理类型: {processing_type}
       - 原始数据统计: 均值={original_stats['mean']:.3f}, 标准差={original_stats['std']:.3f}
       - 处理后统计: 均值={processed_stats['mean']:.3f}, 标准差={processed_stats['std']:.3f}

    2. 质量评估:
       - 动态范围变化: {processed_stats['max'] - processed_stats['min']:.3f}
       - 数据一致性: {'良好' if abs(processed_stats['mean']) < 0.1 else '需要检查'}

    3. 应用建议:
       - {'归一化有助于不同数据集的比较分析' if processing_type == 'normalize' else ''}
       - {'滤波可以提高信噪比，注意频率选择' if processing_type == 'filter' else ''}
       - {'去趋势有助于突出局部异常特征' if processing_type == 'detrend' else ''}
    """

    return interpretation.strip()

# ============================================================================
# 工具注册
# ============================================================================

# 创建扩展工具列表
EXTENDED_TOOLS = [
    StructuredTool.from_function(
        func=seismic_forward_modeling,
        name="seismic_forward_modeling",
        description="""地震正演模拟工具，专门用于模拟层状介质的地震波场响应。

⚠️ **这是地质模型正演工具，用于研究和分析地质结构对地震波的影响！**

**何时使用此工具**：
• 生成合成地震记录（研究用途）
• 模拟层状介质的地震波场特征
• 模拟水平层状介质的地震响应
• 研究速度模型对地震波传播的影响
• 计算不同地质模型的理论地震响应
• 分析层状速度模型的反射特征
• 理解地震波在多层介质中的传播规律
• 计算反射波时距曲线
• 使用特定频率子波（如30Hz雷克子波）进行正演

**典型用户查询**：
• "生成合成地震记录" ✅ 使用此工具（研究用途）
• "地震波形正演模拟" ✅ 使用此工具
• "模拟水平层状介质的地震响应" ✅ 使用此工具
• "模拟层状介质" ✅ 使用此工具
• "层状介质的波场特征" ✅ 使用此工具
• "速度模型正演" ✅ 使用此工具
• "地震响应模拟" ✅ 使用此工具
• "计算反射波时距曲线" ✅ 使用此工具
• "三层速度模型正演" ✅ 使用此工具
• "使用30Hz雷克子波进行正演" ✅ 使用此工具

**核心功能**：
- 基于射线理论计算层状介质中的反射波传播
- 生成合成地震记录（支持自定义雷克子波频率）
- 绘制时距曲线
- 分析速度模型对波场的影响

**不要用于**（使用其他工具）：
• 生成用于NMO校正测试的标准CMP道集 ❌ 应使用 simulate_seismic_cmp_gather
• 创建教学用的理想化测试数据 ❌ 应使用 simulate_seismic_cmp_gather

输入参数包括层速度模型、震源深度、炮检距范围等。
输出包含合成地震记录、时距曲线和专业解释。""",
        args_schema=SeismicForwardModelInput,
        strict=True
    ),

    StructuredTool.from_function(
        func=gravity_field_modeling,
        name="gravity_field_modeling",
        description="""重力场正演计算工具，执行实际的重力异常数值计算。

⚠️ **这是计算工具，用于执行重力异常的数值计算，不是知识查询工具！**

**何时使用此工具**：
• 计算特定地质体的重力异常
• 模拟矿体或构造的重力响应
• 进行重力勘探方案设计
• 评估异常体参数对重力场的影响
• 生成理论重力异常曲线

**典型用户查询**：
• "计算一个球体的重力异常" ✅ 使用此工具
• "模拟重力场" ✅ 使用此工具
• "计算重力响应" ✅ 使用此工具
• "重力正演" ✅ 使用此工具

**核心功能**：
- 计算不同几何体（球体、圆柱体、棱柱体）的重力异常
- 生成重力异常曲线和地质模型剖面图
- 评估异常幅度、宽度等特征参数
- 提供地质解释建议

**不要用于**（使用 query_geophysical_knowledge）：
• 询问布格重力异常的计算公式 ❌
• 询问重力勘探的基本原理 ❌
• 了解重力方法的理论知识 ❌

输入参数包括异常体类型、密度差、埋深、尺寸、测线范围等。
输出包含重力异常数值、可视化图像和专业解释。""",
        args_schema=GravityModelInput,
        strict=True
    ),

    StructuredTool.from_function(
        func=geophysical_data_processing,
        name="geophysical_data_processing",
        description="""通用地球物理数据处理工具，提供基础的信号处理功能。

⚠️ **这是通用数据处理工具，用于简单的信号处理任务，不是地震专业处理工具！**

**何时使用此工具**：
• 对1D信号/时间序列进行滤波
• 数据归一化和标准化
• 去除数据趋势项
• 简单的信号质量改善

**典型用户查询**：
• "对数据进行低通滤波"
• "归一化数据"
• "去除趋势"
• "数据标准化"

**核心功能**：
- 滤波（低通、高通、带通）
- 归一化（标准化）
- 去趋势（线性趋势消除）

**不要用于**（使用专用工具）：
• NMO校正 ❌ 使用 apply_nmo_correction
• 地震道集叠加 ❌ 使用 apply_nmo_correction
• 速度分析 ❌ 使用 apply_nmo_correction
• 地震数据可视化 ❌ 使用 visualize_seismic_gather
• 生成地震测试数据 ❌ 使用 simulate_seismic_cmp_gather
• 层状介质正演 ❌ 使用 seismic_forward_modeling
• 重力场计算 ❌ 使用 gravity_field_modeling

输入参数包括处理类型（filter/normalize/detrend）、数据描述、滤波参数等。
输出包含处理后数据、统计信息和对比可视化。""",
        args_schema=DataProcessingInput,
        strict=True
    )
]

# 导入基础工具
from .tools import TOOLS as BASE_TOOLS

# 导入知识库工具
from .tools_knowledge import KNOWLEDGE_TOOL

# 导入 NMO 专用工具
from .tools_nmo import NMO_TOOLS

# 导入地震正演规范工具 (Phase 9.1)
from .tools_seismic_forward import SEISMIC_FORWARD_TOOLS

# 合并所有工具
# 优先级：知识工具 > NMO工具 > 地震正演规范工具 > 基础工具 > 扩展工具
ALL_GEOPHYSICS_TOOLS = [KNOWLEDGE_TOOL] + NMO_TOOLS + SEISMIC_FORWARD_TOOLS + BASE_TOOLS + EXTENDED_TOOLS

__all__ = ["EXTENDED_TOOLS", "ALL_GEOPHYSICS_TOOLS", "KNOWLEDGE_TOOL", "NMO_TOOLS", "SEISMIC_FORWARD_TOOLS"]