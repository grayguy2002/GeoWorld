"""简化的速度模型构建工具

受 SimPEG (https://github.com/simpeg/simpeg) 启发的层状速度模型实现。

本模块提供简化的速度模型数据结构和构建函数，用于地震正演建模。
相比完整的 SimPEG 框架，这是一个轻量级实现，专注于教学和快速原型开发。

原理：
- 层状介质假设：地下介质由水平层组成
- 速度与慢度：速度 v (m/s), 慢度 s = 1/v (s/m)
- 深度计算：根据层厚度累加计算深度

参考文献：
- SimPEG: https://docs.simpeg.xyz
- Sheriff & Geldart (1995). Exploration Seismology. Cambridge University Press.
"""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass
from typing import List, Literal, Optional


@dataclass
class VelocityModel:
    """一维层状速度模型

    表示水平层状介质的速度分布，每层具有恒定的速度值。

    Attributes:
        velocities: 各层速度值 (m/s)，shape: (num_layers,)
        thicknesses: 各层厚度值 (m)，shape: (num_layers,)
        depths: 各层界面深度 (m)，shape: (num_layers+1,)
        num_layers: 层数

    Example:
        >>> model = VelocityModel(
        ...     velocities=np.array([2000, 3000, 4000]),
        ...     thicknesses=np.array([500, 800, 1000]),
        ...     depths=np.array([0, 500, 1300, 2300]),
        ...     num_layers=3
        ... )
        >>> model.validate()
        True
    """

    velocities: np.ndarray
    thicknesses: np.ndarray
    depths: np.ndarray
    num_layers: int

    @property
    def slowness(self) -> np.ndarray:
        """计算各层的慢度值（slowness = 1/velocity）

        Returns:
            慢度数组 (s/m)
        """
        return 1.0 / self.velocities

    @property
    def total_depth(self) -> float:
        """返回模型的总深度 (m)"""
        return float(self.depths[-1])

    @property
    def velocity_range(self) -> tuple[float, float]:
        """返回速度范围 (min, max) in m/s"""
        return float(self.velocities.min()), float(self.velocities.max())

    def validate(self) -> bool:
        """验证模型的物理合理性

        检查：
        - 速度值必须 > 0
        - 厚度值必须 > 0
        - 数组长度一致性

        Returns:
            True 如果模型有效，否则抛出 ValueError
        """
        # 检查速度正值
        if np.any(self.velocities <= 0):
            raise ValueError(
                f"速度值必须 > 0，发现: {self.velocities[self.velocities <= 0]}"
            )

        # 检查厚度正值
        if np.any(self.thicknesses <= 0):
            raise ValueError(
                f"厚度值必须 > 0，发现: {self.thicknesses[self.thicknesses <= 0]}"
            )

        # 检查数组长度
        if len(self.velocities) != self.num_layers:
            raise ValueError(
                f"速度数组长度 ({len(self.velocities)}) != num_layers ({self.num_layers})"
            )

        if len(self.thicknesses) != self.num_layers:
            raise ValueError(
                f"厚度数组长度 ({len(self.thicknesses)}) != num_layers ({self.num_layers})"
            )

        if len(self.depths) != self.num_layers + 1:
            raise ValueError(
                f"深度数组长度 ({len(self.depths)}) != num_layers+1 ({self.num_layers + 1})"
            )

        return True

    def get_velocity_at_depth(self, depth: float) -> float:
        """获取指定深度处的速度值

        Args:
            depth: 深度值 (m)

        Returns:
            该深度处的速度 (m/s)

        Raises:
            ValueError: 如果深度超出模型范围
        """
        if depth < 0 or depth > self.total_depth:
            raise ValueError(
                f"深度 {depth}m 超出模型范围 [0, {self.total_depth}]m"
            )

        # 找到该深度所在的层
        layer_idx = np.searchsorted(self.depths, depth, side='right') - 1
        layer_idx = min(layer_idx, self.num_layers - 1)  # 确保不超出范围

        return float(self.velocities[layer_idx])

    def to_dict(self) -> dict:
        """转换为字典格式（用于序列化）"""
        return {
            "velocities": self.velocities.tolist(),
            "thicknesses": self.thicknesses.tolist(),
            "depths": self.depths.tolist(),
            "num_layers": self.num_layers,
            "total_depth": self.total_depth,
            "velocity_range": self.velocity_range,
        }


def build_layered_velocity_model(
    layer_velocities: List[float],
    layer_thicknesses: List[float],
    model_type: Literal["constant", "linear"] = "constant",
) -> VelocityModel:
    """构建层状速度模型

    创建水平层状介质的速度模型，每层具有恒定或线性变化的速度。

    Args:
        layer_velocities: 各层速度值 (m/s)，例如 [2000, 3000, 4000]
        layer_thicknesses: 各层厚度值 (m)，例如 [500, 800, 1000]
        model_type: 模型类型
            - "constant": 各层速度恒定（默认）
            - "linear": 线性变速（暂未实现，返回常速模型）

    Returns:
        VelocityModel 对象

    Raises:
        ValueError: 如果参数不合理（负值、数组长度不匹配等）

    Example:
        >>> model = build_layered_velocity_model(
        ...     layer_velocities=[2000, 3000, 4000],
        ...     layer_thicknesses=[500, 800, 1000],
        ...     model_type="constant"
        ... )
        >>> print(f"总深度: {model.total_depth}m")
        总深度: 2300.0m
        >>> print(f"速度范围: {model.velocity_range}")
        速度范围: (2000.0, 4000.0)
    """
    # 参数验证
    if len(layer_velocities) != len(layer_thicknesses):
        raise ValueError(
            f"速度数组长度 ({len(layer_velocities)}) 必须等于 "
            f"厚度数组长度 ({len(layer_thicknesses)})"
        )

    if len(layer_velocities) == 0:
        raise ValueError("至少需要一层")

    if len(layer_velocities) > 100:
        raise ValueError(f"层数 ({len(layer_velocities)}) 超过最大限制 100")

    # 转换为 numpy 数组
    velocities = np.array(layer_velocities, dtype=float)
    thicknesses = np.array(layer_thicknesses, dtype=float)

    # 计算各层界面深度（累积厚度）
    # depths[0] = 0, depths[i] = sum(thicknesses[:i])
    depths = np.zeros(len(velocities) + 1)
    depths[1:] = np.cumsum(thicknesses)

    # 创建模型对象
    model = VelocityModel(
        velocities=velocities,
        thicknesses=thicknesses,
        depths=depths,
        num_layers=len(velocities),
    )

    # 验证模型
    model.validate()

    # TODO: 实现 linear 模型类型
    if model_type == "linear":
        # 暂时返回常速模型，未来可以实现线性变速
        pass

    return model


def create_simple_basin_model(
    n_layers: int = 5,
    v_top: float = 2000.0,
    v_bottom: float = 5000.0,
    total_depth: float = 2500.0,
) -> VelocityModel:
    """创建简单的沉积盆地速度模型

    生成速度随深度递增的层状模型（符合典型沉积盆地特征）。

    Args:
        n_layers: 层数，默认 5
        v_top: 顶层速度 (m/s)，默认 2000
        v_bottom: 底层速度 (m/s)，默认 5000
        total_depth: 总深度 (m)，默认 2500

    Returns:
        VelocityModel 对象

    Example:
        >>> model = create_simple_basin_model(n_layers=3)
        >>> print(model.velocities)
        [2000. 3500. 5000.]
    """
    # 生成速度值（线性插值）
    velocities = np.linspace(v_top, v_bottom, n_layers)

    # 生成厚度值（均匀分布）
    thicknesses = np.full(n_layers, total_depth / n_layers)

    return build_layered_velocity_model(
        layer_velocities=velocities.tolist(),
        layer_thicknesses=thicknesses.tolist(),
        model_type="constant",
    )
