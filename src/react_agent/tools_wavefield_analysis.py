"""Wavefield Analysis Tools for GeoWorld

This module provides LangChain tool wrappers for analyzing seismic wavefields and traces.

Tools:
1. seismic_trace_analyzer - Analyze seismic traces (1D time series)
2. wavefield_snapshot_analyzer - Analyze 2D wavefield snapshots

Author: GeoWorld Team
Date: 2025-11-25
"""

from __future__ import annotations

import json
import numpy as np
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, field_validator
from langchain_core.tools import StructuredTool
from scipy import signal
from scipy.fft import fft, fftfreq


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


def find_first_break(trace: np.ndarray, threshold_factor: float = 3.0) -> int:
    """Find first break (first arrival) in seismic trace
    
    Args:
        trace: Seismic trace (1D array)
        threshold_factor: Threshold as multiple of noise level
        
    Returns:
        Index of first break
    """
    # Estimate noise level from first 10% of trace
    noise_window = int(len(trace) * 0.1)
    noise_level = np.std(trace[:noise_window])
    
    threshold = threshold_factor * noise_level
    
    # Find first sample exceeding threshold
    abs_trace = np.abs(trace)
    first_break_idx = np.where(abs_trace > threshold)[0]
    
    if len(first_break_idx) > 0:
        return int(first_break_idx[0])
    else:
        return 0


def compute_dominant_frequency(trace: np.ndarray, dt: float) -> float:
    """Compute dominant frequency using FFT
    
    Args:
        trace: Seismic trace (1D array)
        dt: Time sampling interval (s)
        
    Returns:
        Dominant frequency (Hz)
    """
    n = len(trace)
    fft_vals = np.abs(fft(trace))
    freqs = fftfreq(n, dt)
    
    # Only positive frequencies
    positive_freqs = freqs[:n//2]
    positive_fft = fft_vals[:n//2]
    
    # Find dominant frequency
    dom_freq_idx = np.argmax(positive_fft)
    dom_freq = positive_freqs[dom_freq_idx]
    
    return float(abs(dom_freq))


# ============================================================================
# Tool 1: Seismic Trace Analyzer
# ============================================================================

class SeismicTraceAnalyzerInput(BaseModel):
    """Input schema for seismic_trace_analyzer tool"""
    
    trace_data: List[float] = Field(
        description="地震道数据（1D时间序列）",
        min_length=10
    )
    
    dt: float = Field(
        default=0.001,
        description="时间采样间隔 (s)",
        gt=0,
        le=0.1
    )
    
    threshold_factor: float = Field(
        default=3.0,
        description="初至拾取阈值倍数（相对于噪声水平）",
        gt=0,
        le=10
    )
    
    @field_validator('trace_data')
    @classmethod
    def validate_trace_data(cls, v):
        """Validate trace data is not all zeros"""
        if all(x == 0 for x in v):
            raise ValueError("trace_data不能全为0")
        return v


def seismic_trace_analyzer_tool(
    trace_data: List[float],
    dt: float = 0.001,
    threshold_factor: float = 3.0
) -> str:
    """地震道分析工具
    
    分析地震道（1D时间序列），提取关键特征。
    
    分析内容：
    - 初至拾取（first break picking）
    - 振幅统计（最大值、RMS、峰峰值）
    - 频率分析（主频、频带）
    - 能量分布
    
    适用场景：
    - 正演模拟结果质量检查
    - 初至波到达时间分析
    - 频率内容分析
    - 地震记录特征提取
    
    Args:
        trace_data: 地震道数据
        dt: 时间采样间隔
        threshold_factor: 初至拾取阈值
        
    Returns:
        JSON字符串，包含分析结果和中文解释
    """
    try:
        trace = np.array(trace_data, dtype=np.float32)
        n_samples = len(trace)
        duration = n_samples * dt
        
        # 1. Amplitude analysis
        max_amp = float(np.max(np.abs(trace)))
        rms_amp = float(np.sqrt(np.mean(trace**2)))
        peak_to_peak = float(np.max(trace) - np.min(trace))
        
        # 2. First break picking
        first_break_idx = find_first_break(trace, threshold_factor)
        first_break_time = first_break_idx * dt
        
        # 3. Frequency analysis
        dominant_freq = compute_dominant_frequency(trace, dt)
        
        # 4. Energy analysis
        total_energy = float(np.sum(trace**2))
        
        # Generate interpretation
        interpretation = f"""✅ 地震道分析完成

📊 波形特征：
   - 采样点数：{n_samples}
   - 记录长度：{duration:.3f} 秒
   - 采样率：{1/dt:.0f} Hz
   
📈 振幅分析：
   - 最大振幅：{max_amp:.6f}
   - RMS振幅：{rms_amp:.6f}
   - 峰峰值：{peak_to_peak:.6f}
   
⏱️ 初至分析：
   - 初至时间：{first_break_time:.4f} 秒
   - 初至采样点：{first_break_idx}
   
🎵 频率分析：
   - 主频：{dominant_freq:.1f} Hz
   - 有效频带：{dominant_freq*0.5:.1f} - {dominant_freq*1.5:.1f} Hz（估算）
   
⚡ 能量分析：
   - 总能量：{total_energy:.6e}
"""
        
        # Prepare results
        results = {
            'status': 'success',
            'trace_info': {
                'n_samples': n_samples,
                'duration': duration,
                'sampling_rate': 1/dt,
                'dt': dt
            },
            'amplitude_analysis': {
                'max_amplitude': max_amp,
                'rms_amplitude': rms_amp,
                'peak_to_peak': peak_to_peak
            },
            'first_break': {
                'time': first_break_time,
                'sample_index': first_break_idx
            },
            'frequency_analysis': {
                'dominant_frequency_hz': dominant_freq
            },
            'energy': {
                'total_energy': total_energy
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
            'interpretation': f"❌ 地震道分析失败：{str(e)}"
        }, ensure_ascii=False, indent=2)


# Create StructuredTool
SEISMIC_TRACE_ANALYZER_TOOL = StructuredTool.from_function(
    func=seismic_trace_analyzer_tool,
    name="seismic_trace_analyzer",
    description="""地震道分析器 - 分析1D地震时间序列（单道波形）

**何时使用此工具**：
- 分析单条地震道（1D时间序列）
- 提取地震道的时间域特征
- 分析trace的频率内容
- 检测first break（初至）

**数据类型**：1D时间序列（与2D空间快照不同）

**分析内容**：
- 初至拾取（first break picking）
- 振幅统计（最大值、RMS、峰峰值）
- 频率分析（主频、频带、FFT）
- 能量计算
- 波形特征提取

**输入**：地震道数据（1D数组）+ 时间采样间隔dt
**输出**：时间域统计 + 频率分析 + 能量信息 + 中文解释

**典型查询**：
- "分析这条地震道的频率特征"
- "检测地震记录的初至时间"
- "计算这个trace的主频和RMS振幅"
- "我想知道这个波形的first break在哪里"
- "分析合成地震记录的质量"

**与wavefield_snapshot_analyzer的区别**：
- 本工具：分析1D时间序列（nt × 1，某一位置随时间变化）
- wavefield_snapshot_analyzer：分析2D空间快照（nz × nx，某一时刻的空间分布）

**典型应用**：
- 正演模拟地震记录检查
- 初至波到达时间拾取
- 频率内容质量评估
- 单道波形特征提取

**关键词**: seismic trace, trace analyzer, 地震道, 地震道分析, 1D trace,
first break, 初至, frequency analysis, 频率分析, dominant frequency, 主频,
RMS amplitude, RMS振幅, time series, 时间序列, trace data, waveform, 波形
""",
    args_schema=SeismicTraceAnalyzerInput,
    strict=True
)


# ============================================================================
# Tool 2: Wavefield Snapshot Analyzer
# ============================================================================

class WavefieldSnapshotAnalyzerInput(BaseModel):
    """Input schema for wavefield_snapshot_analyzer tool"""
    
    wavefield_json: str = Field(
        description=(
            "波场快照JSON字符串。\n"
            "格式: {\"wavefield\": [[...], [...]], \"nx\": ..., \"nz\": ...}\n"
            "wavefield为2D数组（nz × nx）"
        )
    )
    
    dx: float = Field(
        default=10.0,
        description="X方向网格间距 (m)",
        gt=0,
        le=1000
    )
    
    dz: float = Field(
        default=10.0,
        description="Z方向网格间距 (m)",
        gt=0,
        le=1000
    )
    
    @field_validator('wavefield_json')
    @classmethod
    def validate_wavefield_json(cls, v):
        """Validate wavefield_json is valid JSON"""
        try:
            data = json.loads(v)
            if 'wavefield' not in data:
                raise ValueError("wavefield_json must contain 'wavefield' key")
            return v
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON format: {e}")


def wavefield_snapshot_analyzer_tool(
    wavefield_json: str,
    dx: float = 10.0,
    dz: float = 10.0
) -> str:
    """波场快照分析工具
    
    分析2D波场快照，提取空间分布特征。
    
    分析内容：
    - 波场振幅统计（最大值、RMS、分布）
    - 能量分布（空间积分）
    - 波前位置估算
    - 空间覆盖范围
    
    适用场景：
    - FDTD正演结果分析
    - 波场传播特征提取
    - 空间采样质量检查
    - 波场可视化辅助
    
    Args:
        wavefield_json: 波场快照JSON字符串
        dx: X方向网格间距
        dz: Z方向网格间距
        
    Returns:
        JSON字符串，包含分析结果和中文解释
    """
    try:
        # Parse wavefield JSON
        wavefield_data = json.loads(wavefield_json)
        wavefield = np.array(wavefield_data['wavefield'], dtype=np.float32)
        
        nz, nx = wavefield.shape
        
        # 1. Amplitude analysis
        max_amp = float(np.max(np.abs(wavefield)))
        rms_amp = float(np.sqrt(np.mean(wavefield**2)))
        
        # 2. Energy analysis
        total_energy = float(np.sum(wavefield**2) * dx * dz)
        
        # 3. Spatial distribution
        # Find maximum amplitude location
        max_idx = np.unravel_index(np.argmax(np.abs(wavefield)), wavefield.shape)
        max_z = max_idx[0] * dz
        max_x = max_idx[1] * dx
        
        # Estimate wavefront extent (region with significant amplitude)
        threshold = 0.1 * max_amp
        significant_region = np.abs(wavefield) > threshold
        n_significant = int(np.sum(significant_region))
        coverage_percent = (n_significant / wavefield.size) * 100
        
        # Generate interpretation
        model_width = nx * dx
        model_depth = nz * dz
        
        interpretation = f"""✅ 波场快照分析完成

📐 模型尺寸：
   - 网格：{nz} × {nx} (nz × nx)
   - 物理尺寸：{model_depth:.0f}m × {model_width:.0f}m
   - 网格间距：dx={dx}m, dz={dz}m
   
📊 振幅分析：
   - 最大振幅：{max_amp:.6f}
   - RMS振幅：{rms_amp:.6f}
   - 最大值位置：(x={max_x:.1f}m, z={max_z:.1f}m)
   
⚡ 能量分析：
   - 总能量：{total_energy:.6e}
   
🌊 波场分布：
   - 显著区域：{coverage_percent:.1f}% (振幅>{threshold:.6f})
   - 有效网格点：{n_significant}/{wavefield.size}
"""
        
        # Prepare results
        results = {
            'status': 'success',
            'wavefield_info': {
                'shape': [nz, nx],
                'nx': nx,
                'nz': nz,
                'dx': dx,
                'dz': dz,
                'model_width_m': model_width,
                'model_depth_m': model_depth
            },
            'amplitude_analysis': {
                'max_amplitude': max_amp,
                'rms_amplitude': rms_amp,
                'max_location_x_m': max_x,
                'max_location_z_m': max_z
            },
            'energy_analysis': {
                'total_energy': total_energy
            },
            'spatial_distribution': {
                'coverage_percent': coverage_percent,
                'n_significant_points': n_significant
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
            'interpretation': f"❌ 波场快照分析失败：{str(e)}"
        }, ensure_ascii=False, indent=2)


# Create StructuredTool
WAVEFIELD_SNAPSHOT_ANALYZER_TOOL = StructuredTool.from_function(
    func=wavefield_snapshot_analyzer_tool,
    name="wavefield_snapshot_analyzer",
    description="""波场快照分析器 - 分析2D波场空间分布和传播特征

**何时使用此工具**：
- 分析2D波场快照（空间数据，nz × nx）
- 检查波场传播特征
- 评估FDTD/有限差分的空间采样
- 分析wavefield数据是否合理

**数据类型**：2D空间快照（与1D时间序列不同）

**分析内容**：
- 空间振幅分布（最大值位置、RMS）
- 波场能量统计
- 空间覆盖率分析
- 波前传播特征

**输入**：波场快照JSON（包含2D wavefield数组）
**输出**：空间统计 + 能量分析 + 中文解释

**典型查询**：
- "检查波场快照的振幅分布"
- "分析FDTD模拟的波场传播特征"
- "计算2D波场的能量和最大振幅"
- "这个wavefield数据看起来合理吗？"
- "评估声波正演的空间采样是否足够"

**与seismic_trace_analyzer的区别**：
- 本工具：分析2D空间快照（nz × nx，某一时刻的波场）
- seismic_trace_analyzer：分析1D时间序列（nt × 1，某一位置的记录）

**典型应用**：
- FDTD正演波场检查
- 波场传播可视化辅助
- 空间采样质量验证
- 波前位置估算

**关键词**: wavefield snapshot, 2D wavefield, 波场快照, 波场分析,
spatial distribution, 空间分布, FDTD, wavefield propagation, 波场传播,
spatial sampling, 空间采样, wavefield data, 波场数据, 合理
""",
    args_schema=WavefieldSnapshotAnalyzerInput,
    strict=True
)


# ============================================================================
# Export Tools
# ============================================================================

WAVEFIELD_ANALYSIS_TOOLS = [
    SEISMIC_TRACE_ANALYZER_TOOL,
    WAVEFIELD_SNAPSHOT_ANALYZER_TOOL
]

__all__ = [
    'SEISMIC_TRACE_ANALYZER_TOOL',
    'WAVEFIELD_SNAPSHOT_ANALYZER_TOOL',
    'WAVEFIELD_ANALYSIS_TOOLS',
    'seismic_trace_analyzer_tool',
    'wavefield_snapshot_analyzer_tool',
    'SeismicTraceAnalyzerInput',
    'WavefieldSnapshotAnalyzerInput'
]
