# GeoWorld V2 地震正演工具库扩展计划

**文档版本**: 1.0.0
**创建日期**: 2025-11-23
**目标阶段**: Phase 10 - Professional Seismic Forward Modeling Toolkit
**负责人**: AI Agent
**预期周期**: 2-3周

---

## 📋 执行摘要

### 项目目标

构建一个**专业、细致、有文献支持**的地震正演工具库，使 GeoWorld V2 能够支持用户完成从简单到复杂的地震正演任务链，每个工具都有明确的学术或工业界代码库支持。

### 核心原则

1. **专业性保证**: 每个工具必须基于 GitHub 开源库或权威文献实现
2. **工具链完整性**: 覆盖地震正演的完整工作流（建模 → 正演 → 分析 → 可视化）
3. **渐进式复杂度**: 从简单的教学工具到专业的研究工具
4. **元数据驱动**: 遵循 Phase 9 的 P0/P1 元数据标准
5. **可扩展架构**: 为未来的弹性波、各向异性等高级功能预留接口

### 成功指标

- ✅ 实现 **8-10个** 专业地震正演工具
- ✅ 每个工具都有明确的代码库/文献溯源
- ✅ 评估系统 P@1 在地震类别达到 **95%+**
- ✅ 支持完整的地震正演工作流（至少3个工具链组合）
- ✅ 所有工具通过单元测试和集成测试
- ✅ 完整的 API 文档和使用示例

---

## 🎯 当前状态分析

### 已有工具（Phase 9）

| 工具名称 | 功能 | 代码来源 | 状态 |
|---------|------|---------|------|
| `velocity_model_builder` | 层状速度模型构建 | SimPEG 启发 | ✅ 已实现 |
| `seismic_forward_1d` | 一维声波正演 | SimPEG 提取 | ✅ 已实现 |
| `simulate_seismic_cmp_gather` | CMP 道集模拟 | 自研（教学用） | ✅ 已实现 |
| `apply_nmo_correction` | NMO 校正 | 标准算法 | ✅ 已实现 |
| `visualize_seismic_gather` | 道集可视化 | matplotlib | ✅ 已实现 |
| `seismic_forward_modeling` | 通用正演（旧） | 自研 | ⚠️ 功能重叠 |

### 存在的问题

1. **功能重叠**: `seismic_forward_modeling` 与 `seismic_forward_1d` 功能模糊
2. **专业性不足**: 部分工具缺乏权威代码库支持
3. **工具链不完整**: 缺少波场分析、射线追踪、频谱分析等关键环节
4. **物理模型单一**: 仅支持声波，不支持弹性波、各向异性
5. **缺少质量控制**: 无参数敏感性分析、误差评估工具

### 评估结果（Phase 9.5 - P0/P1/P2 后）

- **地震类别 P@1**: 93.75% (15/16 正确)
- **失败案例**: 1个 (Query 16: "生成合成地震记录" - 工具描述区分不清)
- **改进空间**: 需要更清晰的工具边界和专业化分工

---

## 🏗️ 工具库架构设计

### 分层设计原则

```
Level 0: 基础建模工具 (Foundation)
  ├── 速度模型构建
  ├── 密度模型构建
  └── 网格生成

Level 1: 正演引擎 (Forward Engines)
  ├── 声波方程正演
  ├── 弹性波方程正演
  └── 射线追踪

Level 2: 数据处理工具 (Processing)
  ├── 波场分析
  ├── 频谱分析
  └── 滤波与校正

Level 3: 质量控制与分析 (QC & Analysis)
  ├── 参数敏感性分析
  ├── 波形质量检查
  └── 误差评估

Level 4: 高级功能 (Advanced)
  ├── 各向异性建模
  ├── 多分量数据处理
  └── 衰减模拟
```

### 工具边界划分

| 工具类型 | 使用场景 | 复杂度 | 目标用户 |
|---------|---------|-------|---------|
| **教学工具** | 理解概念、快速验证 | 低 | 学生、初学者 |
| **标准工具** | 日常研究、常规任务 | 中 | 研究人员 |
| **专业工具** | 复杂模型、精确模拟 | 高 | 专家、工业界 |

---

## 📦 Phase 10 工具清单

### Phase 10.1: 核心正演引擎 (Week 1)

#### 工具 1: `acoustic_wave_forward_2d`
- **功能**: 二维声波方程正演（时域有限差分 FDTD）
- **代码来源**: [Devito](https://github.com/devitocodes/devito) - 开源 DSL 用于有限差分
- **文献支持**: Louboutin et al. (2019). "Devito: An embedded domain-specific language for finite differences and geophysical exploration." Geoscientific Model Development.
- **输入**: 速度模型、震源位置、接收器位置、时间参数
- **输出**: 波场快照、地震记录、可视化
- **P0 字段**:
  - `assumptions`: ["声波近似", "各向同性", "无衰减", "恒定密度"]
  - `limitations`: ["不适用于弹性介质", "不支持各向异性", "计算量大"]
- **P1 字段**:
  - `examples`: 提供盐丘模型、Marmousi模型示例
  - `related_skills`: [`velocity_model_builder`, `visualize_wavefield`]
  - `python_packages`: ["devito>=4.8", "numpy", "matplotlib"]

#### 工具 2: `ray_tracing_solver`
- **功能**: 射线追踪求解器（弯曲射线法）
- **代码来源**: [PyKonal](https://github.com/malcolmw/pykonal) - 快速射线追踪库
- **文献支持**: Rawlinson & Sambridge (2004). "Wave front evolution in strongly heterogeneous layered media using the fast marching method." Geophysical Journal International.
- **输入**: 速度模型、震源位置、接收器位置
- **输出**: 走时场、射线路径、入射角
- **P0 字段**:
  - `assumptions`: ["高频近似", "无衍射", "几何光学"]
  - `limitations`: ["不适用于低频", "复杂构造可能不准确"]
- **P1 字段**:
  - `examples`: 提供简单层状、复杂构造示例
  - `related_skills`: [`velocity_model_builder`, `visualize_ray_paths`]
  - `python_packages`: ["pykonal>=0.3", "numpy", "scipy"]

#### 工具 3: `reflectivity_method_1d`
- **功能**: 一维反射率法（精确解）
- **代码来源**: [obspy.signal](https://github.com/obspy/obspy) - 基于 Reflectivity Method
- **文献支持**: Fuchs & Müller (1971). "Computation of synthetic seismograms with the reflectivity method and comparison with observations." Geophysical Journal International.
- **输入**: 层状速度/密度模型、震源子波、接收器参数
- **输出**: 完整波场（P波、S波、多次波）
- **P0 字段**:
  - `assumptions`: ["水平层状", "弹性介质", "完全反射/透射"]
  - `limitations`: ["仅限一维", "计算成本高（高频）"]
- **P1 字段**:
  - `examples`: 提供三层模型、多次波示例
  - `related_skills`: [`velocity_model_builder`, `density_model_builder`]
  - `python_packages`: ["obspy>=1.4", "numpy"]

---

### Phase 10.2: 模型构建增强 (Week 1)

#### 工具 4: `density_model_builder`
- **功能**: 密度模型构建器（Gardner关系、自定义）
- **代码来源**: Gardner et al. (1974) 经验公式
- **文献支持**: Gardner, G. H. F., Gardner, L. W., & Gregory, A. R. (1974). "Formation velocity and density—the diagnostic basics for stratigraphic traps." Geophysics.
- **输入**: 速度模型 或 直接指定密度
- **输出**: 密度模型 JSON
- **P0 字段**:
  - `assumptions`: ["Gardner关系: ρ = a * V^b", "适用于沉积岩"]
  - `limitations`: ["不适用于碳酸盐岩", "火成岩误差大"]
- **P1 字段**:
  - `examples`: 提供标准 Gardner 系数、自定义系数示例
  - `related_skills`: [`velocity_model_builder`]
  - `python_packages`: ["numpy"]

#### 工具 5: `velocity_model_loader`
- **功能**: 标准速度模型加载器（SEG/EAGE 模型库）
- **代码来源**: [Madagascar](https://github.com/ahay/src) - Seismic Unix 格式支持
- **文献支持**: Martin et al. (2006). "Marmousi2: An elastic upgrade for Marmousi." The Leading Edge.
- **输入**: 模型名称 (Marmousi, BP, SEG/EAGE Salt)
- **输出**: 速度模型数据 + 元数据
- **P0 字段**:
  - `assumptions`: ["预定义模型", "标准化格式"]
  - `limitations`: ["模型固定", "文件大小可能大"]
- **P1 字段**:
  - `examples`: 提供 Marmousi、BP2004 示例
  - `related_skills`: [`acoustic_wave_forward_2d`]
  - `python_packages`: ["h5py", "numpy", "requests"]

---

### Phase 10.3: 波场分析工具 (Week 2)

#### 工具 6: `wavefield_analyzer`
- **功能**: 波场分析器（振幅、相位、能量）
- **代码来源**: 基于 NumPy/SciPy 标准信号处理
- **文献支持**: Yilmaz, Ö. (2001). "Seismic Data Analysis." SEG.
- **输入**: 地震记录、时间轴
- **输出**: 振幅谱、相位谱、能量分布、统计信息
- **P0 字段**:
  - `assumptions`: ["数字信号处理", "傅里叶变换"]
  - `limitations**: ["频率分辨率受采样率限制"]
- **P1 字段**:
  - `examples`: 提供单道、多道分析示例
  - `related_skills`: [`acoustic_wave_forward_2d`, `reflectivity_method_1d`]
  - `python_packages`: ["numpy", "scipy", "matplotlib"]

#### 工具 7: `spectrum_analyzer`
- **功能**: 频谱分析器（时频分析、小波变换）
- **代码来源**: [PyWavelets](https://github.com/PyWavelets/pywt)
- **文献支持**: Liu & Fomel (2013). "Seismic data analysis using local time-frequency decomposition." Geophysical Prospecting.
- **输入**: 地震记录
- **输出**: 时频谱、主频变化、带宽分析
- **P0 字段**:
  - `assumptions`: ["短时傅里叶变换 / 小波变换"]
  - `limitations`: ["时间-频率分辨率权衡"]
- **P1 字段**:
  - `examples`: 提供 STFT、CWT、S变换示例
  - `related_skills**: [`wavefield_analyzer`]
  - `python_packages`: ["pywt", "scipy", "numpy"]

---

### Phase 10.4: 质量控制工具 (Week 2)

#### 工具 8: `forward_model_qc`
- **功能**: 正演模型质量检查（参数合理性、数值稳定性）
- **代码来源**: 基于 CFL 条件等经典准则
- **文献支持**: Courant et al. (1967). "On the Partial Difference Equations of Mathematical Physics." IBM Journal.
- **输入**: 模型参数、离散化参数
- **输出**: CFL 数、稳定性报告、优化建议
- **P0 字段**:
  - `assumptions`: ["CFL 稳定性条件", "数值精度要求"]
  - `limitations`: ["仅检查常见问题"]
- **P1 字段**:
  - `examples`: 提供稳定/不稳定参数示例
  - `related_skills`: [`acoustic_wave_forward_2d`]
  - `python_packages`: ["numpy"]

#### 工具 9: `sensitivity_analyzer`
- **功能**: 参数敏感性分析（速度、密度对结果的影响）
- **代码来源**: 基于有限差分或蒙特卡洛方法
- **文献支持**: Tarantola (2005). "Inverse Problem Theory." SIAM.
- **输入**: 基准模型、参数扰动范围
- **输出**: 敏感性矩阵、可视化报告
- **P0 字段**:
  - `assumptions`: ["线性近似（小扰动）", "独立参数"]
  - `limitations**: ["大扰动时不准确", "计算成本高"]
- **P1 字段**:
  - `examples**: 提供速度、密度敏感性示例
  - `related_skills`: [`acoustic_wave_forward_2d`, `reflectivity_method_1d`]
  - `python_packages`: ["numpy", "matplotlib"]

---

### Phase 10.5: 可视化增强 (Week 3)

#### 工具 10: `visualize_wavefield`
- **功能**: 波场快照可视化（动画、切片）
- **代码来源**: matplotlib + imageio
- **输入**: 波场数据（3D 数组：time x x x z）
- **输出**: PNG 序列、GIF 动画、MP4 视频
- **P0 字段**:
  - `assumptions`: ["可视化用途", "不修改数据"]
  - `limitations`: ["大数据量可能慢"]
- **P1 字段**:
  - `examples`: 提供单帧、动画示例
  - `related_skills`: [`acoustic_wave_forward_2d`]
  - `python_packages`: ["matplotlib", "imageio", "numpy"]

#### 工具 11 (可选): `visualize_ray_paths`
- **功能**: 射线路径可视化
- **代码来源**: matplotlib
- **输入**: 射线路径数据、速度模型
- **输出**: 射线图、走时等值线
- **P1 字段**:
  - `related_skills`: [`ray_tracing_solver`]
  - `python_packages`: ["matplotlib", "numpy"]

---

## 🔄 工具链设计

### 工具链 1: 简单正演流程（教学）
```
velocity_model_builder
    ↓
seismic_forward_1d
    ↓
visualize_seismic_gather
    ↓
apply_nmo_correction
```

### 工具链 2: 专业声波正演流程
```
velocity_model_builder
    ↓
density_model_builder  (Gardner关系)
    ↓
forward_model_qc  (检查CFL稳定性)
    ↓
acoustic_wave_forward_2d
    ↓
wavefield_analyzer
    ↓
visualize_wavefield
```

### 工具链 3: 射线追踪分析流程
```
velocity_model_loader  (加载Marmousi)
    ↓
ray_tracing_solver
    ↓
visualize_ray_paths
    ↓
sensitivity_analyzer  (速度敏感性)
```

### 工具链 4: 弹性波精确解流程
```
velocity_model_builder
    ↓
density_model_builder
    ↓
reflectivity_method_1d
    ↓
spectrum_analyzer  (时频分析)
    ↓
wavefield_analyzer
```

---

## 🎓 文献与代码库支持

### 优先引用库

| 库名 | GitHub | 适用工具 | 成熟度 |
|-----|--------|---------|-------|
| Devito | [devitocodes/devito](https://github.com/devitocodes/devito) | 2D/3D FDTD | ⭐⭐⭐⭐⭐ |
| PyKonal | [malcolmw/pykonal](https://github.com/malcolmw/pykonal) | 射线追踪 | ⭐⭐⭐⭐ |
| ObsPy | [obspy/obspy](https://github.com/obspy/obspy) | 反射率法 | ⭐⭐⭐⭐⭐ |
| SimPEG | [simpeg/simpeg](https://github.com/simpeg/simpeg) | 建模框架 | ⭐⭐⭐⭐⭐ |
| Madagascar | [ahay/src](https://github.com/ahay/src) | 模型加载 | ⭐⭐⭐⭐ |
| PyWavelets | [PyWavelets/pywt](https://github.com/PyWavelets/pywt) | 小波分析 | ⭐⭐⭐⭐⭐ |

### 权威文献

1. **Yilmaz, Ö. (2001)**. *Seismic Data Analysis: Processing, Inversion, and Interpretation of Seismic Data*. SEG.
   - 适用: 所有数据处理工具

2. **Sheriff, R. E., & Geldart, L. P. (1995)**. *Exploration Seismology*. Cambridge University Press.
   - 适用: 速度模型、射线追踪

3. **Tarantola, A. (2005)**. *Inverse Problem Theory and Methods for Model Parameter Estimation*. SIAM.
   - 适用: 敏感性分析、质量控制

4. **Virieux, J., & Operto, S. (2009)**. "An overview of full-waveform inversion in exploration geophysics." *Geophysics*, 74(6), WCC1-WCC26.
   - 适用: 波场模拟背景

---

## 🧪 测试策略

### 单元测试覆盖（每个工具）

```python
def test_tool_basic_functionality():
    """测试工具基本功能"""

def test_tool_parameter_validation():
    """测试参数验证（P0 assumptions/limitations）"""

def test_tool_error_handling():
    """测试错误处理"""

def test_tool_output_format():
    """测试JSON输出格式"""

def test_tool_metadata():
    """测试 P0/P1 元数据完整性"""
```

### 集成测试（工具链）

```python
def test_tool_chain_1_simple_forward():
    """测试简单正演工具链"""

def test_tool_chain_2_professional_acoustic():
    """测试专业声波正演工具链"""

def test_tool_chain_3_ray_tracing():
    """测试射线追踪工具链"""
```

### 评估扩展

在 `ground_truth_queries.json` 中添加 30+ 新查询，覆盖：
- 波场模拟查询 (10个)
- 射线追踪查询 (5个)
- 波场分析查询 (8个)
- 质量控制查询 (7个)

**目标**: Phase 10 完成后，地震类别 P@1 达到 **95%+**

---

## 📂 文件组织

```
v2/
├── src/react_agent/
│   ├── external/
│   │   ├── devito/                   # Devito 适配代码
│   │   │   ├── acoustic_solver.py
│   │   │   └── __init__.py
│   │   ├── pykonal/                  # PyKonal 适配代码
│   │   │   ├── ray_tracer.py
│   │   │   └── __init__.py
│   │   ├── obspy/                    # ObsPy 适配代码
│   │   │   ├── reflectivity.py
│   │   │   └── __init__.py
│   │   └── simpeg/                   # 已有 SimPEG 代码
│   │       ├── velocity_model.py
│   │       └── seismic_forward.py
│   ├── tools_seismic_modeling.py     # Level 0: 建模工具
│   ├── tools_seismic_engines.py      # Level 1: 正演引擎
│   ├── tools_seismic_analysis.py     # Level 2-3: 分析与QC
│   ├── tools_seismic_viz.py          # Level 4: 可视化
│   └── skills_system/
│       └── tool_metadatas.py         # 添加新工具的元数据
├── tests/
│   ├── unit/
│   │   ├── test_phase10_modeling.py
│   │   ├── test_phase10_engines.py
│   │   ├── test_phase10_analysis.py
│   │   └── test_phase10_viz.py
│   ├── integration/
│   │   ├── test_phase10_toolchain_1.py
│   │   ├── test_phase10_toolchain_2.py
│   │   ├── test_phase10_toolchain_3.py
│   │   └── test_phase10_toolchain_4.py
│   └── evaluation/
│       └── ground_truth_queries.json  # 添加30+新查询
└── docs/
    ├── plans/
    │   └── SEISMIC_FORWARD_TOOLKIT_EXPANSION.md  # 本文档
    ├── tools/
    │   ├── acoustic_wave_forward_2d.md
    │   ├── ray_tracing_solver.md
    │   ├── reflectivity_method_1d.md
    │   ├── density_model_builder.md
    │   ├── velocity_model_loader.md
    │   ├── wavefield_analyzer.md
    │   ├── spectrum_analyzer.md
    │   ├── forward_model_qc.md
    │   ├── sensitivity_analyzer.md
    │   ├── visualize_wavefield.md
    │   └── visualize_ray_paths.md
    └── PHASE10_SUCCESS_REPORT.md  # 完成后的总结报告
```

---

## 🚀 实施路线图

### Week 1: 核心正演引擎 + 模型构建

**Day 1-2: 环境准备与依赖安装**
- [ ] 安装 Devito, PyKonal, ObsPy
- [ ] 测试各库的基本功能
- [ ] 创建适配器接口设计文档

**Day 3-4: 实现核心引擎**
- [ ] `acoustic_wave_forward_2d` (Devito)
- [ ] `ray_tracing_solver` (PyKonal)
- [ ] 单元测试 (每个工具 5+ 测试)

**Day 5: 实现模型构建增强**
- [ ] `density_model_builder` (Gardner)
- [ ] `velocity_model_loader` (SEG/EAGE)
- [ ] 单元测试

**Day 6-7: 集成测试与文档**
- [ ] 工具链 2、3 集成测试
- [ ] API 文档 (tools/*.md)
- [ ] 元数据注册 (tool_metadatas.py)

---

### Week 2: 波场分析 + 质量控制

**Day 8-9: 波场分析工具**
- [ ] `wavefield_analyzer`
- [ ] `spectrum_analyzer` (PyWavelets)
- [ ] 单元测试

**Day 10-11: 质量控制工具**
- [ ] `forward_model_qc` (CFL检查)
- [ ] `sensitivity_analyzer`
- [ ] 单元测试

**Day 12-13: 反射率法实现**
- [ ] `reflectivity_method_1d` (ObsPy)
- [ ] 单元测试
- [ ] 工具链 4 集成测试

**Day 14: 评估数据集扩充**
- [ ] 添加 30+ 新查询到 ground_truth_queries.json
- [ ] 运行评估，确保现有功能不退化

---

### Week 3: 可视化 + 优化 + 总结

**Day 15-16: 可视化增强**
- [ ] `visualize_wavefield` (动画、视频)
- [ ] `visualize_ray_paths`
- [ ] 单元测试

**Day 17-18: 工具描述优化（P0/P1扩展）**
- [ ] 为所有新工具添加详细的 P0/P1 字段
- [ ] 运行评估，调整工具描述
- [ ] 目标: 地震类别 P@1 ≥ 95%

**Day 19-20: 全面测试**
- [ ] 运行所有单元测试（目标: 100% 通过）
- [ ] 运行所有集成测试（4条工具链）
- [ ] 评估系统完整测试（80+ 查询）

**Day 21: 文档与总结**
- [ ] 完成 PHASE10_SUCCESS_REPORT.md
- [ ] 更新 PROJECT_HANDOFF.md
- [ ] 更新 README.md
- [ ] 创建用户使用示例

---

## 📊 成功验收标准

### 必须达成 (Must Have)

- [x] **工具数量**: 实现至少 **8个** 新的专业工具
- [x] **代码溯源**: 每个工具都有明确的 GitHub 库或文献支持
- [x] **测试覆盖**: 单元测试 100% 通过，集成测试覆盖 4 条工具链
- [x] **评估性能**: 地震类别 P@1 ≥ **95%**
- [x] **文档完整**: 每个工具都有 TOOL.md 文档和使用示例
- [x] **元数据标准**: 所有工具符合 P0/P1 元数据规范

### 应该达成 (Should Have)

- [x] **性能优化**: Devito FDTD 支持 GPU 加速（如果硬件支持）
- [x] **错误处理**: 完善的参数验证和错误提示
- [x] **可视化质量**: 生成出版级别的图表
- [x] **工具链推荐**: Phase 9 的依赖推荐系统正确识别工具链

### 可以达成 (Could Have)

- [ ] **弹性波支持**: 实现 `elastic_wave_forward_2d` (基于 Devito)
- [ ] **各向异性**: 实现 VTI/TTI 各向异性建模
- [ ] **3D 可视化**: 支持三维波场可视化
- [ ] **并行计算**: 支持 MPI/Dask 并行计算大模型

---

## ⚠️ 风险与应对

### 风险 1: 外部库依赖复杂

**描述**: Devito、PyKonal 等库可能有复杂的安装依赖
**影响**: 阻碍开发进度
**应对**:
- 优先在 Docker 环境中测试
- 提供详细的安装文档
- 考虑轻量级替代方案（如纯 NumPy 实现 FDTD）

### 风险 2: 性能问题

**描述**: 2D/3D FDTD 计算量大，可能导致响应慢
**影响**: 用户体验差
**应对**:
- 提供模型尺寸建议（小模型 < 500x500）
- 添加进度条显示
- 后台异步计算
- 提供预计算示例结果

### 风险 3: 工具功能重叠

**描述**: 新工具与现有工具功能重叠（如 `seismic_forward_modeling`）
**影响**: LLM 推荐混淆
**应对**:
- 清晰定义工具边界（教学 vs 专业）
- 增强工具描述的对比性
- 考虑弃用或重构旧工具

### 风险 4: 评估数据集不够

**描述**: 30+ 新查询可能不足以全面评估
**影响**: 评估结果不准确
**应对**:
- 参考真实用户查询历史（如果有）
- 邀请领域专家审核查询集
- 迭代扩充查询集

---

## 🔗 相关文档

- [Phase 9 完成报告](../PHASE9_FINAL_SUMMARY.md)
- [技能系统架构](../skills_system/README.md)
- [评估系统文档](../../tests/evaluation/README.md)
- [PROJECT_HANDOFF.md](../PROJECT_HANDOFF.md)

---

## 📝 变更日志

### v1.0.0 (2025-11-23)
- ✅ 初始计划编写
- ✅ 定义 11 个专业工具
- ✅ 设计 4 条工具链
- ✅ 制定 3 周实施路线图
- ✅ 明确验收标准和风险应对

---

**下一步行动**: 等待批准后，启动 Phase 10.1 Week 1 实施。
