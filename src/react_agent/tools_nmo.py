"""NMO (Normal Moveout) 校正专用工具

这个模块为 GeoWorld V2 提供 NMO 校正相关的专业工具，
包括数据模拟、NMO 校正执行和可视化。
"""

from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Any, Dict, Optional
import json
from datetime import datetime

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

# 配置matplotlib
import matplotlib
import warnings
warnings.filterwarnings('ignore', category=UserWarning, module='matplotlib')
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans', 'Arial']
matplotlib.rcParams['axes.unicode_minus'] = False
matplotlib.use('Agg')

# 全局数据缓存（用于工具间数据传递）
_DATA_CACHE = {
    'last_simulated_data': None,
    'last_corrected_data': None
}

# ============================================================================
# 辅助函数
# ============================================================================

def _generate_ricker_wavelet(frequency: float, dt: float, length: int) -> np.ndarray:
    """生成雷克子波

    Args:
        frequency: 主频 (Hz)
        dt: 采样间隔 (s)
        length: 子波长度

    Returns:
        雷克子波数组
    """
    t = np.arange(length) * dt
    tc = 1.0 / frequency  # 中心时间
    t = t - tc
    a = (np.pi * frequency * t) ** 2
    ricker = (1.0 - 2.0 * a) * np.exp(-a)
    return ricker


def _save_plot(fig, filename_prefix: str) -> Path:
    """保存图像到 plots 目录

    Args:
        fig: matplotlib figure
        filename_prefix: 文件名前缀

    Returns:
        保存的文件路径
    """
    plots_dir = Path(__file__).parent.parent.parent / "plots"
    plots_dir.mkdir(exist_ok=True)
    plot_path = plots_dir / f"{filename_prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    fig.savefig(plot_path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    return plot_path


# ============================================================================
# Tool 1: 地震道集模拟工具
# ============================================================================

class SeismicCMPSimulationInput(BaseModel):
    """地震 CMP 道集模拟输入参数"""
    velocity_model: str = Field(
        description="速度模型，格式: '层速度1,层速度2,...' (m/s)",
        default="2000,2500,3000"
    )
    reflector_depths: str = Field(
        description="反射层深度，格式: '深度1,深度2,...' (m)",
        default="500,1000,1500"
    )
    offset_range: str = Field(
        description="炮检距范围，格式: '起始,结束,间隔' (m)",
        default="0,2000,100"
    )
    sample_rate: float = Field(
        description="采样率 (ms)",
        default=4.0
    )
    time_length: float = Field(
        description="记录长度 (s)",
        default=2.0
    )
    dominant_frequency: float = Field(
        description="主频 (Hz)",
        default=30.0
    )
    noise_level: float = Field(
        description="噪声水平 (0-1)",
        default=0.1
    )


def simulate_seismic_cmp_gather(
    velocity_model: str = "2000,2500,3000",
    reflector_depths: str = "500,1000,1500",
    offset_range: str = "0,2000,100",
    sample_rate: float = 4.0,
    time_length: float = 2.0,
    dominant_frequency: float = 30.0,
    noise_level: float = 0.1
) -> str:
    """
    生成模拟的共中心点（CMP）地震道集

    这个工具基于双曲线时距关系生成合成地震数据，用于测试和教学。
    适用于：
    - NMO 校正测试
    - 地震数据处理教学
    - 算法验证

    Returns:
        JSON格式的模拟结果，包含数据形状、元数据和可视化路径
    """
    try:
        # 解析参数
        velocities = [float(v) for v in velocity_model.split(',')]
        depths = [float(d) for d in reflector_depths.split(',')]
        x_start, x_end, x_step = map(float, offset_range.split(','))

        # 验证参数
        if len(velocities) != len(depths):
            return json.dumps({
                "status": "error",
                "error_message": "速度模型和反射层深度数量必须一致",
                "suggestions": ["检查 velocity_model 和 reflector_depths 参数"]
            }, ensure_ascii=False, indent=2)

        # 生成炮检距和时间轴
        offsets = np.arange(x_start, x_end + x_step, x_step)
        dt = sample_rate / 1000.0  # ms to s
        n_samples = int(time_length / dt)
        time_axis = np.arange(n_samples) * dt

        # 初始化数据
        n_traces = len(offsets)
        seismic_data = np.zeros((n_traces, n_samples))

        # 为每个反射层生成反射事件
        for depth, velocity in zip(depths, velocities):
            # 零炮检距双程旅行时
            t0 = 2 * depth / velocity

            # 生成雷克子波
            wavelet_length = int(0.15 / dt)  # 150ms 子波
            wavelet = _generate_ricker_wavelet(dominant_frequency, dt, wavelet_length)

            # 对每道添加反射事件
            for i, offset in enumerate(offsets):
                # 双曲线时距关系
                t_hyperbola = np.sqrt(t0**2 + (offset / velocity)**2)

                # 找到对应的时间样点
                sample_idx = int(t_hyperbola / dt)

                # 添加子波
                if 0 <= sample_idx < n_samples - wavelet_length:
                    seismic_data[i, sample_idx:sample_idx + wavelet_length] += wavelet

        # 添加噪声
        if noise_level > 0:
            noise = np.random.normal(0, noise_level * np.std(seismic_data), seismic_data.shape)
            seismic_data += noise

        # 归一化
        max_amp = np.max(np.abs(seismic_data))
        if max_amp > 0:
            seismic_data = seismic_data / max_amp

        # 缓存数据供后续工具使用
        _DATA_CACHE['last_simulated_data'] = {
            'data': seismic_data,
            'time': time_axis,
            'offset': offsets,
            'dt': dt,
            'velocities': velocities,
            'depths': depths
        }

        # 创建可视化
        fig, ax = plt.subplots(figsize=(12, 8))

        # 绘制地震道集 (wiggle + color)
        im = ax.imshow(
            seismic_data.T,
            aspect='auto',
            cmap='seismic',
            extent=[offsets[0], offsets[-1], time_axis[-1], time_axis[0]],
            vmin=-1,
            vmax=1
        )

        ax.set_xlabel('Offset (m)', fontsize=12)
        ax.set_ylabel('Time (s)', fontsize=12)
        ax.set_title(f'Simulated CMP Gather ({n_traces} traces, {len(velocities)} reflectors)', fontsize=14)

        # 添加颜色条
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('Normalized Amplitude', fontsize=10)

        # 绘制理论双曲线
        for depth, velocity in zip(depths, velocities):
            t0 = 2 * depth / velocity
            t_theory = np.sqrt(t0**2 + (offsets / velocity)**2)
            ax.plot(offsets, t_theory, 'g--', linewidth=1, alpha=0.6)

        plt.tight_layout()
        plot_path = _save_plot(fig, "cmp_gather_simulated")

        # 准备返回结果
        result = {
            "status": "success",
            "data": {
                "seismic_data_shape": list(seismic_data.shape),
                "time_axis_length": len(time_axis),
                "offset_array_length": len(offsets),
                "metadata": {
                    "n_traces": n_traces,
                    "n_samples": n_samples,
                    "sample_rate_ms": sample_rate,
                    "dt_s": dt,
                    "velocity_model": velocities,
                    "reflector_depths": depths,
                    "offset_range": [float(offsets[0]), float(offsets[-1])],
                    "dominant_frequency": dominant_frequency,
                    "noise_level": noise_level
                }
            },
            "visualization": str(plot_path),
            "interpretation": f"""
模拟 CMP 道集生成成功：

1. 数据特征：
   - 道数：{n_traces} 道
   - 时间样点：{n_samples} 个
   - 炮检距范围：{offsets[0]:.0f} - {offsets[-1]:.0f} m
   - 采样率：{sample_rate} ms

2. 地质模型：
   - 层数：{len(velocities)}
   - 速度范围：{min(velocities):.0f} - {max(velocities):.0f} m/s
   - 最大深度：{max(depths):.0f} m

3. 反射特征：
   - 可以清晰看到 {len(velocities)} 个双曲线反射同相轴
   - 绿色虚线为理论双曲线位置
   - 数据已归一化到 [-1, 1] 范围

4. 建议：
   - 数据已缓存，可直接用于 NMO 校正
   - 建议使用速度 {int(np.mean(velocities))} m/s 进行初次校正
   - 可以使用 visualize_seismic_gather 工具查看详细波形
            """.strip()
        }

        return json.dumps(result, ensure_ascii=False, indent=2)

    except Exception as e:
        error_result = {
            "status": "error",
            "error_type": "simulation_error",
            "error_message": str(e),
            "suggestions": [
                "检查速度模型格式：'v1,v2,v3' (逗号分隔)",
                "检查反射层深度格式：'d1,d2,d3' (逗号分隔)",
                "检查炮检距范围格式：'起始,结束,间隔'",
                "确保所有数值参数为正数"
            ]
        }
        return json.dumps(error_result, ensure_ascii=False, indent=2)


# ============================================================================
# Tool 2: NMO 校正执行工具
# ============================================================================

class NMOCorrectionInput(BaseModel):
    """NMO 校正输入参数"""
    data_source: str = Field(
        description="数据来源: 'simulated' (使用最近模拟的数据) 或 'cache' (使用缓存数据)",
        default="simulated"
    )
    nmo_velocity: float = Field(
        description="NMO 速度 (m/s)",
        default=2500.0
    )
    stretch_mute_threshold: float = Field(
        description="拉伸切除阈值 (0-1)，超过此值的拉伸数据将被切除",
        default=0.3
    )
    interpolation_method: str = Field(
        description="插值方法: 'linear' 或 'cubic'",
        default="linear"
    )
    apply_mute: bool = Field(
        description="是否应用拉伸切除",
        default=True
    )


def apply_nmo_correction(
    data_source: str = "simulated",
    nmo_velocity: float = 2500.0,
    stretch_mute_threshold: float = 0.3,
    interpolation_method: str = "linear",
    apply_mute: bool = True
) -> str:
    """
    对地震道集执行 NMO（Normal Moveout）校正

    这个工具实现标准的 NMO 校正算法：
    - 基于双曲线时距关系进行时间校正
    - 支持拉伸畸变切除
    - 提供质量评估指标

    Returns:
        JSON格式的校正结果，包含质量指标和可视化对比
    """
    try:
        # 获取数据
        if _DATA_CACHE['last_simulated_data'] is None:
            return json.dumps({
                "status": "error",
                "error_message": "没有可用的地震数据，请先使用 simulate_seismic_cmp_gather 生成数据",
                "suggestions": ["运行 simulate_seismic_cmp_gather 工具生成模拟数据"]
            }, ensure_ascii=False, indent=2)

        cached = _DATA_CACHE['last_simulated_data']
        data = cached['data'].copy()
        time = cached['time']
        offsets = cached['offset']
        dt = cached['dt']

        n_traces, n_samples = data.shape
        corrected_data = np.zeros_like(data)
        stretch_factors = np.zeros_like(data)
        muted_samples = 0
        total_samples = 0

        # 执行 NMO 校正
        from scipy.interpolate import interp1d

        for i, offset in enumerate(offsets):
            # 计算 NMO 校正时间
            # t_nmo = sqrt(t² - x²/v²)
            offset_term = (offset / nmo_velocity) ** 2
            t_nmo = np.sqrt(np.maximum(0, time**2 - offset_term))

            # 计算拉伸因子
            # stretch = (t - t_nmo) / t_nmo
            with np.errstate(divide='ignore', invalid='ignore'):
                stretch = (time - t_nmo) / (t_nmo + 1e-10)
                stretch[t_nmo < 1e-10] = 0  # 避免除零

            stretch_factors[i, :] = stretch

            # 确定有效样点（未切除的）
            if apply_mute:
                mute_mask = stretch > stretch_mute_threshold
            else:
                mute_mask = np.zeros(n_samples, dtype=bool)

            valid_mask = (t_nmo >= time[0]) & (t_nmo <= time[-1]) & ~mute_mask

            # 统计切除样点
            muted_samples += np.sum(mute_mask)
            total_samples += n_samples

            # 插值
            if np.any(valid_mask):
                try:
                    if interpolation_method == 'cubic':
                        interp_func = interp1d(
                            time, data[i, :],
                            kind='cubic',
                            bounds_error=False,
                            fill_value=0
                        )
                    else:
                        interp_func = interp1d(
                            time, data[i, :],
                            kind='linear',
                            bounds_error=False,
                            fill_value=0
                        )

                    corrected_data[i, valid_mask] = interp_func(t_nmo[valid_mask])
                except Exception:
                    # 插值失败，使用线性插值回退
                    interp_func = interp1d(
                        time, data[i, :],
                        kind='linear',
                        bounds_error=False,
                        fill_value=0
                    )
                    corrected_data[i, valid_mask] = interp_func(t_nmo[valid_mask])

        # 缓存校正后数据
        _DATA_CACHE['last_corrected_data'] = {
            'data': corrected_data,
            'original_data': data,
            'time': time,
            'offset': offsets,
            'nmo_velocity': nmo_velocity,
            'stretch_factors': stretch_factors
        }

        # 计算质量指标
        muted_percentage = (muted_samples / total_samples) * 100 if total_samples > 0 else 0

        # 能量保持率
        original_energy = np.sum(data**2)
        corrected_energy = np.sum(corrected_data**2)
        energy_preservation = corrected_energy / original_energy if original_energy > 0 else 0

        # 同相轴平坦度评分（简化版）
        # 计算每个时间样点的道间方差，越小越平坦
        time_variance = np.var(corrected_data, axis=0)
        flatness_score = 1.0 / (1.0 + np.mean(time_variance))

        # 残余时差 RMS
        residual_moveout_rms = np.std(stretch_factors[corrected_data != 0])

        # 创建对比可视化
        fig, axes = plt.subplots(1, 3, figsize=(18, 6))

        # 原始数据
        im1 = axes[0].imshow(
            data.T, aspect='auto', cmap='seismic',
            extent=[offsets[0], offsets[-1], time[-1], time[0]],
            vmin=-np.max(np.abs(data)), vmax=np.max(np.abs(data))
        )
        axes[0].set_xlabel('Offset (m)')
        axes[0].set_ylabel('Time (s)')
        axes[0].set_title('Before NMO Correction')
        plt.colorbar(im1, ax=axes[0])

        # 校正后数据
        im2 = axes[1].imshow(
            corrected_data.T, aspect='auto', cmap='seismic',
            extent=[offsets[0], offsets[-1], time[-1], time[0]],
            vmin=-np.max(np.abs(data)), vmax=np.max(np.abs(data))
        )
        axes[1].set_xlabel('Offset (m)')
        axes[1].set_ylabel('Time (s)')
        axes[1].set_title(f'After NMO Correction (v={nmo_velocity:.0f} m/s)')
        plt.colorbar(im2, ax=axes[1])

        # 拉伸因子图
        im3 = axes[2].imshow(
            stretch_factors.T, aspect='auto', cmap='hot',
            extent=[offsets[0], offsets[-1], time[-1], time[0]],
            vmin=0, vmax=0.5
        )
        axes[2].set_xlabel('Offset (m)')
        axes[2].set_ylabel('Time (s)')
        axes[2].set_title('Stretch Factor Map')
        cbar3 = plt.colorbar(im3, ax=axes[2])
        cbar3.set_label('Stretch Factor')

        # 添加切除阈值线
        if apply_mute:
            axes[2].contour(
                offsets, time, stretch_factors.T,
                levels=[stretch_mute_threshold],
                colors='green', linewidths=2
            )

        plt.tight_layout()
        plot_path = _save_plot(fig, "nmo_correction_comparison")

        # 准备返回结果
        result = {
            "status": "success",
            "correction_applied": True,
            "parameters": {
                "nmo_velocity": nmo_velocity,
                "stretch_threshold": stretch_mute_threshold,
                "interpolation": interpolation_method,
                "apply_mute": apply_mute
            },
            "results": {
                "corrected_data_shape": list(corrected_data.shape),
                "muted_samples_percentage": float(muted_percentage),
                "residual_moveout_rms": float(residual_moveout_rms)
            },
            "quality_metrics": {
                "flatness_score": float(flatness_score),
                "energy_preservation": float(energy_preservation),
                "stretch_factor_max": float(np.max(stretch_factors)),
                "stretch_factor_mean": float(np.mean(stretch_factors))
            },
            "visualization": str(plot_path),
            "interpretation": f"""
NMO 校正执行完成：

1. 校正参数：
   - NMO 速度：{nmo_velocity:.0f} m/s
   - 拉伸阈值：{stretch_mute_threshold}
   - 插值方法：{interpolation_method}

2. 校正效果：
   - 同相轴平坦度：{flatness_score:.3f} {'(优秀)' if flatness_score > 0.8 else '(良好)' if flatness_score > 0.6 else '(需改进)'}
   - 能量保持率：{energy_preservation:.2%}
   - 切除样点比例：{muted_percentage:.1f}%

3. 质量评估：
   - 残余时差 RMS：{residual_moveout_rms:.4f}
   - 最大拉伸因子：{np.max(stretch_factors):.3f}
   - 平均拉伸因子：{np.mean(stretch_factors):.3f}

4. 建议：
   {'- ✅ 校正效果良好，反射同相轴基本拉平' if flatness_score > 0.7 else '- ⚠️ 速度可能不够准确，建议调整 NMO 速度'}
   {'- ✅ 能量保持良好' if energy_preservation > 0.9 else '- ⚠️ 能量损失较大，检查切除参数'}
   {'- ⚠️ 浅层拉伸严重，已切除 ' + f'{muted_percentage:.1f}%' + ' 的数据' if muted_percentage > 20 else '- ✅ 拉伸控制良好'}
            """.strip()
        }

        return json.dumps(result, ensure_ascii=False, indent=2)

    except Exception as e:
        import traceback
        error_result = {
            "status": "error",
            "error_type": "nmo_correction_error",
            "error_message": str(e),
            "traceback": traceback.format_exc(),
            "suggestions": [
                "确保已运行 simulate_seismic_cmp_gather 生成数据",
                "检查 NMO 速度是否合理（通常 1500-6000 m/s）",
                "检查拉伸阈值是否在 0-1 范围内",
                "尝试使用 'linear' 插值方法"
            ]
        }
        return json.dumps(error_result, ensure_ascii=False, indent=2)


# ============================================================================
# Tool 3: 地震数据可视化工具
# ============================================================================

class SeismicVisualizationInput(BaseModel):
    """地震数据可视化输入参数"""
    data_source: str = Field(
        description="数据来源: 'simulated' (原始模拟数据), 'corrected' (校正后数据), 'both' (对比显示)",
        default="both"
    )
    display_mode: str = Field(
        description="显示模式: 'wiggle' (波形), 'color' (彩色), 'both' (组合)",
        default="color"
    )
    gain_control: str = Field(
        description="增益控制: 'none', 'agc' (自动增益), 'trace' (道均衡)",
        default="none"
    )
    clip_percentile: float = Field(
        description="振幅裁剪百分位 (0-100)，用于显示增强",
        default=99.0
    )


def visualize_seismic_gather(
    data_source: str = "both",
    display_mode: str = "color",
    gain_control: str = "none",
    clip_percentile: float = 99.0
) -> str:
    """
    专业的地震道集可视化工具

    提供多种显示模式和增益控制，用于：
    - 地震数据质量检查
    - NMO 校正效果对比
    - 报告和演示

    Returns:
        JSON格式的可视化结果和文件路径
    """
    try:
        # 检查数据可用性
        has_simulated = _DATA_CACHE['last_simulated_data'] is not None
        has_corrected = _DATA_CACHE['last_corrected_data'] is not None

        if not has_simulated and not has_corrected:
            return json.dumps({
                "status": "error",
                "error_message": "没有可用的地震数据",
                "suggestions": [
                    "运行 simulate_seismic_cmp_gather 生成模拟数据",
                    "或运行 apply_nmo_correction 进行 NMO 校正"
                ]
            }, ensure_ascii=False, indent=2)

        # 准备数据
        data_to_plot = []
        titles = []

        if data_source in ['simulated', 'both'] and has_simulated:
            cached = _DATA_CACHE['last_simulated_data']
            data_to_plot.append({
                'data': cached['data'],
                'time': cached['time'],
                'offset': cached['offset'],
                'title': 'Original Data'
            })
            titles.append('Original')

        if data_source in ['corrected', 'both'] and has_corrected:
            cached = _DATA_CACHE['last_corrected_data']
            data_to_plot.append({
                'data': cached['data'],
                'time': cached['time'],
                'offset': cached['offset'],
                'title': f"NMO Corrected (v={cached['nmo_velocity']:.0f} m/s)"
            })
            titles.append('Corrected')

        if not data_to_plot:
            return json.dumps({
                "status": "error",
                "error_message": f"请求的数据源 '{data_source}' 不可用",
                "suggestions": ["检查 data_source 参数是否正确"]
            }, ensure_ascii=False, indent=2)

        # 创建图形
        n_plots = len(data_to_plot)
        fig, axes = plt.subplots(1, n_plots, figsize=(8 * n_plots, 8))
        if n_plots == 1:
            axes = [axes]

        for idx, (data_dict, ax) in enumerate(zip(data_to_plot, axes)):
            data = data_dict['data'].copy()
            time = data_dict['time']
            offsets = data_dict['offset']

            # 应用增益控制
            if gain_control == 'agc':
                # 简化的 AGC
                window_size = int(0.5 / (time[1] - time[0]))  # 500ms window
                for i in range(data.shape[0]):
                    for j in range(data.shape[1]):
                        start = max(0, j - window_size // 2)
                        end = min(data.shape[1], j + window_size // 2)
                        rms = np.sqrt(np.mean(data[i, start:end]**2))
                        if rms > 0:
                            data[i, j] = data[i, j] / rms

            elif gain_control == 'trace':
                # 道均衡
                for i in range(data.shape[0]):
                    trace_max = np.max(np.abs(data[i, :]))
                    if trace_max > 0:
                        data[i, :] = data[i, :] / trace_max

            # 计算显示范围
            clip_value = np.percentile(np.abs(data), clip_percentile)

            # 绘图
            if display_mode in ['color', 'both']:
                im = ax.imshow(
                    data.T,
                    aspect='auto',
                    cmap='seismic',
                    extent=[offsets[0], offsets[-1], time[-1], time[0]],
                    vmin=-clip_value,
                    vmax=clip_value
                )
                plt.colorbar(im, ax=ax, label='Amplitude')

            if display_mode in ['wiggle', 'both']:
                # 简化的 wiggle 显示（每隔几道绘制）
                skip = max(1, len(offsets) // 20)
                for i in range(0, len(offsets), skip):
                    trace = data[i, :] / clip_value * (offsets[1] - offsets[0]) * 0.8
                    ax.plot(offsets[i] + trace, time, 'k-', linewidth=0.5, alpha=0.7)
                    # 填充正振幅
                    ax.fill_betweenx(
                        time, offsets[i], offsets[i] + np.maximum(trace, 0),
                        color='black', alpha=0.5
                    )

            ax.set_xlabel('Offset (m)', fontsize=12)
            ax.set_ylabel('Time (s)', fontsize=12)
            ax.set_title(data_dict['title'], fontsize=14)
            ax.grid(True, alpha=0.3)

        plt.tight_layout()
        plot_path = _save_plot(fig, "seismic_gather_visualization")

        # 准备返回结果
        result = {
            "status": "success",
            "visualization_created": True,
            "figure_path": str(plot_path),
            "display_parameters": {
                "data_source": data_source,
                "display_mode": display_mode,
                "gain_control": gain_control,
                "clip_percentile": clip_percentile
            },
            "plots_created": titles,
            "interpretation": f"""
地震道集可视化完成：

1. 显示内容：
   - 数据源：{', '.join(titles)}
   - 显示模式：{display_mode}
   - 增益控制：{gain_control}

2. 数据特征：
   - 道数：{data_to_plot[0]['data'].shape[0]}
   - 时间样点：{data_to_plot[0]['data'].shape[1]}
   - 炮检距范围：{data_to_plot[0]['offset'][0]:.0f} - {data_to_plot[0]['offset'][-1]:.0f} m

3. 可视化说明：
   - 红色：正振幅
   - 蓝色：负振幅
   - 时间轴从上到下增加
   - 炮检距从左到右增加

4. 观察建议：
   - 检查反射同相轴的连续性
   - 注意数据的信噪比
   - 对比校正前后的同相轴形态
            """.strip()
        }

        return json.dumps(result, ensure_ascii=False, indent=2)

    except Exception as e:
        import traceback
        error_result = {
            "status": "error",
            "error_type": "visualization_error",
            "error_message": str(e),
            "traceback": traceback.format_exc(),
            "suggestions": [
                "检查数据源参数是否正确",
                "确保已生成或校正数据",
                "尝试使用默认参数"
            ]
        }
        return json.dumps(error_result, ensure_ascii=False, indent=2)


# ============================================================================
# 工具注册
# ============================================================================

# 创建 LangChain 工具
NMO_TOOLS = [
    StructuredTool.from_function(
        func=simulate_seismic_cmp_gather,
        name="simulate_seismic_cmp_gather",
        description="""生成模拟的共中心点（CMP）地震道集，用于测试和教学。

⚠️ **这是数据生成工具，用于创建理想化的测试数据，不是正演模拟工具！**

**何时使用此工具**：
• 需要生成测试数据进行算法验证
• 学习和演示NMO校正原理
• 创建理想的CMP道集用于教学
• 为数据处理流程提供标准测试数据

**典型用户查询**：
• "生成一个CMP道集"
• "创建地震测试数据"
• "模拟CMP数据"
• "生成用于NMO校正的数据"

**不要用于**（使用 seismic_forward_modeling）：
• 模拟复杂地质模型的地震响应 ❌
• 模拟层状介质的波场特征 ❌
• 研究速度模型对地震波的影响 ❌

输入参数包括速度模型、反射层深度、炮检距范围等。
输出包含合成CMP道集数据、元数据和可视化图像。""",
        args_schema=SeismicCMPSimulationInput
    ),

    StructuredTool.from_function(
        func=apply_nmo_correction,
        name="apply_nmo_correction",
        description="""对地震道集执行NMO（Normal Moveout）动校正，用于速度分析和道集叠加预处理。

**何时使用此工具**：
• 进行地震数据速度分析
• 对CMP道集执行NMO动校正
• 准备道集叠加处理
• 评估NMO校正参数和质量
• 测试不同校正速度的效果

**典型用户查询**：
• "进行地震数据速度分析" ✅ 使用此工具
• "对道集做NMO校正" ✅ 使用此工具
• "地震道集叠加处理" ✅ 使用此工具
• "动校正" ✅ 使用此工具
• "NMO校正" ✅ 使用此工具

**应用流程**：
1. 使用 simulate_seismic_cmp_gather 生成或加载CMP道集
2. 使用本工具进行NMO校正（可多次尝试不同速度）
3. 使用 visualize_seismic_gather 查看校正效果

**不要用于**：
• 生成测试数据（使用 simulate_seismic_cmp_gather）❌
• 纯粹的数据可视化（使用 visualize_seismic_gather）❌

输入包括NMO速度、拉伸切除阈值等参数。
输出包含校正后数据、同相轴平坦度、能量保持率等质量指标。""",
        args_schema=NMOCorrectionInput
    ),

    StructuredTool.from_function(
        func=visualize_seismic_gather,
        name="visualize_seismic_gather",
        description="""专业的地震道集可视化工具，用于查看和对比地震数据。

**何时使用此工具**：
• 查看原始或NMO校正后的地震道集
• 对比NMO校正前后的效果
• 检查地震数据质量
• 生成报告和演示图件
• 评估数据处理结果

**典型用户查询**：
• "可视化地震道集"
• "查看地震数据"
• "对比校正前后的效果"
• "显示地震数据图像"

**不要用于**：
• 执行NMO校正（使用 apply_nmo_correction）❌
• 生成测试数据（使用 simulate_seismic_cmp_gather）❌

支持多种显示模式（wiggle/color/both）和增益控制（none/agc/trace）。
输出高质量的可视化图像，可用于出版和报告。""",
        args_schema=SeismicVisualizationInput
    )
]

__all__ = ['NMO_TOOLS', 'simulate_seismic_cmp_gather', 'apply_nmo_correction', 'visualize_seismic_gather']
