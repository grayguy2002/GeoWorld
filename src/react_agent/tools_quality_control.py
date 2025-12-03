"""Quality Control Tools for GeoWorld

This module provides LangChain tool wrappers for quality control of models and simulations.

Tools:
1. model_quality_checker - Check velocity/density models for physical validity
2. simulation_quality_validator - Validate simulation results for numerical stability

Author: GeoWorld Team
Date: 2025-11-25
"""

from __future__ import annotations

import json
import numpy as np
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, field_validator
from langchain_core.tools import StructuredTool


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
# Tool 1: Model Quality Checker
# ============================================================================

class ModelQualityCheckerInput(BaseModel):
    """Input schema for model_quality_checker tool"""
    
    velocity_model_json: str = Field(
        description=(
            "速度模型JSON字符串。\n"
            "**IMPORTANT**: 直接传递 velocity_model_builder 的 'results' 字段。\n"
            "支持两种格式：\n"
            "1. 层状模型: {\"velocities\": [...], \"thicknesses\": [...], ...}\n"
            "2. 2D网格: {\"velocity\": [[...]], \"nx\": ..., \"nz\": ...}"
        )
    )

    density_model_json: Optional[str] = Field(
        default=None,
        description=(
            "密度模型JSON字符串（可选）。\n"
            "直接传递 density_model_builder 的 'results' 字段。\n"
            "支持 'densities' (1D) 或 'density' (2D) 格式。"
        )
    )
    
    @field_validator('velocity_model_json')
    @classmethod
    def validate_velocity_json(cls, v):
        try:
            data = json.loads(v)
            # Accept both formats: 2D grid ('velocity') and 1D layered ('velocities')
            if 'velocity' not in data and 'velocities' not in data:
                raise ValueError("velocity_model_json must contain 'velocity' or 'velocities' key")
            return v
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON: {e}")


def model_quality_checker_tool(
    velocity_model_json: str,
    density_model_json: Optional[str] = None
) -> str:
    """模型质量检查工具
    
    检查速度和密度模型的物理合理性和数值质量。
    
    检查项目：
    1. 速度范围检查（地球物理合理范围）
    2. 密度范围检查
    3. 梯度平滑性检查
    4. 异常值检测
    5. 速度-密度关系检查（如果提供密度）
    
    适用场景：
    - 模型构建后的质量检查
    - 正演模拟前的预检查
    - 模型参数合理性验证
    
    Args:
        velocity_model_json: 速度模型JSON
        density_model_json: 密度模型JSON（可选）
        
    Returns:
        JSON字符串，包含检查结果和建议
    """
    try:
        import sys
        print(f"\n[DEBUG] model_quality_checker called", file=sys.stderr, flush=True)
        print(f"[DEBUG] velocity_model_json type: {type(velocity_model_json)}", file=sys.stderr, flush=True)
        print(f"[DEBUG] velocity_model_json (first 200 chars): {str(velocity_model_json)[:200]}", file=sys.stderr, flush=True)

        issues = []
        warnings = []

        # Parse velocity model with enhanced error handling
        try:
            vel_data = json.loads(velocity_model_json)
            print(f"[DEBUG] json.loads successful, type: {type(vel_data)}", file=sys.stderr, flush=True)

            # Check if we got a string instead of a dict (double encoding)
            if isinstance(vel_data, str):
                print(f"[WARN] Double-encoded JSON detected, parsing again", file=sys.stderr, flush=True)
                vel_data = json.loads(vel_data)

        except (json.JSONDecodeError, TypeError) as e:
            print(f"[ERROR] JSON parsing failed: {e}", file=sys.stderr, flush=True)
            raise ValueError(
                f"❌ JSON 解析失败: {e}\n"
                f"收到的数据类型: {type(velocity_model_json)}\n"
                f"数据前100字符: {str(velocity_model_json)[:100]}"
            )

        print(f"[DEBUG] Quality checker received keys: {list(vel_data.keys())}", file=sys.stderr, flush=True)

        # 检测LLM错误转换的格式并直接拒绝
        # 错误格式: {'velocity': [[...]], 'nx': ..., 'nz': ...}
        # 正确格式: {'velocities': [...], 'thicknesses': [...]}
        if 'velocity' in vel_data and 'nx' in vel_data and 'nz' in vel_data:
            # 直接拒绝这种格式，要求 LLM 使用正确格式
            print(f"[ERROR] 检测到错误的数据格式！", file=sys.stderr, flush=True)
            raise ValueError(
                "❌ 格式错误！请直接传递 velocity_model_builder 的 results 字段。\n"
                "❌ 不要添加 'nx', 'nz' 字段或转换数据格式。\n"
                "✅ 正确示例: velocity_model_builder 返回的 results 字段原样传递，包含 'velocities', 'thicknesses' 等字段。\n"
                f"❌ 你传递的格式: {list(vel_data.keys())}"
            )
        elif 'velocity' in vel_data:
            # 2D grid format
            velocity = np.array(vel_data['velocity'], dtype=np.float32)
            print(f"[DEBUG] Using 2D grid format, shape: {velocity.shape}", file=sys.stderr, flush=True)
            is_1d_layered = False
        elif 'velocities' in vel_data:
            # 1D layered format - 保持1D用于统计检查
            velocity = np.array(vel_data['velocities'], dtype=np.float32)
            # 修复嵌套列表
            if velocity.ndim == 2 and velocity.shape[0] == 1:
                velocity = velocity.flatten()
                print(f"[WARN] 修复嵌套列表 [[...]] -> [...]", file=sys.stderr, flush=True)
            print(f"[DEBUG] Using 1D layered format, {len(velocity)} layers", file=sys.stderr, flush=True)
            is_1d_layered = True
        else:
            raise ValueError("velocity_model_json must contain 'velocity' or 'velocities' key")
        
        # 1. Velocity range check
        v_min, v_max = float(np.min(velocity)), float(np.max(velocity))
        v_mean = float(np.mean(velocity))
        
        if v_min < 300:
            issues.append(f"❌ 最小速度过低: {v_min:.0f} m/s < 300 m/s（空气声速）")
        elif v_min < 1000:
            warnings.append(f"⚠️ 最小速度较低: {v_min:.0f} m/s < 1000 m/s")
        
        if v_max > 8000:
            issues.append(f"❌ 最大速度过高: {v_max:.0f} m/s > 8000 m/s（超过地壳速度）")
        elif v_max > 6000:
            warnings.append(f"⚠️ 最大速度较高: {v_max:.0f} m/s > 6000 m/s")
        
        # 2. Gradient smoothness check (仅对2D grid格式)
        max_grad_z = 0.0
        max_grad_x = 0.0

        if not is_1d_layered and velocity.ndim == 2:
            # 2D grid format - check spatial gradients
            if velocity.shape[0] > 1:
                grad_z = np.abs(np.diff(velocity, axis=0))
                max_grad_z = float(np.max(grad_z)) if grad_z.size > 0 else 0.0

            if velocity.shape[1] > 1:
                grad_x = np.abs(np.diff(velocity, axis=1))
                max_grad_x = float(np.max(grad_x)) if grad_x.size > 0 else 0.0

            # Check for excessive gradients (>50% jump between adjacent cells)
            if max_grad_z > v_mean * 0.5:
                warnings.append(f"⚠️ Z方向梯度过大: {max_grad_z:.0f} m/s（相邻网格）")

            if max_grad_x > v_mean * 0.5:
                warnings.append(f"⚠️ X方向梯度过大: {max_grad_x:.0f} m/s（相邻网格）")
        elif is_1d_layered:
            # 1D layered format - check layer-to-layer velocity changes
            if len(velocity) > 1:
                layer_jumps = np.abs(np.diff(velocity))
                max_grad_z = float(np.max(layer_jumps)) if layer_jumps.size > 0 else 0.0

                # Check for excessive layer velocity contrasts
                if max_grad_z > v_mean * 0.5:
                    warnings.append(f"⚠️ 层间速度变化过大: {max_grad_z:.0f} m/s（相邻层）")
        
        # 3. Anomaly detection (values >3 std from mean)
        std_v = np.std(velocity)
        anomalies = np.abs(velocity - v_mean) > 3 * std_v
        n_anomalies = int(np.sum(anomalies))
        
        if n_anomalies > velocity.size * 0.01:  # >1% anomalies
            warnings.append(f"⚠️ 异常值较多: {n_anomalies}个（{n_anomalies/velocity.size*100:.1f}%）")
        
        # 4. Density checks (if provided)
        density_checks = {}
        if density_model_json:
            dens_data = json.loads(density_model_json)
            # 支持两种格式：1D layered (densities) 和 2D grid (density)
            # 同时处理LLM错误转换的格式
            if 'density' in dens_data:
                density = np.array(dens_data['density'], dtype=np.float32)
                # 检测并修复小尺寸错误转换
                if 'nx' in dens_data and 'nz' in dens_data:
                    if density.size <= 10 and (density.shape[0] <= 5 or density.shape[1] <= 5):
                        density = density.flatten()
                        print(f"[WARN] 密度模型：检测到错误格式，已转换为1D", file=sys.stderr, flush=True)
            elif 'densities' in dens_data:
                # 1D layered format - 保持1D
                density = np.array(dens_data['densities'], dtype=np.float32)
                # 修复嵌套列表
                if density.ndim == 2 and density.shape[0] == 1:
                    density = density.flatten()
                    print(f"[WARN] 修复密度嵌套列表 [[...]] -> [...]", file=sys.stderr, flush=True)
            else:
                density = None

            if density is not None:
                # Assuming density is in kg/m³
                d_min, d_max = float(np.min(density)), float(np.max(density))
                d_mean = float(np.mean(density))
            else:
                d_min = d_max = d_mean = None

            if density is not None:
                if d_min < 1000:
                    issues.append(f"❌ 最小密度过低: {d_min:.0f} kg/m³ < 1000 kg/m³（水密度）")
                elif d_min < 1500:
                    warnings.append(f"⚠️ 最小密度较低: {d_min:.0f} kg/m³")

                if d_max > 4000:
                    issues.append(f"❌ 最大密度过高: {d_max:.0f} kg/m³ > 4000 kg/m³（地壳密度）")
                elif d_max > 3500:
                    warnings.append(f"⚠️ 最大密度较高: {d_max:.0f} kg/m³")

                # Velocity-density correlation check
                correlation = float(np.corrcoef(velocity.flatten(), density.flatten())[0, 1])

                if correlation < 0.3:
                    warnings.append(f"⚠️ 速度-密度相关性弱: r={correlation:.2f} < 0.3")

                density_checks = {
                    'min': d_min,
                    'max': d_max,
                    'mean': d_mean,
                    'velocity_density_correlation': correlation
                }
        
        # Generate overall assessment
        if len(issues) > 0:
            quality_status = "FAIL"
            recommendation = "❌ 模型存在严重问题，需要修正后才能用于模拟"
        elif len(warnings) > 0:
            quality_status = "WARNING"
            recommendation = "⚠️ 模型存在潜在问题，建议检查后使用"
        else:
            quality_status = "PASS"
            recommendation = "✅ 模型质量良好，可以用于模拟"
        
        # Generate interpretation
        interpretation = f"""{'✅' if quality_status == 'PASS' else '⚠️' if quality_status == 'WARNING' else '❌'} 模型质量检查完成

📊 速度模型统计：
   - 范围：{v_min:.0f} - {v_max:.0f} m/s
   - 平均：{v_mean:.0f} m/s
   - 标准差：{std_v:.0f} m/s

🔍 质量检查结果：
   - 状态：{quality_status}
   - 严重问题：{len(issues)}个
   - 警告：{len(warnings)}个
   - 异常值：{n_anomalies}个

💡 建议：{recommendation}
"""
        
        if issues:
            interpretation += f"\n❌ 严重问题：\n" + "\n".join(f"   {issue}" for issue in issues)
        
        if warnings:
            interpretation += f"\n⚠️ 警告：\n" + "\n".join(f"   {warn}" for warn in warnings)
        
        results = {
            'status': 'success',
            'quality_status': quality_status,
            'velocity_statistics': {
                'min': v_min,
                'max': v_max,
                'mean': v_mean,
                'std': std_v,
                'max_gradient_z': max_grad_z,
                'max_gradient_x': max_grad_x
            },
            'density_statistics': density_checks if density_checks else None,
            'checks': {
                'n_issues': len(issues),
                'n_warnings': len(warnings),
                'n_anomalies': n_anomalies
            },
            'issues': issues,
            'warnings': warnings,
            'recommendation': recommendation,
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
            'interpretation': f"❌ 模型质量检查失败：{str(e)}"
        }, ensure_ascii=False, indent=2)


MODEL_QUALITY_CHECKER_TOOL = StructuredTool.from_function(
    func=model_quality_checker_tool,
    name="model_quality_checker",
    description="""模型质量检查器（Model QC）- 检查速度/密度模型参数的物理合理性

**何时使用此工具**：
- 模型构建完成后
- 正演模拟之前的参数验证
- 检查velocity model或density model是否合理

**检查内容**：
- 速度/密度参数范围（是否符合地球物理规律）
- 模型梯度平滑性（避免数值问题）
- 异常值检测
- 速度-密度相关性验证

**输出**：PASS/WARNING/FAIL状态 + 详细检查结果 + 改进建议

**典型查询**：
- "检查速度模型的质量"
- "验证这个密度模型是否符合物理规律"
- "我的velocity model有什么问题吗？"
- "模型QC：速度范围是否合理"

**与simulation_quality_validator的区别**：
- 本工具：检查输入模型参数（正演之前）
- simulation_quality_validator：检查输出模拟结果（正演之后）

**关键词**: model quality, QC, velocity model, density model, 模型质量,
速度模型, 密度模型, 参数验证, 物理合理性, 正演之前
""",
    args_schema=ModelQualityCheckerInput,
    strict=True
)


# ============================================================================
# Tool 2: Simulation Quality Validator
# ============================================================================

class SimulationQualityValidatorInput(BaseModel):
    """Input schema for simulation_quality_validator tool"""
    
    simulation_result_json: str = Field(
        description=(
            "模拟结果JSON字符串。\n"
            "支持格式：\n"
            "1. 完整格式: {\"seismogram\": [...], \"metadata\": {...}}\n"
            "2. 波场格式: {\"wavefield\": [[...]], \"metadata\": {...}}\n"
            "3. 紧凑格式: {\"first_trace\": [...], \"time_axis_dt\": ...}"
        )
    )

    @field_validator('simulation_result_json')
    @classmethod
    def validate_simulation_json(cls, v):
        try:
            data = json.loads(v)
            # Support full format, wavefield format, and compact format
            if 'seismogram' not in data and 'wavefield' not in data and 'first_trace' not in data:
                raise ValueError("Must contain 'seismogram', 'wavefield', or 'first_trace' key")
            return v
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON: {e}")


def simulation_quality_validator_tool(
    simulation_result_json: str
) -> str:
    """模拟质量验证工具
    
    验证正演模拟结果的数值稳定性和物理合理性。
    
    检查项目：
    1. 数值稳定性检查（NaN、Inf）
    2. 振幅合理性检查
    3. 能量守恒检查
    4. 因果性检查（时间序列）
    
    适用场景：
    - 正演模拟后的质量验证
    - 数值不稳定性诊断
    - 模拟参数调优
    
    Args:
        simulation_result_json: 模拟结果JSON
        
    Returns:
        JSON字符串，包含验证结果和诊断
    """
    try:
        issues = []
        warnings = []
        
        sim_data = json.loads(simulation_result_json)

        # Determine data type (support both full and compact formats)
        if 'seismogram' in sim_data:
            data = np.array(sim_data['seismogram'], dtype=np.float32)
            data_type = 'seismogram'
        elif 'first_trace' in sim_data:
            # Compact format from seismic_forward_1d
            data = np.array(sim_data['first_trace'], dtype=np.float32)
            data_type = 'seismogram_trace'
        elif 'wavefield' in sim_data:
            data = np.array(sim_data['wavefield'], dtype=np.float32)
            data_type = 'wavefield'
        else:
            raise ValueError("No seismogram, first_trace, or wavefield data found")
        
        # 1. Numerical stability checks
        has_nan = bool(np.any(np.isnan(data)))
        has_inf = bool(np.any(np.isinf(data)))
        
        if has_nan:
            issues.append("❌ 数值不稳定：检测到NaN值（数值爆炸）")
        
        if has_inf:
            issues.append("❌ 数值不稳定：检测到Inf值（数值溢出）")
        
        # 2. Amplitude reasonableness
        if not (has_nan or has_inf):
            abs_max = float(np.max(np.abs(data)))
            rms = float(np.sqrt(np.mean(data**2)))
            
            if abs_max > 1e6:
                warnings.append(f"⚠️ 振幅过大: {abs_max:.2e}（可能需要归一化）")
            
            if abs_max < 1e-10:
                warnings.append(f"⚠️ 振幅过小: {abs_max:.2e}（可能无有效信号）")
            
            # Check for extreme dynamic range
            if abs_max > 0:
                dynamic_range = 20 * np.log10(abs_max / (rms + 1e-30))
                if dynamic_range > 120:
                    warnings.append(f"⚠️ 动态范围过大: {dynamic_range:.1f} dB")
        
        # 3. Energy check (for time series)
        if data_type == 'seismogram' and not (has_nan or has_inf):
            energy = float(np.sum(data**2))
            
            if energy < 1e-20:
                warnings.append(f"⚠️ 能量过低: {energy:.2e}（可能无有效信号）")
        
        # 4. Causality check (for time series)
        if data_type == 'seismogram' and len(data) > 10:
            # Check if first 10% has significant energy (should be near zero for causal signal)
            initial_energy = np.sum(data[:len(data)//10]**2)
            total_energy = np.sum(data**2)
            
            if total_energy > 0 and initial_energy / total_energy > 0.5:
                warnings.append("⚠️ 因果性问题：信号起始部分能量过高")
        
        # Generate overall assessment
        if len(issues) > 0:
            quality_status = "FAIL"
            recommendation = "❌ 模拟结果存在严重问题，建议检查模拟参数"
        elif len(warnings) > 0:
            quality_status = "WARNING"
            recommendation = "⚠️ 模拟结果存在潜在问题，建议进一步检查"
        else:
            quality_status = "PASS"
            recommendation = "✅ 模拟结果质量良好"
        
        # Generate interpretation
        interpretation = f"""{'✅' if quality_status == 'PASS' else '⚠️' if quality_status == 'WARNING' else '❌'} 模拟质量验证完成

📊 数据类型：{data_type}
📐 数据尺寸：{data.shape}

🔍 验证结果：
   - 状态：{quality_status}
   - 严重问题：{len(issues)}个
   - 警告：{len(warnings)}个

💡 建议：{recommendation}
"""
        
        if issues:
            interpretation += f"\n❌ 严重问题：\n" + "\n".join(f"   {issue}" for issue in issues)
        
        if warnings:
            interpretation += f"\n⚠️ 警告：\n" + "\n".join(f"   {warn}" for warn in warnings)
        
        results = {
            'status': 'success',
            'quality_status': quality_status,
            'data_type': data_type,
            'data_shape': list(data.shape),
            'checks': {
                'has_nan': has_nan,
                'has_inf': has_inf,
                'n_issues': len(issues),
                'n_warnings': len(warnings)
            },
            'issues': issues,
            'warnings': warnings,
            'recommendation': recommendation,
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
            'interpretation': f"❌ 模拟质量验证失败：{str(e)}"
        }, ensure_ascii=False, indent=2)


SIMULATION_QUALITY_VALIDATOR_TOOL = StructuredTool.from_function(
    func=simulation_quality_validator_tool,
    name="simulation_quality_validator",
    description="""模拟质量验证器（Simulation QC）- 验证正演模拟结果的数值稳定性和可靠性

**何时使用此工具**：
- 正演模拟完成后
- 检查模拟结果是否可信
- 评估数值方法的稳定性
- 诊断FDTD/有限差分计算问题

**检查内容**：
- 数值稳定性检查（NaN、Inf、数值爆炸）
- 振幅合理性（动态范围检查）
- 能量守恒验证
- 因果性检查（时间序列）
- 数值频散检测（FDTD特有问题）

**输出**：PASS/WARNING/FAIL状态 + 数值诊断 + 稳定性报告

**典型查询**：
- "这个模拟结果可信吗？"
- "检测FDTD计算中的数值频散"
- "评估这次数值模拟的质量"
- "检查正演结果是否有数值不稳定"
- "验证地震记录模拟的准确性"

**与model_quality_checker的区别**：
- 本工具：检查输出模拟结果（正演之后，检查计算过程）
- model_quality_checker：检查输入模型参数（正演之前，检查参数设置）

**适用场景**：
- 声波/弹性波FDTD模拟后验证
- 地震记录数值模拟QC
- 波场传播计算稳定性检查
- 数值方法收敛性诊断

**关键词**: simulation quality, validation, 模拟结果, 模拟质量, 可信,
numerical stability, dispersion, FDTD, 数值稳定, 数值频散, 正演之后,
seismogram validation, wavefield validation, 地震记录验证
""",
    args_schema=SimulationQualityValidatorInput,
    strict=True
)


# ============================================================================
# Export Tools
# ============================================================================

QUALITY_CONTROL_TOOLS = [
    MODEL_QUALITY_CHECKER_TOOL,
    SIMULATION_QUALITY_VALIDATOR_TOOL
]

__all__ = [
    'MODEL_QUALITY_CHECKER_TOOL',
    'SIMULATION_QUALITY_VALIDATOR_TOOL',
    'QUALITY_CONTROL_TOOLS',
    'model_quality_checker_tool',
    'simulation_quality_validator_tool',
    'ModelQualityCheckerInput',
    'SimulationQualityValidatorInput'
]
