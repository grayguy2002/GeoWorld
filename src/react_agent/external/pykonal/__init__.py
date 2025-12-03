"""PyKonal Ray Tracing Adapter

This module provides adapters for the PyKonal library to perform fast ray tracing
in 2D velocity models using the Fast Marching Method.

Key Features:
- Fast eikonal equation solver (Fast Marching Method)
- 2D traveltime field computation
- Ray path reconstruction
- Bending ray method support

Limitations:
- High-frequency approximation (geometric optics)
- May be inaccurate in complex geological structures
- Only 2D modeling (no 3D support)

Dependencies:
- pykonal >= 0.3.0
- numpy
- scipy

Physical Principles:
- Eikonal equation: |∇τ| = 1/c(x)
- Fast Marching Method for traveltime computation
- Ray bending in heterogeneous media

Example:
    >>> from react_agent.external.pykonal import ray_tracing_2d
    >>> result = ray_tracing_2d(
    ...     velocity_model=...,
    ...     source_position=(250, 50),
    ...     receiver_positions=[(x, 50) for x in range(0, 500, 10)]
    ... )
    >>> traveltime_field = result['traveltime']
    >>> ray_paths = result['ray_paths']

Reference:
- PyKonal: https://github.com/malcolmw/pykonal
- Rawlinson & Sambridge (2004). "Wave front evolution in strongly heterogeneous
  layered media using the fast marching method." Geophysical Journal International.
"""

from .eikonal_solver import (
    ray_tracing_2d,
    RayPath,
    TraveltimeField
)

__all__ = [
    'ray_tracing_2d',
    'RayPath',
    'TraveltimeField'
]
