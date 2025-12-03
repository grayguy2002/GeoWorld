# acoustic_wave_forward_2d - 2D声波方程FDTD正演工具

**Phase 10 Week 1 Day 3-4**

## 概述

`acoustic_wave_forward_2d` 是基于Devito库的2D声波方程时域有限差分(FDTD)正演工具，提供专业级波场模拟能力。

- **工具类型**: 地震正演引擎 (Seismic Forward Modeling Engine)
- **计算方法**: 时域有限差分法 (Finite-Difference Time-Domain, FDTD)
- **依赖库**: Devito 4.8.0+, NumPy, SciPy
- **计算成本**: 高 (HIGH)
- **难度等级**: 4/5 (专业级)

---

## 核心功能

### 1. 物理模型

**声波方程**:
```
∂²p/∂t² = c²∇²p
```

其中:
- `p` = 压力场 (Pressure field)
- `c` = 速度场 (Velocity field)
- `∇²` = Laplacian算子 (2D: ∂²/∂x² + ∂²/∂z²)

### 2. 数值方法

- **时间离散**: 二阶中心差分
- **空间离散**: 二阶中心差分
- **边界条件**: 吸收边界（指数damping层）
- **震源**: Ricker小波 (Mexican hat function)
- **稳定性**: 自动CFL条件检查

**CFL稳定性条件**:
```
c_max * dt * √(1/dx² + 1/dz²) ≤ 1/√2 ≈ 0.707
```

### 3. 输出数据

- **波场快照** (`WavefieldSnapshot`): 2D压力场随时间演化
- **地震记录** (`SeismicRecord`): 接收器位置的时间序列
- **元数据**: 模拟参数、CFL稳定性、速度范围等

---

## 使用方法

### 基本调用

```python
from react_agent.tools_seismic_engines import acoustic_wave_forward_2d_tool
import numpy as np
import json

# 1. 准备速度模型
nx, nz = 100, 100
velocity = np.ones((nx, nz)) * 3000.0  # 3000 m/s 均匀模型
velocity_model = {
    'nx': nx,
    'nz': nz,
    'velocity': velocity.tolist()
}
velocity_json = json.dumps(velocity_model)

# 2. 调用工具
result = acoustic_wave_forward_2d_tool(
    velocity_model_json=velocity_json,
    source_x=50.0,          # 震源X位置 (网格索引)
    source_z=50.0,          # 震源Z位置 (网格索引)
    receiver_x_list=[20.0, 40.0, 60.0, 80.0],  # 接收器X位置列表
    receiver_z=50.0,        # 接收器Z位置
    time_range=(0.0, 0.5),  # 时间范围 (秒)
    dt=0.001,               # 时间步长 (秒)
    spacing_x=10.0,         # X方向网格间距 (米)
    spacing_z=10.0,         # Z方向网格间距 (米)
    source_frequency=20.0   # 震源频率 (Hz)
)

# 3. 解析结果
result_data = json.loads(result)
print(result_data['status'])          # 'success'
print(result_data['metadata'])        # 模拟元数据
print(result_data['seismogram_summary'])  # 地震记录摘要
print(result_data['wavefield_summary'])   # 波场快照摘要
print(result_data['interpretation'])  # 中文解释
```

### 参数说明

| 参数 | 类型 | 必选 | 默认值 | 说明 |
|------|------|------|--------|------|
| `velocity_model_json` | str | ✓ | - | 速度模型JSON字符串 (格式见下) |
| `source_x` | float | ✓ | - | 震源X坐标 (网格索引, ≥0) |
| `source_z` | float | ✓ | - | 震源Z坐标 (网格索引, ≥0) |
| `receiver_x_list` | List[float] | ✓ | - | 接收器X坐标列表 (至少1个) |
| `receiver_z` | float | ✓ | - | 接收器Z坐标 (所有接收器共享) |
| `time_range` | Tuple[float, float] | ✗ | (0.0, 1.0) | 时间范围 (t_start, t_end) 秒 |
| `dt` | float | ✗ | 0.001 | 时间步长 (秒, >0) |
| `spacing_x` | float | ✗ | 10.0 | X方向网格间距 (米, >0) |
| `spacing_z` | float | ✗ | 10.0 | Z方向网格间距 (米, >0) |
| `source_frequency` | float | ✗ | 15.0 | 震源主频 (Hz, 0-100) |
| `snapshot_interval` | int | ✗ | 20 | 波场快照间隔 (时间步数) |
| `boundary_damping` | int | ✗ | 40 | 边界damping层宽度 (网格点数) |

**速度模型JSON格式**:
```json
{
  "nx": 100,
  "nz": 100,
  "velocity": [[v00, v01, ...], [v10, v11, ...], ...]
}
```
- `nx`: X方向网格点数
- `nz`: Z方向网格点数
- `velocity`: 2D数组 (nx行 × nz列), 单位 m/s

### 返回值格式

**成功时** (`status == "success"`):
```json
{
  "status": "success",
  "metadata": {
    "nx": 100,
    "nz": 100,
    "dx": 10.0,
    "dz": 10.0,
    "dt": 0.001,
    "n_time_steps": 500,
    "source_position": [50.0, 50.0],
    "n_receivers": 4,
    "source_frequency": 20.0,
    "cfl_number": 0.4243,
    "cfl_stable": true,
    "velocity_range": [3000.0, 3000.0],
    "n_snapshots": 25
  },
  "seismogram_summary": {
    "n_receivers": 4,
    "n_time_samples": 500,
    "time_range": [0.0, 0.5]
  },
  "wavefield_summary": {
    "n_snapshots": 25,
    "snapshot_times": [0.0, 0.02, 0.04, ...]
  },
  "warnings": [],
  "interpretation": "✅ 2D声波FDTD正演完成\n..."
}
```

**失败时** (`status == "error"`):
```json
{
  "status": "error",
  "error": "错误描述",
  "error_type": "ValueError/CFLViolation/DependencyError/...",
  "interpretation": "❌ FDTD正演失败：...",
  // CFL违反时额外提供:
  "cfl_number": 1.25,
  "suggestions": ["Reduce dt to < 0.0008 s", "Increase grid spacing to > 12 m"]
}
```

---

## 使用场景

### ✅ 适用场景

1. **复杂2D地质模型波场模拟**
   - 速度模型可任意变化 (2D heterogeneous)
   - 精确波场传播模拟
   - 适用于研究复杂地质构造

2. **地震偏移成像算法验证**
   - 生成合成数据验证偏移算法
   - 波场快照可视化传播过程
   - 测试算法对复杂模型的响应

3. **波场传播机制研究**
   - 研究波的反射、透射、绕射
   - 分析波场能量分布
   - 教学演示波动现象

4. **合成地震记录生成**
   - 为反演研究提供正演数据
   - 生成多道地震记录
   - 可控震源和接收器配置

### ❌ 不适用场景

1. **3D模型** - 仅支持2D, 不支持3D
2. **弹性波** - 仅声波近似, 不支持P/S波分离
3. **超大模型** - >500x500网格点计算时间过长 (>2分钟)
4. **实时应用** - 需要秒到分钟级计算时间
5. **GPU加速** - 当前仅CPU实现 (Devito支持GPU但未启用)

---

## 性能特征

### 计算时间参考

| 模型尺寸 | 时间步数 | 接收器数 | 计算时间 | 备注 |
|---------|---------|---------|---------|------|
| 50x50 | 500 | 4 | ~2s | 小模型，快速测试 |
| 100x100 | 500 | 4 | ~5s | 教学演示推荐 |
| 200x200 | 500 | 10 | ~20s | 中等模型 |
| 300x300 | 1000 | 20 | ~80s | 大模型 |
| 500x500 | 1000 | 50 | >120s | 极限尺寸 (不推荐) |

测试环境: Intel i7-9750H, 6核12线程, WSL2

### 内存占用

- 100x100模型: ~50 MB
- 200x200模型: ~200 MB
- 500x500模型: ~1.2 GB (含快照)

### 性能优化建议

1. **模型尺寸**: 优先考虑 <200x200, 最大不超过 500x500
2. **时间步长**: 在CFL稳定条件下尽量增大 dt
3. **快照间隔**: 增大 `snapshot_interval` 减少内存占用
4. **接收器数量**: 对计算时间影响小, 可按需设置

---

## 错误处理

### 常见错误及解决方案

#### 1. CFL稳定性违反

**错误信息**:
```json
{
  "status": "error",
  "error_type": "CFLViolation",
  "cfl_number": 1.25,
  "suggestions": [
    "Reduce dt to < 0.0008 s",
    "Increase grid spacing to > 12.5 m"
  ]
}
```

**解决方案**:
- 减小时间步长 `dt`
- 增大网格间距 `spacing_x` 和 `spacing_z`
- 降低模型最大速度

#### 2. 负速度或零速度

**错误信息**:
```json
{
  "status": "error",
  "error_type": "ValueError",
  "error": "Velocity model contains non-positive values. All velocities must be > 0."
}
```

**解决方案**:
- 检查速度模型, 确保所有值 > 0
- 典型地层速度: 1500-6000 m/s

#### 3. Devito未安装

**错误信息**:
```json
{
  "status": "error",
  "error_type": "DependencyError",
  "error": "Devito not available. Please install: pip install devito"
}
```

**解决方案**:
```bash
# 方案1: pip安装 (推荐)
pip install devito>=4.8.0

# 方案2: Docker环境
docker-compose up devito
```

#### 4. JSON解析失败

**错误信息**:
```json
{
  "status": "error",
  "error_type": "JSONDecodeError",
  "error": "..."
}
```

**解决方案**:
- 确保 `velocity_model_json` 是有效JSON字符串
- 使用 `json.dumps()` 而非手动拼接字符串

---

## 示例代码

### 示例1: 均匀模型简单正演

```python
import numpy as np
import json
from react_agent.tools_seismic_engines import acoustic_wave_forward_2d_tool

# 构建均匀速度模型 (3000 m/s)
nx, nz = 100, 100
velocity = np.ones((nx, nz)) * 3000.0

velocity_model = {
    'nx': nx,
    'nz': nz,
    'velocity': velocity.tolist()
}

# 调用工具
result = acoustic_wave_forward_2d_tool(
    velocity_model_json=json.dumps(velocity_model),
    source_x=50.0,
    source_z=10.0,  # 震源在顶部
    receiver_x_list=[x for x in range(0, 100, 10)],  # 10个接收器
    receiver_z=10.0,
    time_range=(0.0, 0.3),
    dt=0.001,
    source_frequency=25.0
)

result_data = json.loads(result)
print(f"Status: {result_data['status']}")
print(f"Receivers: {result_data['metadata']['n_receivers']}")
print(f"Snapshots: {result_data['metadata']['n_snapshots']}")
```

### 示例2: 速度梯度模型

```python
import numpy as np
import json
from react_agent.tools_seismic_engines import acoustic_wave_forward_2d_tool

# 构建速度梯度模型 (随深度增加)
nx, nz = 150, 150
velocity = np.zeros((nx, nz))

for i in range(nx):
    for j in range(nz):
        # 速度从2000 m/s (表层) 到 4000 m/s (深层)
        velocity[i, j] = 2000.0 + (j / nz) * 2000.0

velocity_model = {
    'nx': nx,
    'nz': nz,
    'velocity': velocity.tolist()
}

# 调用工具
result = acoustic_wave_forward_2d_tool(
    velocity_model_json=json.dumps(velocity_model),
    source_x=75.0,
    source_z=20.0,
    receiver_x_list=[float(x) for x in range(10, 140, 5)],  # 27接收器
    receiver_z=20.0,
    time_range=(0.0, 0.5),
    dt=0.0008,  # 较小dt确保高速层稳定
    spacing_x=10.0,
    spacing_z=10.0,
    source_frequency=20.0
)

result_data = json.loads(result)
print(result_data['interpretation'])
print(f"Velocity range: {result_data['metadata']['velocity_range']}")
```

### 示例3: 边界条件测试

```python
# 测试震源在边界附近的情况
result = acoustic_wave_forward_2d_tool(
    velocity_model_json=json.dumps(velocity_model),
    source_x=5.0,   # 靠近左边界
    source_z=5.0,   # 靠近顶部边界
    receiver_x_list=[30.0, 60.0, 90.0],
    receiver_z=50.0,
    boundary_damping=50  # 增大damping层宽度
)
```

---

## 技术细节

### 1. Ricker小波震源

**数学表达式**:
```
w(t) = (1 - 2π²f²(t - t0)²) * exp(-π²f²(t - t0)²)
```

其中:
- `f`: 主频 (source_frequency)
- `t0`: 峰值时间 (默认 1.5/f)

**特性**:
- 零相位对称小波
- 主频控制分辨率
- 典型范围: 10-50 Hz (地震勘探), 50-100 Hz (工程地震)

### 2. 吸收边界条件

**实现方式**: 指数damping层

```python
damping_factor = exp(-((boundary_width - distance) / 10)^2)
pressure_field *= damping_factor
```

- 默认宽度: 40 网格点
- 抑制边界反射
- 边界处振幅指数衰减

### 3. 时间步进循环

伪代码:
```
for time_step in range(n_time_steps):
    1. 注入震源 (source injection)
    2. 应用波动方程 (wave equation stencil)
    3. 应用damping (boundary absorption)
    4. 记录接收器数据 (receiver sampling)
    5. 保存波场快照 (wavefield snapshot, 每 snapshot_interval 步)
```

### 4. Devito代码生成

- Devito自动生成优化的C代码
- 支持OpenMP并行 (CPU多核)
- 自动向量化 (SIMD)

---

## 测试与验证

### 单元测试

位置: `tests/unit_tests/test_phase10_engines.py`

包含测试:
1. ✅ `test_basic_uniform_model` - 基本功能测试 (均匀模型)
2. ✅ `test_parameter_validation_negative_velocity` - 负速度验证
3. ✅ `test_cfl_violation` - CFL违反检测
4. ✅ `test_json_output_format` - JSON格式验证
5. ✅ `test_performance_200x200_model` - 性能测试 (200x200模型<30s)
6. ✅ `test_edge_case_single_receiver` - 单接收器边界情况
7. ✅ `test_edge_case_varying_velocity` - 变速模型测试
8. ✅ `test_boundary_condition_source_at_edge` - 边界震源测试
9. ✅ `test_large_model_warning` - 大模型警告测试
10. ✅ `test_tool_metadata_exists` - 元数据存在性测试

运行测试:
```bash
pytest tests/unit_tests/test_phase10_engines.py -v
```

### 验证结果

- ✅ 所有测试通过 (10/10)
- ✅ CFL稳定性自动检查
- ✅ 负速度拒绝
- ✅ JSON格式正确
- ✅ 性能达标 (200x200 < 30s)

---

## 参考资料

### 学术文献

1. **Louboutin, M., et al. (2019)**
   "Devito (v3.1.0): An embedded domain-specific language for finite differences and geophysical exploration"
   *Geoscientific Model Development*, 12(3), 1165-1187.
   DOI: 10.5194/gmd-12-1165-2019

2. **Virieux, J. (1986)**
   "P-SV wave propagation in heterogeneous media: Velocity-stress finite-difference method"
   *Geophysics*, 51(4), 889-901.
   DOI: 10.1190/1.1442147

3. **Courant, R., Friedrichs, K., & Lewy, H. (1928)**
   "Über die partiellen Differenzengleichungen der mathematischen Physik"
   *Mathematische Annalen*, 100(1), 32-74.

### 在线资源

- Devito官网: https://www.devitoproject.org/
- Devito GitHub: https://github.com/devitocodes/devito
- Devito教程: https://www.devitoproject.org/tutorials.html

---

## 更新日志

### v1.0.0 (2025-11-25)

**Phase 10 Week 1 Day 3-4 首次发布**

- ✅ 核心FDTD求解器实现 (acoustic_solver.py)
- ✅ LangChain工具包装 (tools_seismic_engines.py)
- ✅ 完整单元测试 (10个测试全部通过)
- ✅ NumPy 2.0兼容性
- ✅ CFL稳定性自动检查
- ✅ 负速度验证
- ✅ 吸收边界条件
- ✅ 完整元数据 (tool_metadatas.py)
- ✅ 详细工具文档

**已知限制**:
- 仅2D (无3D)
- 仅声波 (无弹性波)
- CPU-only (无GPU加速)

**后续计划**:
- Week 1 Day 5-6: 实现 `ray_tracing_solver` (PyKonal)
- Week 2: 实现波场分析和QC工具
- Week 3: 可视化工具和评估

---

## 常见问题 (FAQ)

### Q1: 为什么选择Devito而非手写FDTD?

**A**: Devito提供:
- 自动代码生成和优化
- 符号微分自动推导差分格式
- OpenMP并行自动处理
- 代码简洁, 易于维护

手写FDTD需要大量手动优化工作, 而Devito自动完成这些。

### Q2: 能否支持3D模型?

**A**: 技术上可行, 但考虑到:
- 3D计算量 ~ (模型尺寸)³ (2D为平方)
- 200x200x200模型需要 >10分钟
- 内存占用 >5GB
- Phase 10计划不包含3D (用户要求)

建议使用2D剖面近似3D问题。

### Q3: 能否支持GPU加速?

**A**: Devito支持GPU, 但:
- 需要NVIDIA GPU和CUDA
- 环境配置复杂 (WSL2不原生支持)
- Phase 10计划不包含GPU (用户要求)

未来可作为可选扩展。

### Q4: 如何选择合适的dt和网格间距?

**A**: 遵循以下原则:
1. **CFL条件**: dt ≤ 0.7 * dx / (c_max * √2)
2. **波长采样**: dx ≤ λ_min / 5 = c_min / (5 * f_max)
3. **计算成本**: dt越小, 时间步数越多, 越慢

工具会自动检查CFL, 建议:
- dx = dz = 10 m (典型地震勘探)
- dt = 0.001 s (1 ms)
- 速度 < 5000 m/s时通常稳定

### Q5: 波场快照和地震记录的区别?

**A**:
- **波场快照** (Wavefield Snapshot): 整个2D空间在某一时刻的压力分布
  - 用于可视化波的传播
  - 数据量大 (nx × nz × n_snapshots)
  - 适合动画演示

- **地震记录** (Seismogram): 固定接收器位置的时间序列
  - 用于数据处理和反演
  - 数据量小 (n_receivers × n_time_samples)
  - 对应实际野外采集数据

---

**文档版本**: v1.0.0
**最后更新**: 2025-11-25
**作者**: Claude (GeoWorld Phase 10)
**许可**: MIT License
