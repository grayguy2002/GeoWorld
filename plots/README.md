# GeoWorld V2 生成图表目录

这个目录用于保存GeoWorld V2生成的所有图表文件。

## 图表类型

### 🌊 地震正演图表 (seismic_forward_*.png)
- **时距曲线**: 反射波走时与炮检距的关系
- **合成地震记录**: 模拟的地震数据显示

### 🪨 重力建模图表 (gravity_model_*.png)
- **重力异常曲线**: 不同地质体产生的重力场变化
- **地质模型剖面**: 地下异常体的几何形状和位置

### 📈 数据处理图表 (data_processing_*.png)
- **原始数据**: 处理前的数据状态
- **处理结果**: 滤波、归一化等处理后的效果
- **对比分析**: 处理前后的数据比较

## 文件命名规则

所有图表文件使用时间戳命名:
```
{工具类型}_{YYYYMMDD_HHMMSS}.png
```

例如:
- `seismic_forward_20241103_143022.png`
- `gravity_model_20241103_143025.png`
- `data_processing_20241103_143028.png`

## 查看图表

### 方法1: 使用查看脚本
```bash
python view_plots.py
```

### 方法2: 直接打开目录
在文件管理器中打开 `v2/plots/` 目录

### 方法3: 查找脚本
```bash
python find_generated_plots.py
```

## 生成新图表

运行以下命令生成新的图表:
```bash
# 快速演示 - 生成3个示例图表
python examples/complete_usage_examples.py --quick

# 完整演示 - 生成更多图表
python examples/complete_usage_examples.py
```

## 技术细节

- **图像格式**: PNG (150 DPI)
- **图像尺寸**: 根据图表类型自动调整
- **字体**: 英文标题确保跨平台兼容性
- **颜色方案**: 专业的科学可视化配色

## 清理图表

如需清理旧图表:
```bash
# Windows
del plots\*.png

# Linux/Mac
rm plots/*.png
```

---

**注意**: 此目录中的图表文件是程序运行时自动生成的，可以安全删除。重新运行相关工具会生成新的图表文件。