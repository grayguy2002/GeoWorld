"""一维地震正演模拟

基于射线理论的简化地震正演实现，用于生成合成地震记录。

本模块实现：
- 双曲线时距关系计算
- 反射系数计算
- 合成地震记录生成
- Ricker 子波

原理：
- 射线理论：假设波以射线形式传播
- 双曲线时距：t(x) = sqrt(t0^2 + x^2/v_rms^2)
- 反射系数：R = (Z2 - Z1) / (Z2 + Z1)，Z = ρ*v (阻抗)

参考文献：
- Yilmaz, O. (2001). Seismic Data Analysis. SEG.
- Sheriff & Geldart (1995). Exploration Seismology. Cambridge University Press.
"""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass
from typing import List, Optional, Tuple

from .velocity_model import VelocityModel


@dataclass
class SyntheticSeismogram:
    """合成地震记录

    Attributes:
        traces: 地震道数据，shape: (n_receivers, n_samples)
        time_axis: 时间轴 (s)，shape: (n_samples,)
        offsets: 炮检距 (m)，shape: (n_receivers,)
        dt: 采样间隔 (s)
        source_frequency: 震源主频 (Hz)
        velocity_model: 速度模型
    """

    traces: np.ndarray
    time_axis: np.ndarray
    offsets: np.ndarray
    dt: float
    source_frequency: float
    velocity_model: VelocityModel

    @property
    def n_receivers(self) -> int:
        """接收器数量"""
        return len(self.offsets)

    @property
    def n_samples(self) -> int:
        """时间采样点数"""
        return len(self.time_axis)

    @property
    def duration(self) -> float:
        """记录长度 (s)"""
        return self.time_axis[-1]

    def to_dict(self, include_traces: bool = False) -> dict:
        """转换为字典格式

        Args:
            include_traces: 是否包含完整波形数据（默认False以减少token消耗）
        """
        result = {
            "n_receivers": self.n_receivers,
            "n_samples": self.n_samples,
            "duration": self.duration,
            "dt": self.dt,
            "source_frequency": self.source_frequency,
            "offset_range": [float(self.offsets[0]), float(self.offsets[-1])],
            "offsets": self.offsets.tolist(),
            "num_layers": self.velocity_model.num_layers,
        }

        if include_traces:
            # 完整数据模式（~17k tokens，仅用于可视化工具）
            result["traces"] = self.traces.tolist()
            result["time_axis"] = self.time_axis.tolist()
        else:
            # 精简模式（默认，~100 tokens）
            # 只包含统计信息和第一道示例数据
            result["amplitude_stats"] = {
                "max": float(np.max(np.abs(self.traces))),
                "min": float(np.min(self.traces)),
                "mean": float(np.mean(self.traces)),
                "std": float(np.std(self.traces)),
            }
            # 包含第一道数据供分析用（约200 tokens）
            result["first_trace"] = self.traces[0].tolist()
            result["time_axis_sample"] = self.time_axis[:100].tolist()  # 只返回前100个时间点
            result["time_axis_dt"] = self.dt
            result["time_axis_length"] = len(self.time_axis)

        return result


def ricker_wavelet(
    frequency: float,
    dt: float,
    duration: float = 0.128,
) -> np.ndarray:
    """生成 Ricker 子波（墨西哥帽子波）

    Ricker 子波是地震勘探中常用的震源子波，具有零相位特性。

    公式：w(t) = (1 - 2π²f²t²) * exp(-π²f²t²)

    Args:
        frequency: 主频 (Hz)
        dt: 采样间隔 (s)
        duration: 子波长度 (s)，默认 0.128s

    Returns:
        子波数组

    Example:
        >>> wavelet = ricker_wavelet(frequency=30.0, dt=0.002)
        >>> len(wavelet)
        64
    """
    n_samples = int(duration / dt)
    t = np.arange(n_samples) * dt
    t = t - t[n_samples // 2]  # 中心对齐

    # Ricker 子波公式
    pf2 = (np.pi * frequency) ** 2
    wavelet = (1 - 2 * pf2 * t**2) * np.exp(-pf2 * t**2)

    # 归一化
    wavelet = wavelet / np.max(np.abs(wavelet))

    return wavelet


def calculate_reflection_coefficients(
    velocity_model: VelocityModel,
    density: Optional[np.ndarray] = None,
) -> np.ndarray:
    """计算各层界面的反射系数

    反射系数公式：R = (Z2 - Z1) / (Z2 + Z1)
    其中 Z = ρ * v (波阻抗)

    Args:
        velocity_model: 速度模型
        density: 密度 (kg/m³)，默认使用 Gardner 关系估计

    Returns:
        反射系数数组，shape: (num_layers - 1,)

    Example:
        >>> model = build_layered_velocity_model([2000, 3000], [500, 800])
        >>> rc = calculate_reflection_coefficients(model)
        >>> len(rc)
        1
    """
    velocities = velocity_model.velocities
    n_layers = len(velocities)

    # 如果未提供密度，使用 Gardner 关系估计
    # ρ = 0.31 * v^0.25 (empirical relation)
    if density is None:
        density = 0.31 * (velocities ** 0.25)

    # 计算波阻抗
    impedance = density * velocities

    # 计算反射系数（界面数 = 层数 - 1）
    reflection_coeffs = np.zeros(n_layers - 1)
    for i in range(n_layers - 1):
        Z1 = impedance[i]
        Z2 = impedance[i + 1]
        reflection_coeffs[i] = (Z2 - Z1) / (Z2 + Z1)

    return reflection_coeffs


def calculate_traveltime_hyperbola(
    offset: float,
    t0: float,
    v_rms: float,
) -> float:
    """计算双曲线时距

    双曲线时距关系：t(x) = sqrt(t0^2 + x^2/v_rms^2)

    Args:
        offset: 炮检距 (m)
        t0: 零炮检距时间 (s)
        v_rms: 均方根速度 (m/s)

    Returns:
        走时 (s)

    Example:
        >>> t = calculate_traveltime_hyperbola(1000, 0.5, 3000)
        >>> t > 0.5
        True
    """
    return np.sqrt(t0**2 + (offset / v_rms) ** 2)


def calculate_rms_velocity(
    velocities: np.ndarray,
    thicknesses: np.ndarray,
) -> np.ndarray:
    """计算均方根速度

    RMS 速度公式：v_rms = sqrt(Σ(v_i² * t_i) / Σt_i)

    Args:
        velocities: 各层速度 (m/s)
        thicknesses: 各层厚度 (m)

    Returns:
        各界面的 RMS 速度，shape: (num_layers,)
    """
    n_layers = len(velocities)
    v_rms = np.zeros(n_layers)

    sum_vt = 0.0
    sum_t = 0.0

    for i in range(n_layers):
        # 单程旅行时
        t_i = thicknesses[i] / velocities[i]
        sum_vt += velocities[i]**2 * t_i
        sum_t += t_i

        v_rms[i] = np.sqrt(sum_vt / sum_t) if sum_t > 0 else velocities[i]

    return v_rms


def seismic_forward_1d(
    velocity_model: VelocityModel,
    source_frequency: float = 30.0,
    receiver_offsets: Optional[List[float]] = None,
    time_length: float = 2.0,
    dt: float = 0.002,
) -> SyntheticSeismogram:
    """一维地震正演模拟

    基于射线理论生成合成地震记录。

    流程：
    1. 生成 Ricker 震源子波
    2. 计算各层界面的反射系数
    3. 计算各层的 RMS 速度
    4. 对每个炮检距：
       - 计算各反射层的双曲线时距
       - 在对应时间位置放置反射子波（振幅 = 反射系数）
    5. 通过褶积生成最终地震道

    Args:
        velocity_model: 速度模型
        source_frequency: 震源主频 (Hz)，范围 5-100 Hz
        receiver_offsets: 接收器炮检距列表 (m)，默认 [0, 500, 1000, 1500, 2000]
        time_length: 记录长度 (s)
        dt: 采样间隔 (s)

    Returns:
        合成地震记录对象

    Example:
        >>> from .velocity_model import build_layered_velocity_model
        >>> model = build_layered_velocity_model([2000, 3000, 4000], [500, 800, 1000])
        >>> seismogram = seismic_forward_1d(model, source_frequency=30.0)
        >>> seismogram.n_receivers
        5
    """
    # 默认炮检距
    if receiver_offsets is None:
        receiver_offsets = [0, 500, 1000, 1500, 2000]

    offsets = np.array(receiver_offsets)
    n_receivers = len(offsets)

    # 时间轴
    n_samples = int(time_length / dt)
    time_axis = np.arange(n_samples) * dt

    # 生成震源子波
    wavelet = ricker_wavelet(source_frequency, dt)
    wavelet_length = len(wavelet)

    # 计算反射系数
    reflection_coeffs = calculate_reflection_coefficients(velocity_model)
    n_reflectors = len(reflection_coeffs)

    # 计算 RMS 速度
    v_rms = calculate_rms_velocity(
        velocity_model.velocities,
        velocity_model.thicknesses
    )

    # 计算零炮检距时间（单程时间 * 2）
    t0_values = np.zeros(n_reflectors)
    cumulative_time = 0.0
    for i in range(n_reflectors):
        cumulative_time += velocity_model.thicknesses[i] / velocity_model.velocities[i]
        t0_values[i] = 2 * cumulative_time  # 双程时

    # 初始化地震道
    traces = np.zeros((n_receivers, n_samples))

    # 对每个接收器生成地震道
    for i_recv, offset in enumerate(offsets):
        # 创建反射率序列（脉冲）
        reflectivity = np.zeros(n_samples)

        for i_refl in range(n_reflectors):
            # 计算该反射层的双曲线时距
            t = calculate_traveltime_hyperbola(
                offset,
                t0_values[i_refl],
                v_rms[i_refl]
            )

            # 找到对应的时间索引
            sample_idx = int(t / dt)

            if 0 <= sample_idx < n_samples:
                reflectivity[sample_idx] += reflection_coeffs[i_refl]

        # 褶积反射率与子波
        trace = np.convolve(reflectivity, wavelet, mode='same')
        traces[i_recv, :] = trace

    return SyntheticSeismogram(
        traces=traces,
        time_axis=time_axis,
        offsets=offsets,
        dt=dt,
        source_frequency=source_frequency,
        velocity_model=velocity_model,
    )


def validate_forward_parameters(
    source_frequency: float,
    dt: float,
    time_length: float,
) -> Tuple[bool, str]:
    """验证正演参数的合理性

    Args:
        source_frequency: 震源频率 (Hz)
        dt: 采样间隔 (s)
        time_length: 记录长度 (s)

    Returns:
        (is_valid, error_message)
    """
    # 检查频率范围
    if not (5 <= source_frequency <= 100):
        return False, f"震源频率 {source_frequency} Hz 超出合理范围 [5, 100] Hz"

    # 检查 Nyquist 采样定理
    nyquist_dt = 1.0 / (2 * source_frequency)
    if dt > nyquist_dt:
        return False, f"采样间隔 {dt}s 不满足 Nyquist 准则，应 ≤ {nyquist_dt:.4f}s"

    # 检查记录长度
    if time_length <= 0:
        return False, f"记录长度必须 > 0，当前值: {time_length}s"

    if time_length > 10:
        return False, f"记录长度 {time_length}s 过长，建议 ≤ 10s"

    return True, ""


__all__ = [
    "SyntheticSeismogram",
    "ricker_wavelet",
    "calculate_reflection_coefficients",
    "calculate_traveltime_hyperbola",
    "calculate_rms_velocity",
    "seismic_forward_1d",
    "validate_forward_parameters",
]
