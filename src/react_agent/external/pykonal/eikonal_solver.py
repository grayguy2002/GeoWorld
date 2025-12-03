"""2D Eikonal Equation Solver and Ray Tracing using PyKonal

This module implements 2D ray tracing using the Fast Marching Method (FMM)
via the PyKonal library.

Physical Equation:
    |∇T| = s = 1/c

Where:
    T = traveltime field
    s = slowness field (reciprocal of velocity)
    c = velocity field

Features:
- 2D Eikonal equation solver (Fast Marching Method)
- Ray path tracing (gradient descent on traveltime field)
- First-arrival traveltime computation
- Supports complex 2D velocity models

Limitations:
- Only 2D (no 3D support)
- First arrivals only (no multi-pathing)
- Regular Cartesian grid required

Reference:
- PyKonal: https://github.com/malcolmw/pykonal
- Sethian (1996). "A fast marching level set method for monotonically
  advancing fronts." PNAS, 93(4), 1591-1595.

Example:
    >>> from react_agent.external.pykonal.eikonal_solver import ray_tracing_2d
    >>> result = ray_tracing_2d(
    ...     velocity_model={'nx': 200, 'nz': 200, 'velocity': ...},
    ...     source_position=(100, 50),
    ...     receiver_positions=[(x, 50) for x in range(0, 200, 10)],
    ...     spacing=(10.0, 10.0)
    ... )
    >>> traveltime_field = result['traveltime_field']
    >>> ray_paths = result['ray_paths']
"""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass
from typing import List, Tuple, Dict, Any, Optional
import warnings

# Try to import PyKonal
try:
    import pykonal
    PYKONAL_AVAILABLE = True
except ImportError:
    PYKONAL_AVAILABLE = False
    warnings.warn(
        "PyKonal not available. ray_tracing_2d will return error."
    )


@dataclass
class RayPath:
    """Ray path from source to receiver

    Attributes:
        source: Source (x, z) position (m)
        receiver: Receiver (x, z) position (m)
        path_x: X coordinates along ray path (m)
        path_z: Z coordinates along ray path (m)
        traveltime: Total traveltime (s)
        path_length: Total path length (m)
    """
    source: Tuple[float, float]
    receiver: Tuple[float, float]
    path_x: np.ndarray
    path_z: np.ndarray
    traveltime: float
    path_length: float


@dataclass
class TraveltimeField:
    """Traveltime field computed by Fast Marching Method

    Attributes:
        data: 2D traveltime array (nx, nz) in seconds
        grid_x: X-axis coordinates (m)
        grid_z: Z-axis coordinates (m)
        source_position: Source (x, z) position (m)
    """
    data: np.ndarray
    grid_x: np.ndarray
    grid_z: np.ndarray
    source_position: Tuple[float, float]


def ray_tracing_2d(
    velocity_model: Dict[str, Any],
    source_position: Tuple[float, float],
    receiver_positions: List[Tuple[float, float]],
    spacing: Tuple[float, float] = (10.0, 10.0),
    max_ray_length: float = 1e6
) -> Dict[str, Any]:
    """2D ray tracing using Fast Marching Method (Eikonal equation solver)

    Args:
        velocity_model: Dict with keys:
            - 'nx': Number of grid points in x
            - 'nz': Number of grid points in z
            - 'velocity': 2D velocity array (nx, nz) in m/s
        source_position: Source (x, z) position in grid indices
        receiver_positions: List of receiver (x, z) positions in grid indices
        spacing: (dx, dz) grid spacing in meters
        max_ray_length: Maximum ray path length (m)

    Returns:
        Dictionary containing:
            - 'status': 'success' or 'error'
            - 'traveltime_field': TraveltimeField object
            - 'ray_paths': List of RayPath objects
            - 'arrival_times': Dict mapping receiver index to traveltime
            - 'metadata': Dict with solver parameters
            - 'warnings': List of warning messages
    """
    if not PYKONAL_AVAILABLE:
        return {
            'status': 'error',
            'error': 'PyKonal not available. Please install: pip install pykonal',
            'error_type': 'DependencyError'
        }

    try:
        # Extract parameters
        nx = velocity_model['nx']
        nz = velocity_model['nz']
        velocity = np.array(velocity_model['velocity'])

        dx, dz = spacing
        src_x, src_z = source_position

        # Validation
        warnings_list = []

        # Check for negative or zero velocities
        if np.any(velocity <= 0):
            return {
                'status': 'error',
                'error': 'Velocity model contains non-positive values. All velocities must be > 0.',
                'error_type': 'ValueError',
                'velocity_min': float(np.min(velocity)),
                'velocity_max': float(np.max(velocity))
            }

        # Check grid size
        if nx > 1000 or nz > 1000:
            warnings_list.append(
                f"Large model ({nx}x{nz}). Computation may take longer. "
                f"Recommended: < 1000x1000"
            )

        # Check source position
        if not (0 <= src_x < nx and 0 <= src_z < nz):
            return {
                'status': 'error',
                'error': f'Source position ({src_x}, {src_z}) outside model bounds (0-{nx}, 0-{nz})',
                'error_type': 'ValueError'
            }

        # Check receiver positions
        for i, (rec_x, rec_z) in enumerate(receiver_positions):
            if not (0 <= rec_x < nx and 0 <= rec_z < nz):
                return {
                    'status': 'error',
                    'error': f'Receiver {i} position ({rec_x}, {rec_z}) outside model bounds',
                    'error_type': 'ValueError'
                }

        # Create PyKonal solver
        solver = pykonal.EikonalSolver(coord_sys="cartesian")

        # Set up grid (PyKonal is 3D, we use Y-dimension as singleton for 2D)
        # Grid convention: (Y, Z, X) where Y=1 for 2D
        solver.velocity.min_coords = 0., 0., 0.
        solver.velocity.node_intervals = 1., dz, dx  # Y=1m (singleton), Z, X
        solver.velocity.npts = 1, nz, nx  # Y has 1 point (2D slice)

        # Set velocity field (expand to 3D with Y=1)
        # PyKonal expects (ny, nz, nx) shape
        velocity_3d = velocity.T[np.newaxis, :, :]  # (nx, nz) -> (1, nz, nx)
        solver.velocity.values = velocity_3d

        # Initialize traveltime field to infinity
        solver.traveltime.values[:] = np.inf

        # Set source position (PyKonal uses (y, z, x) order, y=0 for 2D)
        src_idx = (0, int(src_z), int(src_x))
        solver.traveltime.values[src_idx] = 0.0

        # Mark source as known (required for Fast Marching Method)
        solver.unknown[src_idx] = False
        solver.trial.push(*src_idx)

        # Solve Eikonal equation
        solver.solve()

        # Extract traveltime field (remove Y dimension)
        traveltime_3d = solver.traveltime.values  # (1, nz, nx)
        traveltime_data = traveltime_3d[0, :, :].T  # -> (nx, nz)

        # Create grid coordinates
        grid_x = np.arange(nx) * dx
        grid_z = np.arange(nz) * dz

        traveltime_field = TraveltimeField(
            data=traveltime_data,
            grid_x=grid_x,
            grid_z=grid_z,
            source_position=(src_x * dx, src_z * dz)
        )

        # Trace rays to receivers using gradient descent on traveltime field
        # (PyKonal's trace_ray has NumPy 2.0 compatibility issues)
        ray_paths = []
        arrival_times = {}

        def trace_ray_gradient_descent(
            traveltime: np.ndarray,
            start_x: int, start_z: int,
            end_x: int, end_z: int,
            dx: float, dz: float,
            max_steps: int = 10000
        ) -> Tuple[np.ndarray, np.ndarray]:
            """Trace ray from receiver to source using gradient descent

            Args:
                traveltime: 2D traveltime field (nx, nz)
                start_x, start_z: Starting point (receiver) in grid indices
                end_x, end_z: End point (source) in grid indices
                dx, dz: Grid spacing
                max_steps: Maximum tracing steps

            Returns:
                (path_x, path_z) arrays in meters
            """
            path_x = [start_x * dx]
            path_z = [start_z * dz]

            curr_x, curr_z = float(start_x), float(start_z)
            step_size = 0.5  # Grid units

            for _ in range(max_steps):
                # Current grid indices
                ix = int(np.clip(curr_x, 0, nx - 1))
                iz = int(np.clip(curr_z, 0, nz - 1))

                # Check if reached source
                if abs(curr_x - end_x) < 0.5 and abs(curr_z - end_z) < 0.5:
                    # Add final point
                    path_x.append(end_x * dx)
                    path_z.append(end_z * dz)
                    break

                # Compute traveltime gradient using central differences
                grad_x = 0.0
                grad_z = 0.0

                if 0 < ix < nx - 1:
                    grad_x = (traveltime[ix + 1, iz] - traveltime[ix - 1, iz]) / (2 * dx)
                if 0 < iz < nz - 1:
                    grad_z = (traveltime[ix, iz + 1] - traveltime[ix, iz - 1]) / (2 * dz)

                # Normalize gradient
                grad_norm = np.sqrt(grad_x**2 + grad_z**2)
                if grad_norm < 1e-10:
                    break  # Gradient too small, stop

                grad_x /= grad_norm
                grad_z /= grad_norm

                # Move opposite to gradient (uphill in traveltime = back to source)
                curr_x -= step_size * grad_x / dx
                curr_z -= step_size * grad_z / dz

                # Add to path
                path_x.append(curr_x * dx)
                path_z.append(curr_z * dz)

            return np.array(path_x), np.array(path_z)

        for rec_idx, (rec_x, rec_z) in enumerate(receiver_positions):
            try:
                # Get traveltime at receiver
                traveltime = traveltime_data[int(rec_x), int(rec_z)]

                if not np.isfinite(traveltime):
                    warnings_list.append(
                        f"Infinite traveltime at receiver {rec_idx} ({rec_x}, {rec_z}). Skipping ray trace."
                    )
                    continue

                # Trace ray from receiver back to source
                ray_x, ray_z = trace_ray_gradient_descent(
                    traveltime_data,
                    int(rec_x), int(rec_z),
                    int(src_x), int(src_z),
                    dx, dz
                )

                # Calculate path length
                path_length = 0.0
                for i in range(len(ray_x) - 1):
                    dx_seg = ray_x[i+1] - ray_x[i]
                    dz_seg = ray_z[i+1] - ray_z[i]
                    path_length += np.sqrt(dx_seg**2 + dz_seg**2)

                # Create RayPath object
                ray_path = RayPath(
                    source=(src_x * dx, src_z * dz),
                    receiver=(rec_x * dx, rec_z * dz),
                    path_x=ray_x,
                    path_z=ray_z,
                    traveltime=float(traveltime),
                    path_length=float(path_length)
                )

                ray_paths.append(ray_path)
                arrival_times[rec_idx] = float(traveltime)

            except Exception as e:
                warnings_list.append(
                    f"Failed to trace ray to receiver {rec_idx} at ({rec_x}, {rec_z}): {str(e)}"
                )
                # Continue with other receivers

        # Metadata
        metadata = {
            'nx': nx,
            'nz': nz,
            'dx': dx,
            'dz': dz,
            'source_position': source_position,
            'n_receivers': len(receiver_positions),
            'n_rays_traced': len(ray_paths),
            'velocity_range': (float(np.min(velocity)), float(np.max(velocity))),
            'traveltime_range': (float(np.min(traveltime_data)), float(np.max(traveltime_data))),
            'solver_type': 'Fast Marching Method',
            'coord_system': 'cartesian'
        }

        return {
            'status': 'success',
            'traveltime_field': traveltime_field,
            'ray_paths': ray_paths,
            'arrival_times': arrival_times,
            'metadata': metadata,
            'warnings': warnings_list
        }

    except Exception as e:
        return {
            'status': 'error',
            'error': str(e),
            'error_type': type(e).__name__
        }


__all__ = [
    'ray_tracing_2d',
    'RayPath',
    'TraveltimeField'
]
