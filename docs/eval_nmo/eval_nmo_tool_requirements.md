# NMO Evaluation 所需工具库内容

## 工具设计原则

基于 **NMO 校正任务**，我们需要设计能够：
1. 生成模拟地震数据
2. 执行 NMO 校正计算
3. 可视化结果对比
4. 分析校正质量

---

## 工具清单

### Tool 1: 地震道集模拟工具

**工具名称**: `simulate_seismic_cmp_gather`

**功能描述**:
生成模拟的共中心点（CMP）地震道集，用于测试和教学。

**输入参数**:
```python
class SeismicCMPSimulationInput(BaseModel):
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
```

**输出内容**:
```json
{
  "status": "success",
  "data": {
    "seismic_data": "ndarray shape (n_traces, n_samples)",
    "time_axis": "array of time values (s)",
    "offset_array": "array of offset values (m)",
    "metadata": {
      "n_traces": 21,
      "n_samples": 500,
      "sample_rate_ms": 4,
      "velocity_model": [2000, 2500, 3000],
      "reflector_depths": [500, 1000, 1500]
    }
  },
  "visualization": "path/to/cmp_gather_raw.png",
  "interpretation": "生成了 21 道 CMP 道集，包含 3 个反射同相轴..."
}
```

**实现要点**:
- 使用双曲线时距关系生成反射事件
- 应用雷克子波作为震源子波
- 添加随机噪声模拟实际数据
- 支持多层反射

---

### Tool 2: NMO 校正执行工具

**工具名称**: `apply_nmo_correction`

**功能描述**:
对地震道集执行 NMO（Normal Moveout）校正。

**输入参数**:
```python
class NMOCorrectionInput(BaseModel):
    data_source: str = Field(
        description="数据来源: 'simulated' (模拟数据) 或文件路径",
        default="simulated"
    )
    nmo_velocity: float = Field(
        description="NMO 速度 (m/s)",
        default=2500.0
    )
    stretch_mute_threshold: float = Field(
        description="拉伸切除阈值 (0-1)",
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
```

**输出内容**:
```json
{
  "status": "success",
  "correction_applied": true,
  "parameters": {
    "nmo_velocity": 2500,
    "stretch_threshold": 0.3,
    "interpolation": "linear"
  },
  "results": {
    "corrected_data": "ndarray shape",
    "stretch_factor_map": "拉伸因子分布",
    "muted_samples_percentage": 15.2,
    "residual_moveout_rms": 0.003
  },
  "quality_metrics": {
    "flatness_score": 0.92,
    "energy_preservation": 0.98,
    "frequency_preservation": 0.85
  },
  "visualization": "path/to/nmo_corrected_comparison.png",
  "interpretation": "NMO 校正成功执行，反射同相轴基本拉平..."
}
```

**实现要点**:
- 向量化的 NMO 时间计算
- 高效插值算法
- 拉伸因子计算和切除
- 质量指标自动评估

---

### Tool 3: 速度谱分析工具

**工具名称**: `velocity_spectrum_analysis`

**功能描述**:
通过相干性分析确定最佳 NMO 速度。

**输入参数**:
```python
class VelocityAnalysisInput(BaseModel):
    data_source: str = Field(
        description="数据来源",
        default="simulated"
    )
    velocity_scan_range: str = Field(
        description="速度扫描范围，格式: '起始,结束,间隔' (m/s)",
        default="1500,4000,50"
    )
    time_window: str = Field(
        description="分析时间窗，格式: '起始,结束' (s)",
        default="0.2,2.0"
    )
    coherence_method: str = Field(
        description="相干性计算方法: 'semblance' 或 'energy'",
        default="semblance"
    )
```

**输出内容**:
```json
{
  "status": "success",
  "analysis_type": "velocity_spectrum",
  "results": {
    "velocity_spectrum": "2D array (time, velocity)",
    "picked_velocities": {
      "time": [0.3, 0.6, 1.0, 1.5],
      "velocity": [2200, 2500, 2800, 3200],
      "confidence": [0.95, 0.92, 0.88, 0.85]
    },
    "vrms_function": "插值的 Vrms(t) 函数"
  },
  "recommendations": [
    "在 t=0.6s 处速度拾取置信度高",
    "浅层 (t<0.2s) 速度分辨率低，建议谨慎使用",
    "深层存在速度反转，需要结合测井数据验证"
  ],
  "visualization": "path/to/velocity_spectrum.png",
  "interpretation": "速度谱显示清晰的能量峰值..."
}
```

**实现要点**:
- Semblance 相干性计算
- 自动峰值拾取
- 置信度评估
- 速度合理性检查

---

### Tool 4: NMO 校正质量评估工具

**工具名称**: `evaluate_nmo_quality`

**功能描述**:
评估 NMO 校正的质量，识别潜在问题。

**输入参数**:
```python
class NMOQualityInput(BaseModel):
    original_data: str = Field(description="原始数据标识")
    corrected_data: str = Field(description="校正后数据标识")
    nmo_velocity: float = Field(description="使用的 NMO 速度")
    evaluation_metrics: str = Field(
        description="评估指标: 'flatness,energy,frequency,residual'",
        default="flatness,energy,residual"
    )
```

**输出内容**:
```json
{
  "status": "success",
  "overall_quality": "good",
  "quality_score": 0.87,
  "metrics": {
    "flatness_score": {
      "value": 0.92,
      "interpretation": "同相轴较平，残余时差小"
    },
    "energy_preservation": {
      "value": 0.95,
      "interpretation": "能量保持良好，无明显损失"
    },
    "frequency_content": {
      "original_centroid": 32.5,
      "corrected_centroid": 31.8,
      "frequency_shift": -0.7,
      "interpretation": "频率内容保持稳定"
    },
    "residual_moveout": {
      "rms_value": 0.004,
      "max_value": 0.012,
      "interpretation": "残余时差在可接受范围"
    }
  },
  "identified_issues": [
    {
      "issue_type": "stretch_distortion",
      "severity": "moderate",
      "location": "shallow (t<0.3s), far offset (x>1500m)",
      "recommendation": "考虑应用更严格的拉伸切除"
    }
  ],
  "visualization": "path/to/quality_assessment.png",
  "interpretation": "整体校正质量良好..."
}
```

**实现要点**:
- 多维度质量指标
- 自动问题检测
- 视觉化质量报告
- 改进建议生成

---

### Tool 5: 地震数据可视化工具

**工具名称**: `visualize_seismic_gather`

**功能描述**:
专业的地震道集可视化，支持多种显示模式。

**输入参数**:
```python
class SeismicVisualizationInput(BaseModel):
    data_source: str = Field(description="数据标识")
    display_mode: str = Field(
        description="显示模式: 'wiggle' (波形), 'color' (彩色), 'both' (组合)",
        default="both"
    )
    gain_control: str = Field(
        description="增益控制: 'none', 'agc', 'trace'",
        default="agc"
    )
    colormap: str = Field(
        description="色标: 'seismic', 'gray', 'jet'",
        default="seismic"
    )
    annotation: bool = Field(
        description="是否添加标注（炮检距、时间等）",
        default=True
    )
```

**输出内容**:
```json
{
  "status": "success",
  "visualization_created": true,
  "figure_path": "path/to/seismic_display.png",
  "display_parameters": {
    "mode": "both",
    "gain": "agc",
    "colormap": "seismic"
  },
  "interpretation": "地震道集显示清晰的反射同相轴..."
}
```

---

## 工具之间的依赖关系

```
simulate_seismic_cmp_gather (生成数据)
    ↓
velocity_spectrum_analysis (分析速度)
    ↓
apply_nmo_correction (执行校正)
    ↓
evaluate_nmo_quality (质量评估)
    ↓
visualize_seismic_gather (可视化)
```

---

## 工具实现优先级

| 优先级 | 工具名称 | 原因 |
|--------|---------|------|
| P0 | simulate_seismic_cmp_gather | 提供测试数据基础 |
| P0 | apply_nmo_correction | 核心功能 |
| P0 | visualize_seismic_gather | 必须能看到结果 |
| P1 | evaluate_nmo_quality | 评估效果的关键 |
| P2 | velocity_spectrum_analysis | 高级功能，可后续添加 |

---

## 下一步：实现计划

1. ⏳ 在 `tools_extended.py` 中实现 P0 工具
2. ⏳ 测试每个工具的独立功能
3. ⏳ 集成到 ReAct agent 的工具列表
4. ⏳ 编写 end-to-end evaluation 脚本
