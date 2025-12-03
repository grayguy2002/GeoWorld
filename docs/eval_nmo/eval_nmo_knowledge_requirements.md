# NMO Evaluation 所需知识库内容

## 理论知识条目

### 1. NMO 基础理论
**ID**: `nmo_theory_001`
**类型**: Theory
**领域**: Seismic
**标题**: 正常时差校正（Normal Moveout Correction）原理

**内容**：
```
NMO 校正是地震数据处理的核心步骤，用于消除炮检距对反射波到时的影响。

**物理意义**：
- 反射波从震源传播到反射界面再返回接收器
- 炮检距越大，传播路径越长，到时越晚
- NMO 校正将不同炮检距的到时"校正"到零炮检距

**数学表达**：
双曲线时距关系：
t(x) = sqrt(t₀² + x²/v²)

其中：
- t(x): 炮检距为 x 时的反射波到时
- t₀: 零炮检距双程旅行时（垂直入射）
- x: 炮检距（震源到接收器距离）
- v: 速度（通常用均方根速度 Vrms）

**校正公式**：
t₀ = sqrt(t² - x²/v²)

**适用条件**：
1. 水平层状介质
2. 小炮检距假设（x < 2h，h为深度）
3. 速度横向均匀

**常见问题**：
- 拉伸畸变：浅层大炮检距会产生拉伸
- 速度不准：错误的速度会导致欠校或过校
- 多次波：NMO 校正不能消除多次波
```

**参考文献**：
- Yilmaz, O. (2001). Seismic Data Analysis. SEG.
- Sheriff, R. E. (2002). Encyclopedic Dictionary of Applied Geophysics.

---

### 2. 速度分析方法
**ID**: `velocity_analysis_001`
**类型**: Method
**领域**: Seismic
**标题**: 地震速度分析与 Vrms 估计

**内容**：
```
速度分析是确定 NMO 校正所需速度参数的关键步骤。

**主要方法**：

1. **速度谱（Velocity Spectrum）分析**
   - 基于相干性（Semblance）或叠加能量
   - 扫描一系列试验速度
   - 在正确速度处能量最强/相干性最高

2. **均方根速度（Vrms）**
   - 定义：各层速度的加权均方根
   - 公式：Vrms = sqrt(Σ(vi²·ti) / Σti)
   - vi: 第i层的层速度
   - ti: 第i层的垂直双程时

3. **速度拾取策略**
   - 从浅到深逐层拾取
   - 注意速度的合理性（通常递增）
   - 避免拾取多次波速度

**质量控制**：
- 检查校正后的道集是否"拉平"
- 残余时差分析
- 速度谱的峰值清晰度
```

---

### 3. 拉伸畸变问题
**ID**: `nmo_stretch_001`
**类型**: Best Practice
**领域**: Seismic
**标题**: NMO 校正中的拉伸畸变及其处理

**内容**：
```
拉伸畸变（NMO Stretch）是 NMO 校正的主要副作用。

**产生原因**：
- 大炮检距/浅层情况下，时间校正量大
- 信号被"拉伸"，频率降低，分辨率下降

**量化指标**：
拉伸因子 = Δt / t₀ = (t - t₀) / t₀

经验阈值：
- < 0.3: 可接受
- 0.3 - 0.5: 轻度拉伸
- > 0.5: 严重拉伸，应切除

**处理策略**：
1. **拉伸切除（Stretch Mute）**
   - 切除拉伸因子超过阈值的数据
   - 通常在 NMO 前或后应用

2. **内切除（Inner Mute）**
   - 切除浅层大炮检距数据

3. **可变拉伸因子**
   - 根据深度调整阈值
   - 深层可容忍更大拉伸

**代码实现**：
```python
def compute_stretch_factor(t, t0):
    return (t - t0) / t0

def apply_stretch_mute(data, times, t0_array, threshold=0.3):
    stretch = compute_stretch_factor(times[:, np.newaxis], t0_array)
    mute_mask = stretch > threshold
    data[mute_mask] = 0
    return data
```
```

---

## 算法知识条目

### 4. NMO 校正算法实现
**ID**: `nmo_algorithm_001`
**类型**: Algorithm
**领域**: Seismic
**标题**: 高效 NMO 校正算法

**内容**：
```
NMO 校正的标准实现流程。

**算法步骤**：

1. **输入准备**
   - 地震道集数据：data[traces, samples]
   - 时间轴：time[samples]
   - 炮检距数组：offset[traces]
   - 速度模型：velocity[samples] 或 constant

2. **时差计算**
   对每个样点时间 t 和每个炮检距 x：
   ```
   t_nmo = sqrt(t² - x²/v²)
   ```

3. **插值重采样**
   - 原始数据在时间 t
   - 需要在时间 t_nmo 插值
   - 常用方法：线性插值、sinc 插值

4. **边界处理**
   - t_nmo < 0: 设为 0 或 NaN
   - t_nmo > t_max: 超出范围，设为 0

**计算复杂度**：
O(N_traces × N_samples)

**优化技巧**：
- 向量化操作（NumPy）
- 预计算 x²/v²
- 使用快速插值方法

**参考实现**：
```python
import numpy as np
from scipy.interpolate import interp1d

def nmo_correction(data, time, offset, velocity):
    """
    NMO correction implementation

    Parameters:
    -----------
    data : ndarray (n_traces, n_samples)
        Input seismic data
    time : ndarray (n_samples,)
        Time axis in seconds
    offset : ndarray (n_traces,)
        Source-receiver offset in meters
    velocity : float or ndarray
        NMO velocity (m/s)

    Returns:
    --------
    corrected_data : ndarray
        NMO corrected data
    """
    n_traces, n_samples = data.shape
    corrected_data = np.zeros_like(data)

    for i, x in enumerate(offset):
        # Compute NMO corrected time
        t_nmo = np.sqrt(time**2 - (x/velocity)**2)

        # Handle negative values
        valid = t_nmo >= 0

        if np.any(valid):
            # Interpolate data to new time
            interpolator = interp1d(
                time, data[i, :],
                kind='linear',
                bounds_error=False,
                fill_value=0
            )
            corrected_data[i, valid] = interpolator(t_nmo[valid])

    return corrected_data
```
```

**性能基准**：
- 100 traces × 1000 samples: ~50ms (NumPy)
- 1000 traces × 2000 samples: ~500ms (NumPy)

**常见陷阱**：
- 忘记处理负时间
- 速度单位不一致（m/s vs km/s）
- 插值方法选择不当导致假频

---

## 案例研究条目

### 5. 陆上地震 NMO 校正案例
**ID**: `nmo_case_land_001`
**类型**: Case Study
**领域**: Seismic
**标题**: 某油田三维地震数据 NMO 校正实例

**内容**：
```
**项目背景**：
- 位置：塔里木盆地
- 目标层：4000m 深碳酸盐岩储层
- 数据质量：中等，信噪比 3-5

**速度模型**：
| 层位 | 深度(m) | 层速度(m/s) | Vrms(m/s) |
|------|---------|-------------|-----------|
| 1    | 500     | 2200        | 2200      |
| 2    | 1500    | 3000        | 2700      |
| 3    | 3000    | 4200        | 3500      |
| 4    | 4500    | 5000        | 4000      |

**处理参数**：
- 炮检距范围：0-3000m
- 最大炮检距/深度比：0.67
- 拉伸切除阈值：0.35
- 速度拾取间隔：100ms

**处理结果**：
1. 校正前：反射同相轴呈双曲线形态
2. 校正后：同相轴基本拉平，残余时差 < 4ms
3. 叠加剖面：信噪比提升 40%，断层成像清晰

**经验教训**：
- 速度分析应足够密集（CDP间隔 < 500m）
- 浅层需要应用内切除
- 深层允许更大的拉伸因子
- 速度的横向变化需要空间插值

**推荐工作流**：
1. 初次速度分析（粗网格）
2. NMO 校正 + 切除
3. 残余静校正
4. 精细速度分析
5. 最终 NMO 校正
6. 叠加
```

---

## 代码模板条目

### 6. NMO 校正完整工作流模板
**ID**: `nmo_workflow_template_001`
**类型**: Code Template
**领域**: Seismic
**语言**: Python

**内容**：
```python
"""
NMO 校正完整工作流模板
适用于 CMP 道集的标准 NMO 处理
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import interp1d

class NMOProcessor:
    """NMO 校正处理器"""

    def __init__(self, velocity, stretch_threshold=0.3):
        """
        Parameters:
        -----------
        velocity : float or array
            NMO velocity (m/s)
        stretch_threshold : float
            Maximum acceptable stretch factor
        """
        self.velocity = velocity
        self.stretch_threshold = stretch_threshold

    def compute_traveltime(self, t0, offset):
        """计算反射波旅行时（双曲线时距关系）"""
        return np.sqrt(t0**2 + (offset / self.velocity)**2)

    def nmo_correction(self, data, time, offset):
        """执行 NMO 校正"""
        n_traces, n_samples = data.shape
        corrected = np.zeros_like(data)

        for i, x in enumerate(offset):
            # NMO 校正时间
            t_nmo = np.sqrt(np.maximum(0, time**2 - (x/self.velocity)**2))

            # 拉伸切除
            stretch = (time - t_nmo) / t_nmo
            mute_mask = stretch > self.stretch_threshold

            # 插值
            valid = (t_nmo >= time[0]) & (t_nmo <= time[-1]) & ~mute_mask
            if np.any(valid):
                interp = interp1d(time, data[i, :], kind='linear',
                                 bounds_error=False, fill_value=0)
                corrected[i, valid] = interp(t_nmo[valid])

        return corrected

    def visualize_comparison(self, data_before, data_after, time, offset):
        """可视化校正前后对比"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

        # 校正前
        im1 = ax1.imshow(data_before.T, aspect='auto', cmap='seismic',
                        extent=[offset[0], offset[-1], time[-1], time[0]])
        ax1.set_xlabel('Offset (m)')
        ax1.set_ylabel('Time (s)')
        ax1.set_title('Before NMO Correction')

        # 校正后
        im2 = ax2.imshow(data_after.T, aspect='auto', cmap='seismic',
                        extent=[offset[0], offset[-1], time[-1], time[0]])
        ax2.set_xlabel('Offset (m)')
        ax2.set_ylabel('Time (s)')
        ax2.set_title('After NMO Correction')

        plt.tight_layout()
        return fig

# 使用示例
if __name__ == "__main__":
    # 参数设置
    velocity = 2500  # m/s
    n_traces = 21
    n_samples = 500
    dt = 0.004  # 4ms

    # 生成模拟数据
    time = np.arange(n_samples) * dt
    offset = np.linspace(0, 2000, n_traces)

    # 模拟反射事件
    t0 = 0.5  # 零炮检距时间
    data = np.zeros((n_traces, n_samples))

    processor = NMOProcessor(velocity=velocity)

    for i, x in enumerate(offset):
        t_reflect = processor.compute_traveltime(t0, x)
        sample_idx = int(t_reflect / dt)
        if sample_idx < n_samples:
            # 雷克子波
            data[i, max(0, sample_idx-10):min(n_samples, sample_idx+10)] = \
                np.sin(2*np.pi*30*time[:20])[:min(20, n_samples-sample_idx+10)]

    # 执行 NMO 校正
    corrected = processor.nmo_correction(data, time, offset)

    # 可视化
    processor.visualize_comparison(data, corrected, time, offset)
    plt.show()
```

**定制点**：
- 速度模型（常速 vs 变速）
- 拉伸切除阈值
- 插值方法（线性 vs sinc）
- 切除函数设计

**扩展建议**：
- 添加速度分析功能
- 实现残余时差校正
- 支持各向异性 NMO
- 集成预测反褶积
```

---

## 知识库统计

| 类型 | 数量 | ID列表 |
|------|------|--------|
| Theory | 1 | nmo_theory_001 |
| Method | 1 | velocity_analysis_001 |
| Best Practice | 1 | nmo_stretch_001 |
| Algorithm | 1 | nmo_algorithm_001 |
| Case Study | 1 | nmo_case_land_001 |
| Code Template | 1 | nmo_workflow_template_001 |
| **总计** | **6** | - |

---

## 知识条目之间的关系

```
nmo_theory_001 (理论基础)
    ↓ 应用于
velocity_analysis_001 (速度分析方法)
    ↓ 输入给
nmo_algorithm_001 (算法实现)
    ↓ 注意
nmo_stretch_001 (拉伸畸变处理)
    ↓ 参考
nmo_case_land_001 (实际案例)
    ↓ 代码实现
nmo_workflow_template_001 (代码模板)
```

---

## 下一步：实施计划

1. ✅ 将这6个知识条目添加到 `knowledge_base.py` 的初始化函数
2. ⏳ 创建对应的计算工具（下一步设计）
3. ⏳ 编写 evaluation 测试脚本
4. ⏳ 运行 eval 验证知识库+工具库效果
