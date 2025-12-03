"""地震波形质量检查

用于检查合成地震记录的质量和物理合理性。

检查内容：
- 数值稳定性（NaN/Inf 检测）
- 振幅范围（削波检测）
- 频谱分析（主频检测）
- 信噪比估计（SNR）

参考文献：
- Yilmaz, O. (2001). Seismic Data Analysis. SEG.
"""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass
from typing import List, Optional, Tuple

from .seismic_forward import SyntheticSeismogram


@dataclass
class QCReport:
    """质量控制报告

    Attributes:
        is_valid: 是否通过质量检查
        issues: 发现的问题列表
        warnings: 警告列表
        metrics: 质量指标字典
    """

    is_valid: bool
    issues: List[str]
    warnings: List[str]
    metrics: dict

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "is_valid": self.is_valid,
            "issues": self.issues,
            "warnings": self.warnings,
            "metrics": self.metrics,
        }


def check_numerical_stability(traces: np.ndarray) -> Tuple[bool, List[str]]:
    """检查数值稳定性

    Args:
        traces: 地震道数据

    Returns:
        (is_stable, issues)
    """
    issues = []

    # 检查 NaN
    if np.any(np.isnan(traces)):
        n_nan = np.sum(np.isnan(traces))
        issues.append(f"发现 {n_nan} 个 NaN 值")

    # 检查 Inf
    if np.any(np.isinf(traces)):
        n_inf = np.sum(np.isinf(traces))
        issues.append(f"发现 {n_inf} 个 Inf 值")

    is_stable = len(issues) == 0
    return is_stable, issues


def check_amplitude_range(
    traces: np.ndarray,
    max_amplitude: float = 100.0,
) -> Tuple[bool, List[str], List[str]]:
    """检查振幅范围

    Args:
        traces: 地震道数据
        max_amplitude: 最大合理振幅

    Returns:
        (is_valid, issues, warnings)
    """
    issues = []
    warnings = []

    # 计算振幅统计
    max_val = np.max(np.abs(traces))
    mean_val = np.mean(np.abs(traces))
    std_val = np.std(traces)

    # 检查是否全零
    if max_val == 0:
        issues.append("波形全零，可能未生成数据")
        return False, issues, warnings

    # 检查是否超出合理范围
    if max_val > max_amplitude:
        warnings.append(
            f"最大振幅 {max_val:.2f} 超出预期范围 {max_amplitude}"
        )

    # 检查振幅是否异常小
    if max_val < 1e-10:
        warnings.append(
            f"最大振幅 {max_val:.2e} 异常小，可能存在数值问题"
        )

    # 检查削波（如果振幅接近同一个值）
    if std_val / mean_val < 0.01:  # 变异系数很小
        warnings.append("振幅变化很小，可能存在削波现象")

    is_valid = len(issues) == 0
    return is_valid, issues, warnings


def estimate_snr(
    traces: np.ndarray,
    signal_window: Optional[Tuple[int, int]] = None,
) -> float:
    """估计信噪比（SNR）

    简化估计：假设信号在前半部分，噪声在后半部分。

    Args:
        traces: 地震道数据，shape: (n_traces, n_samples)
        signal_window: 信号窗口索引 (start, end)，默认前50%

    Returns:
        SNR (dB)
    """
    n_samples = traces.shape[1]

    if signal_window is None:
        signal_start = 0
        signal_end = n_samples // 2
    else:
        signal_start, signal_end = signal_window

    # 信号窗口
    signal = traces[:, signal_start:signal_end]
    signal_power = np.mean(signal ** 2)

    # 噪声窗口（后半部分）
    noise = traces[:, signal_end:]
    noise_power = np.mean(noise ** 2)

    if noise_power == 0:
        return float('inf')  # 无噪声

    snr = 10 * np.log10(signal_power / noise_power)
    return snr


def analyze_spectrum(
    traces: np.ndarray,
    dt: float,
) -> Tuple[float, np.ndarray]:
    """分析频谱，检测主频

    Args:
        traces: 地震道数据
        dt: 采样间隔 (s)

    Returns:
        (dominant_frequency, power_spectrum)
    """
    # 取第一道进行频谱分析
    trace = traces[0, :]

    # FFT
    n = len(trace)
    frequencies = np.fft.fftfreq(n, dt)
    fft_values = np.fft.fft(trace)
    power_spectrum = np.abs(fft_values) ** 2

    # 只看正频率
    positive_freq_idx = frequencies > 0
    positive_freqs = frequencies[positive_freq_idx]
    positive_power = power_spectrum[positive_freq_idx]

    # 找主频
    dominant_idx = np.argmax(positive_power)
    dominant_frequency = positive_freqs[dominant_idx]

    return dominant_frequency, positive_power


def seismic_waveform_qc(
    seismogram: SyntheticSeismogram,
    expected_snr_min: float = 5.0,
    max_amplitude: float = 100.0,
) -> QCReport:
    """波形质量检查

    检查合成地震记录的质量和物理合理性。

    Args:
        seismogram: 合成地震记录
        expected_snr_min: 期望的最小SNR (dB)
        max_amplitude: 最大合理振幅

    Returns:
        QCReport 对象

    Example:
        >>> from .seismic_forward import seismic_forward_1d
        >>> from .velocity_model import build_layered_velocity_model
        >>> model = build_layered_velocity_model([2000, 3000], [500, 800])
        >>> seismogram = seismic_forward_1d(model, source_frequency=30.0)
        >>> report = seismic_waveform_qc(seismogram)
        >>> report.is_valid
        True
    """
    issues = []
    warnings = []
    metrics = {}

    # 1. 数值稳定性检查
    is_stable, stability_issues = check_numerical_stability(seismogram.traces)
    issues.extend(stability_issues)
    metrics["numerical_stability"] = is_stable

    # 2. 振幅范围检查
    is_amp_valid, amp_issues, amp_warnings = check_amplitude_range(
        seismogram.traces, max_amplitude
    )
    issues.extend(amp_issues)
    warnings.extend(amp_warnings)

    max_amplitude_val = float(np.max(np.abs(seismogram.traces)))
    mean_amplitude_val = float(np.mean(np.abs(seismogram.traces)))
    metrics["max_amplitude"] = max_amplitude_val
    metrics["mean_amplitude"] = mean_amplitude_val

    # 3. SNR 估计
    snr = estimate_snr(seismogram.traces)
    metrics["snr_db"] = float(snr)

    if np.isfinite(snr) and snr < expected_snr_min:
        warnings.append(
            f"SNR {snr:.1f} dB 低于期望值 {expected_snr_min} dB"
        )

    # 4. 频谱分析
    dominant_freq, _ = analyze_spectrum(seismogram.traces, seismogram.dt)
    metrics["dominant_frequency_hz"] = float(dominant_freq)

    # 检查主频是否与震源频率一致
    freq_diff = abs(dominant_freq - seismogram.source_frequency)
    if freq_diff > seismogram.source_frequency * 0.3:  # 30% 偏差
        warnings.append(
            f"主频 {dominant_freq:.1f} Hz 与震源频率 {seismogram.source_frequency:.1f} Hz 偏差较大"
        )

    # 5. Nyquist 准则检查
    nyquist_freq = 1 / (2 * seismogram.dt)
    metrics["nyquist_frequency_hz"] = nyquist_freq

    if seismogram.source_frequency > nyquist_freq:
        issues.append(
            f"震源频率 {seismogram.source_frequency:.1f} Hz 超过 Nyquist 频率 {nyquist_freq:.1f} Hz"
        )

    # 综合判断
    is_valid = len(issues) == 0

    return QCReport(
        is_valid=is_valid,
        issues=issues,
        warnings=warnings,
        metrics=metrics,
    )


__all__ = [
    "QCReport",
    "check_numerical_stability",
    "check_amplitude_range",
    "estimate_snr",
    "analyze_spectrum",
    "seismic_waveform_qc",
]
