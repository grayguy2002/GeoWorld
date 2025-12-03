"""地震正演规范工具库

Phase 9: Skills System P0/P1 能力建设 - 地震正演规范工具

本模块包含从 GitHub 提取并规范化的地震正演工具，遵循以下原则：
- 统一的 JSON 返回格式
- 完整的参数验证（Pydantic）
- 详细的元数据定义（P0/P1 字段）
- 清晰的物理意义和使用限制

工具清单：
1. velocity_model_builder - 速度模型构建器（Phase 9.1）
2. seismic_forward_1d - 一维声波正演（Phase 9.3，待实现）
3. seismic_waveform_qc - 波形质量检查（Phase 9.5，待实现）

参考：
- Phase 9 文档: docs/plan/PHASE9_SKILLS_SYSTEM_P0_P1_SEISMIC_FORWARD_INTEGRATION.md
- SimPEG: https://github.com/simpeg/simpeg
"""

from __future__ import annotations

import json
from typing import List, Literal
from pydantic import BaseModel, Field, field_validator
from langchain_core.tools import StructuredTool

from .external.simpeg.velocity_model import (
    build_layered_velocity_model,
    create_simple_basin_model,
    VelocityModel,
)
from .external.simpeg.seismic_forward import (
    seismic_forward_1d as _seismic_forward_1d,
    validate_forward_parameters,
)


# ============================================================================
# Pydantic Schemas
# ============================================================================


class VelocityModelBuilderInput(BaseModel):
    """速度模型构建器输入参数

    定义层状速度模型的参数。支持恒定速度层和简单沉积盆地模型。

    Attributes:
        layer_velocities: 各层速度值 (m/s)，例如 [2000, 3000, 4000]
        layer_thicknesses: 各层厚度值 (m)，例如 [500, 800, 1000]
        model_type: 模型类型（constant=常速层，linear=线性变速）
        preset: 预设模型类型（None=自定义，basin=简单盆地）
        basin_params: 盆地模型参数（仅当 preset='basin' 时使用）
    """

    layer_velocities: List[float] = Field(
        description=(
            "各层速度值 (m/s)，例如 [2000, 3000, 4000]。"
            "速度值必须 > 0，通常递增（沉积盆地特征）。"
        )
    )
    layer_thicknesses: List[float] = Field(
        description=(
            "各层厚度值 (m)，例如 [500, 800, 1000]。"
            "厚度值必须 > 0，数组长度必须与 layer_velocities 一致。"
        )
    )
    model_type: Literal["constant", "linear"] = Field(
        default="constant",
        description=(
            "模型类型：'constant' = 常速层（默认），"
            "'linear' = 线性变速（暂未完全实现）"
        ),
    )

    @field_validator('layer_thicknesses')
    @classmethod
    def validate_thicknesses_match_velocities(cls, v, info):
        """验证thicknesses数组长度与velocities匹配"""
        velocities = info.data.get('layer_velocities')
        if velocities and len(v) != len(velocities):
            raise ValueError(
                f"layer_thicknesses长度({len(v)})必须与"
                f"layer_velocities长度({len(velocities)})一致。\n"
                f"当前velocities={velocities}\n"
                f"当前thicknesses={v}"
            )
        return v


class SeismicForward1DInput(BaseModel):
    """一维地震正演输入参数

    Attributes:
        velocity_model_json: 速度模型的 JSON 字符串（从 velocity_model_builder 获取）
        source_frequency: 震源主频 (Hz)，范围 5-100 Hz
        receiver_offsets: 接收器炮检距列表 (m)
        time_length: 记录长度 (s)
        dt: 采样间隔 (s)
    """

    velocity_model_json: str = Field(
        description=(
            "速度模型的 JSON 字符串，从 velocity_model_builder 工具的 results 字段获取。"
            "包含 velocities, thicknesses, depths 等字段。"
        )
    )
    source_frequency: float = Field(
        default=30.0,
        description="震源主频 (Hz)，范围 5-100 Hz。典型值：低频 10-20 Hz，高频 40-60 Hz。",
    )
    receiver_offsets: List[float] = Field(
        default=[0, 500, 1000, 1500, 2000],
        description="接收器炮检距列表 (m)。例如 [0, 500, 1000, 1500, 2000]。",
    )
    time_length: float = Field(
        default=2.0,
        description="记录长度 (s)。应足够覆盖最深反射，建议 ≤ 10s。",
    )
    dt: float = Field(
        default=0.002,
        description="采样间隔 (s)。必须满足 Nyquist 准则：dt ≤ 1/(2*f_max)。",
    )

    @field_validator('dt')
    @classmethod
    def validate_nyquist(cls, v, info):
        """验证采样间隔满足Nyquist准则"""
        freq = info.data.get('source_frequency')
        if freq:
            nyquist_dt = 1.0 / (2.0 * freq)
            if v > nyquist_dt:
                import os
                debug_mode = os.environ.get('GEOWORLD_DEBUG', '0') == '1'

                if debug_mode:
                    raise ValueError(
                        f"dt={v}s不满足Nyquist准则！\n"
                        f"对于频率f={freq}Hz，dt应≤{nyquist_dt:.4f}s\n"
                        f"建议：dt={nyquist_dt/2:.4f}s（采样率={1/(nyquist_dt/2):.1f}Hz）"
                    )
                else:
                    raise ValueError(
                        f"采样间隔过大：dt={v}s (频率={freq}Hz时应≤{nyquist_dt:.4f}s)"
                    )
        return v

    @field_validator('receiver_offsets')
    @classmethod
    def validate_offsets(cls, v):
        """验证炮检距列表合理性"""
        if not v:
            raise ValueError("receiver_offsets不能为空")
        if any(offset < 0 for offset in v):
            raise ValueError("receiver_offsets不能包含负值")
        if len(v) > 1000:
            raise ValueError("receiver_offsets过多（>1000），可能导致内存问题")
        if len(set(v)) != len(v):
            import os
            if os.environ.get('GEOWORLD_DEBUG', '0') == '1':
                duplicates = [x for x in set(v) if v.count(x) > 1]
                raise ValueError(f"receiver_offsets包含重复值：{duplicates}")
        return v


# ============================================================================
# Tool Functions
# ============================================================================


def velocity_model_builder(
    layer_velocities: List[float],
    layer_thicknesses: List[float],
    model_type: str = "constant",
) -> str:
    """构建层状速度模型，用于地震正演计算

    创建水平层状介质的速度分布模型。每层具有恒定的速度值。
    该模型可用于后续的地震正演建模、射线追踪和合成地震记录生成。

    物理假设：
    - 水平层状介质（不考虑横向速度变化）
    - 各向同性（速度在各方向相同）
    - 速度通常随深度递增（符合沉积盆地压实规律）

    Args:
        layer_velocities: 各层速度 (m/s)，例如 [2000, 3000, 4000]
        layer_thicknesses: 各层厚度 (m)，例如 [500, 800, 1000]
        model_type: 模型类型 ('constant' 或 'linear')

    Returns:
        JSON 格式的结果字符串，包含以下字段：
        - status: "success" 或 "error"
        - results: 模型数据（velocities, thicknesses, depths等）
        - interpretation: 中文解释和摘要

    Example:
        >>> result = velocity_model_builder(
        ...     layer_velocities=[2000, 3000, 4000],
        ...     layer_thicknesses=[500, 800, 1000],
        ...     model_type="constant"
        ... )
        >>> print(json.loads(result)["status"])
        success
    """
    try:
        import sys
        import os

        # 自适应调试输出
        debug_mode = os.environ.get('GEOWORLD_DEBUG', '0') == '1'

        if debug_mode:
            print(f"\n[DEBUG] velocity_model_builder called:", file=sys.stderr, flush=True)
            print(f"  layer_velocities: {layer_velocities}", file=sys.stderr, flush=True)
            print(f"  layer_thicknesses: {layer_thicknesses}", file=sys.stderr, flush=True)
            print(f"  model_type: {model_type}", file=sys.stderr, flush=True)

        # 双重检查（防御性编程）
        if len(layer_velocities) != len(layer_thicknesses):
            raise ValueError(
                f"参数长度不匹配: velocities={len(layer_velocities)}, "
                f"thicknesses={len(layer_thicknesses)}"
            )

        # 调用底层速度模型构建函数
        model = build_layered_velocity_model(
            layer_velocities=layer_velocities,
            layer_thicknesses=layer_thicknesses,
            model_type=model_type,
        )

        # 生成解释文本
        v_min, v_max = model.velocity_range
        interpretation = (
            f"✅ 成功构建 {model.num_layers} 层速度模型\n\n"
            f"模型特征：\n"
            f"  - 速度范围: {v_min:.0f} - {v_max:.0f} m/s\n"
            f"  - 总深度: {model.total_depth:.0f} m\n"
            f"  - 模型类型: {model_type}\n\n"
        )

        # 添加分层信息
        interpretation += "分层详情：\n"
        for i in range(model.num_layers):
            interpretation += (
                f"  第 {i+1} 层: 速度 {model.velocities[i]:.0f} m/s, "
                f"厚度 {model.thicknesses[i]:.0f} m, "
                f"深度 {model.depths[i]:.0f}-{model.depths[i+1]:.0f} m\n"
            )

        # 物理合理性检查
        interpretation += "\n物理合理性：\n"

        # 检查速度是否递增
        if all(model.velocities[i] < model.velocities[i + 1]
               for i in range(model.num_layers - 1)):
            interpretation += "  ✓ 速度递增，符合典型沉积盆地特征\n"
        else:
            interpretation += (
                "  ⚠️ 速度未严格递增，可能存在特殊地质构造（如低速层、逆掩推覆体）\n"
            )

        # 检查速度比
        max_ratio = 1.0
        if model.num_layers > 1:
            ratios = [
                model.velocities[i + 1] / model.velocities[i]
                for i in range(model.num_layers - 1)
            ]
            max_ratio = max(ratios)

        if max_ratio > 5:
            interpretation += (
                f"  ⚠️ 最大层速度比 {max_ratio:.1f} > 5，可能超出物理合理范围\n"
            )
        else:
            interpretation += f"  ✓ 层速度比 ≤ {max_ratio:.1f}，物理合理\n"

        # 添加使用说明
        interpretation += (
            "\n📝 使用说明：\n"
            "  - 可视化: velocity_model_plotter(model_json=json.dumps(results字段))\n"
            "  - 密度转换: density_model_builder(velocity_model_json=json.dumps(results字段))\n"
            "  - 质量检查: model_quality_checker(model_json=json.dumps(results字段))\n\n"
            "⚠️ **重要警告**:\n"
            "  - 不要添加 'nx', 'nz' 等字段\n"
            "  - 不要修改 'velocities' 为嵌套列表 [[...]]\n"
            "  - 直接使用 results 字段，不做任何转换！\n"
        )

        # 返回统一格式
        return json.dumps(
            {
                "status": "success",
                "results": model.to_dict(),
                "interpretation": interpretation,
            },
            ensure_ascii=False,
            indent=2,
        )

    except ValueError as e:
        # 参数验证失败
        return json.dumps(
            {
                "status": "error",
                "error": str(e),
                "error_type": "ValidationError",
                "interpretation": f"❌ 速度模型构建失败：{str(e)}",
            },
            ensure_ascii=False,
            indent=2,
        )
    except Exception as e:
        # 其他未知错误
        return json.dumps(
            {
                "status": "error",
                "error": str(e),
                "error_type": "UnknownError",
                "interpretation": f"❌ 未知错误：{str(e)}",
            },
            ensure_ascii=False,
            indent=2,
        )


def seismic_forward_1d(
    velocity_model_json: str,
    source_frequency: float = 30.0,
    receiver_offsets: List[float] = None,
    time_length: float = 2.0,
    dt: float = 0.002,
) -> str:
    """一维地震正演模拟，生成合成地震记录

    基于射线理论计算地震波传播，生成合成地震记录。
    使用双曲线时距关系和褶积模型模拟反射波。

    物理原理：
    - 射线理论：假设波以射线形式传播
    - 双曲线时距：t(x) = sqrt(t0^2 + x^2/v_rms^2)
    - 褶积模型：seismogram = reflectivity * wavelet

    Args:
        velocity_model_json: 速度模型 JSON（从 velocity_model_builder 获取）
        source_frequency: 震源主频 (Hz)，范围 5-100 Hz
        receiver_offsets: 接收器炮检距列表 (m)
        time_length: 记录长度 (s)
        dt: 采样间隔 (s)

    Returns:
        JSON 格式的结果字符串，包含：
        - status: "success" 或 "error"
        - results: 地震记录数据
        - interpretation: 中文解释和摘要

    Example:
        >>> # 先构建速度模型
        >>> model_result = velocity_model_builder([2000, 3000, 4000], [500, 800, 1000])
        >>> model_data = json.loads(model_result)["results"]
        >>> # 执行正演
        >>> result = seismic_forward_1d(
        ...     velocity_model_json=json.dumps(model_data),
        ...     source_frequency=30.0
        ... )
        >>> print(json.loads(result)["status"])
        success
    """
    try:
        # 解析速度模型 JSON
        import numpy as np
        import sys

        print(f"\n[DEBUG] seismic_forward_1d called", file=sys.stderr, flush=True)
        print(f"[DEBUG] velocity_model_json type: {type(velocity_model_json)}", file=sys.stderr, flush=True)
        print(f"[DEBUG] velocity_model_json (first 200 chars): {str(velocity_model_json)[:200]}", file=sys.stderr, flush=True)

        # Parse JSON with enhanced error handling
        try:
            model_data = json.loads(velocity_model_json)
            print(f"[DEBUG] json.loads successful, type: {type(model_data)}", file=sys.stderr, flush=True)

            # Check if we got a string instead of a dict (double encoding)
            if isinstance(model_data, str):
                print(f"[WARN] Double-encoded JSON detected, parsing again", file=sys.stderr, flush=True)
                model_data = json.loads(model_data)

        except (json.JSONDecodeError, TypeError) as e:
            print(f"[ERROR] JSON parsing failed: {e}", file=sys.stderr, flush=True)
            raise ValueError(
                f"❌ JSON 解析失败: {e}\n"
                f"收到的数据类型: {type(velocity_model_json)}\n"
                f"数据前100字符: {str(velocity_model_json)[:100]}"
            )

        print(f"[DEBUG] Parsed model_data keys: {list(model_data.keys())}", file=sys.stderr, flush=True)

        # Validate required keys
        required_keys = ["velocities", "thicknesses", "depths", "num_layers"]
        missing_keys = [key for key in required_keys if key not in model_data]

        if missing_keys:
            print(f"[ERROR] Missing required keys: {missing_keys}", file=sys.stderr, flush=True)
            raise ValueError(
                f"❌ 速度模型格式错误！缺少必需字段: {missing_keys}\n"
                f"收到的字段: {list(model_data.keys())}\n\n"
                f"✅ 正确格式应包含: {required_keys}\n"
                f"✅ 请直接传递 velocity_model_builder 的 'results' 字段，不要修改格式"
            )

        # 从 JSON 重建 VelocityModel 对象
        velocity_model = VelocityModel(
            velocities=np.array(model_data["velocities"]),
            thicknesses=np.array(model_data["thicknesses"]),
            depths=np.array(model_data["depths"]),
            num_layers=model_data["num_layers"],
        )

        # 默认炮检距
        if receiver_offsets is None:
            receiver_offsets = [0, 500, 1000, 1500, 2000]

        # 参数验证
        is_valid, error_msg = validate_forward_parameters(
            source_frequency, dt, time_length
        )
        if not is_valid:
            raise ValueError(error_msg)

        # 执行正演
        seismogram = _seismic_forward_1d(
            velocity_model=velocity_model,
            source_frequency=source_frequency,
            receiver_offsets=receiver_offsets,
            time_length=time_length,
            dt=dt,
        )

        # 生成解释文本
        interpretation = (
            f"✅ 成功生成合成地震记录\n\n"
            f"记录参数：\n"
            f"  - 接收器数量: {seismogram.n_receivers}\n"
            f"  - 时间采样点: {seismogram.n_samples}\n"
            f"  - 记录长度: {seismogram.duration:.3f} s\n"
            f"  - 采样间隔: {seismogram.dt:.4f} s\n"
            f"  - 震源主频: {seismogram.source_frequency:.1f} Hz\n\n"
        )

        interpretation += "炮检距范围：\n"
        interpretation += f"  - 最小: {seismogram.offsets[0]:.0f} m\n"
        interpretation += f"  - 最大: {seismogram.offsets[-1]:.0f} m\n"
        interpretation += f"  - 步长: {seismogram.offsets[1] - seismogram.offsets[0]:.0f} m\n\n"

        interpretation += f"速度模型：{velocity_model.num_layers} 层\n"
        interpretation += f"  - 速度范围: {velocity_model.velocity_range[0]:.0f} - {velocity_model.velocity_range[1]:.0f} m/s\n"
        interpretation += f"  - 总深度: {velocity_model.total_depth:.0f} m\n\n"

        interpretation += "质量检查：\n"
        # Nyquist 准则
        nyquist_freq = 1 / (2 * dt)
        if source_frequency < nyquist_freq:
            interpretation += f"  ✓ 满足 Nyquist 准则 (f={source_frequency:.1f} Hz < f_nyquist={nyquist_freq:.1f} Hz)\n"
        else:
            interpretation += f"  ⚠️ 不满足 Nyquist 准则！\n"

        # 检查振幅范围
        max_amplitude = np.max(np.abs(seismogram.traces))
        interpretation += f"  - 最大振幅: {max_amplitude:.4f}\n"

        # 返回统一格式
        return json.dumps(
            {
                "status": "success",
                "results": {
                    **seismogram.to_dict(),
                    "traces_shape": list(seismogram.traces.shape),
                    "max_amplitude": float(max_amplitude),
                },
                "interpretation": interpretation,
            },
            ensure_ascii=False,
            indent=2,
        )

    except json.JSONDecodeError as e:
        return json.dumps(
            {
                "status": "error",
                "error": f"无效的 JSON 格式: {str(e)}",
                "error_type": "JSONError",
                "interpretation": "❌ 速度模型 JSON 解析失败，请确保从 velocity_model_builder 获取正确的结果",
            },
            ensure_ascii=False,
            indent=2,
        )
    except ValueError as e:
        return json.dumps(
            {
                "status": "error",
                "error": str(e),
                "error_type": "ValidationError",
                "interpretation": f"❌ 参数验证失败：{str(e)}",
            },
            ensure_ascii=False,
            indent=2,
        )
    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "error": str(e),
                "error_type": "UnknownError",
                "interpretation": f"❌ 正演计算失败：{str(e)}",
            },
            ensure_ascii=False,
            indent=2,
        )


# ============================================================================
# StructuredTool Wrappers
# ============================================================================


VELOCITY_MODEL_BUILDER_TOOL = StructuredTool.from_function(
    func=velocity_model_builder,
    name="velocity_model_builder",
    description=(
        "构建层状速度模型，用于地震正演计算。"
        "支持常速层和线性变速模型。"
        "适用于：正演建模、速度分析、合成数据生成、教学演示。"
    ),
    args_schema=VelocityModelBuilderInput,
    strict=True,  # OpenAI strict mode（确保参数严格匹配schema）
)

SEISMIC_FORWARD_1D_TOOL = StructuredTool.from_function(
    func=seismic_forward_1d,
    name="seismic_forward_1d",
    description="""一维地震正演工具 - 从速度模型生成简单的合成地震记录

⚠️ **这是简化的一维正演工具，用于教学和测试，不适用于复杂地质模型研究！**

**何时使用此工具**（教学和测试场景）：
• 需要为 NMO 校正生成测试数据
• 教学演示地震波传播基础概念
• 验证速度模型是否合理（快速检查）
• 依赖 velocity_model_builder 构建的速度模型

**典型用户查询**：
• "用我的速度模型生成合成记录" ✅ 使用此工具
• "从速度模型生成测试数据" ✅ 使用此工具
• "检查速度模型的地震响应" ✅ 使用此工具

**不要用于**（使用 seismic_forward_modeling）：
• "地震波形正演模拟" ❌ 应使用 seismic_forward_modeling
• "计算反射波时距曲线" ❌ 应使用 seismic_forward_modeling
• "生成合成地震记录"（用于研究） ❌ 应使用 seismic_forward_modeling
• "使用30Hz雷克子波进行正演" ❌ 应使用 seismic_forward_modeling
• "三层速度模型正演" ❌ 应使用 seismic_forward_modeling
• "模拟层状介质"（用于研究） ❌ 应使用 seismic_forward_modeling

**工作流**: velocity_model_builder → seismic_forward_1d → apply_nmo_correction

**核心特性**：
- 依赖工具: 必须先调用 velocity_model_builder
- 简化算法: 基本的射线理论 + 双曲线时距
- 输出格式: JSON 格式的合成记录数据""",
    args_schema=SeismicForward1DInput,
    strict=True,
)


# ============================================================================
# 工具列表（用于批量导入）
# ============================================================================

SEISMIC_FORWARD_TOOLS = [
    VELOCITY_MODEL_BUILDER_TOOL,
    SEISMIC_FORWARD_1D_TOOL,
    # 未来添加：seismic_waveform_qc
]

__all__ = [
    "velocity_model_builder",
    "VELOCITY_MODEL_BUILDER_TOOL",
    "seismic_forward_1d",
    "SEISMIC_FORWARD_1D_TOOL",
    "SEISMIC_FORWARD_TOOLS",
]
