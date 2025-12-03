"""Density Model Builder from Velocity Models

This module implements various empirical relations for constructing density models
from velocity models.

Physical Relations Implemented:
1. Gardner's relation: ρ = a × vp^b
   - Default: a=0.31, b=0.25 (for vp in m/s, ρ in g/cm³)
   - Most widely used for sedimentary rocks

2. Ludwig-Nafe relation: ρ = 1.0 + 0.7v
   - For marine sediments (v in km/s, ρ in g/cm³)

3. Brocher's relation: ρ = f(vp)
   - Polynomial fit from crustal rock data
   - More accurate for crustal velocities (1.5-8.5 km/s)

4. Constant density: ρ = constant
   - Simple uniform density model

References:
- Gardner et al. (1974). Formation velocity and density.
- Ludwig et al. (1970). The Sea, Vol. 4.
- Brocher (2005). Empirical relations between elastic wavespeeds and density.
"""

from __future__ import annotations

import numpy as np
from typing import Dict, Any, Union, Tuple
import warnings


def gardner_relation(
    vp: Union[float, np.ndarray],
    a: float = 1.741,
    b: float = 0.25
) -> Union[float, np.ndarray]:
    """Gardner's relation for velocity-density conversion

    ρ = a × (vp/1000)^b

    Default parameters (a=1.741, b=0.25) are calibrated for:
    - vp in m/s
    - ρ in g/cm³

    This gives: ρ ≈ 2.2 g/cm³ for vp = 3000 m/s (typical sedimentary rock)

    Original Gardner et al. (1974) used a=0.31, b=0.25 with vp in ft/s.
    For SI units (m/s), a≈1.741 gives correct results.

    Args:
        vp: P-wave velocity (m/s)
        a: Scaling factor (default 1.741 for SI units)
        b: Exponent (default 0.25)

    Returns:
        Density in g/cm³

    Example:
        >>> gardner_relation(3000)  # 3000 m/s
        2.284  # g/cm³
    """
    vp = np.asarray(vp)
    if np.any(vp <= 0):
        raise ValueError("Velocity must be positive")

    # Convert to km/s for calculation
    vp_kms = vp / 1000.0
    rho = a * (vp_kms ** b)

    return rho


def ludwig_nafe_relation(
    vp: Union[float, np.ndarray]
) -> Union[float, np.ndarray]:
    """Ludwig-Nafe relation for marine sediments

    ρ = 1.0 + 0.7 × v

    Where v is in km/s and ρ is in g/cm³.

    Args:
        vp: P-wave velocity (m/s)

    Returns:
        Density in g/cm³
    """
    vp = np.asarray(vp)
    if np.any(vp <= 0):
        raise ValueError("Velocity must be positive")

    # Convert to km/s
    vp_kms = vp / 1000.0
    rho = 1.0 + 0.7 * vp_kms

    return rho


def brocher_relation(
    vp: Union[float, np.ndarray]
) -> Union[float, np.ndarray]:
    """Brocher's empirical relation for crustal rocks

    Polynomial fit from Brocher (2005):
    ρ = 1.6612vp - 0.4721vp² + 0.0671vp³ - 0.0043vp⁴ + 0.000106vp⁵

    Valid for vp = 1.5 - 8.5 km/s

    Args:
        vp: P-wave velocity (m/s)

    Returns:
        Density in g/cm³
    """
    vp = np.asarray(vp)
    if np.any(vp <= 0):
        raise ValueError("Velocity must be positive")

    # Convert to km/s
    vp_kms = vp / 1000.0

    # Warn if outside valid range
    if np.any(vp_kms < 1.5) or np.any(vp_kms > 8.5):
        warnings.warn(
            "Brocher's relation is valid for vp = 1.5-8.5 km/s. "
            "Results outside this range may be inaccurate."
        )

    # Brocher's polynomial
    rho = (1.6612 * vp_kms
           - 0.4721 * vp_kms**2
           + 0.0671 * vp_kms**3
           - 0.0043 * vp_kms**4
           + 0.000106 * vp_kms**5)

    return rho


def constant_density(
    shape: Tuple[int, ...],
    value: float = 2200.0
) -> np.ndarray:
    """Create a constant density model

    Args:
        shape: Shape of the model (e.g., (nz, nx) for 2D)
        value: Constant density value (kg/m³)

    Returns:
        Density array in kg/m³
    """
    if value <= 0:
        raise ValueError("Density must be positive")

    return np.full(shape, value, dtype=np.float32)


def build_density_from_velocity(
    velocity_model: Union[Dict[str, Any], np.ndarray],
    relation: str = 'gardner',
    output_unit: str = 'kg/m3',
    **kwargs
) -> Dict[str, Any]:
    """Build density model from velocity model using empirical relations

    Args:
        velocity_model: Velocity model dict with 'velocity' array or numpy array
        relation: Empirical relation to use. Options:
            - 'gardner': Gardner's relation (default)
            - 'ludwig_nafe': Ludwig-Nafe relation
            - 'brocher': Brocher's relation
            - 'constant': Constant density
        output_unit: Output density unit. Options:
            - 'kg/m3': kg/m³ (default)
            - 'g/cm3': g/cm³
        **kwargs: Additional parameters for specific relations
            - For 'gardner': a=0.31, b=0.25
            - For 'constant': value=2200.0

    Returns:
        Dictionary containing:
            - 'status': 'success' or 'error'
            - 'density': Density array
            - 'density_unit': Unit of density
            - 'relation': Relation used
            - 'statistics': Density statistics
            - 'metadata': Model metadata
    """
    try:
        # Extract velocity array
        if isinstance(velocity_model, dict):
            if 'velocity' not in velocity_model:
                return {
                    'status': 'error',
                    'error': "velocity_model dict must contain 'velocity' key",
                    'error_type': 'KeyError'
                }
            vp = np.asarray(velocity_model['velocity'])
        else:
            vp = np.asarray(velocity_model)

        shape = vp.shape

        # Compute density using specified relation
        if relation == 'gardner':
            a = kwargs.get('a', 1.741)
            b = kwargs.get('b', 0.25)
            rho_gcm3 = gardner_relation(vp, a=a, b=b)
            relation_desc = f"Gardner's relation: ρ = {a} × (vp/1000)^{b}"

        elif relation == 'ludwig_nafe':
            rho_gcm3 = ludwig_nafe_relation(vp)
            relation_desc = "Ludwig-Nafe relation: ρ = 1.0 + 0.7v"

        elif relation == 'brocher':
            rho_gcm3 = brocher_relation(vp)
            relation_desc = "Brocher's empirical relation (polynomial)"

        elif relation == 'constant':
            value_kgm3 = kwargs.get('value', 2200.0)
            if shape is None:
                return {
                    'status': 'error',
                    'error': "Cannot determine model shape for constant density",
                    'error_type': 'ValueError'
                }
            rho_gcm3 = constant_density(shape, value=value_kgm3) / 1000.0  # Convert to g/cm³
            relation_desc = f"Constant density: ρ = {value_kgm3} kg/m³"

        else:
            return {
                'status': 'error',
                'error': f"Unknown relation: {relation}. Use 'gardner', 'ludwig_nafe', 'brocher', or 'constant'",
                'error_type': 'ValueError'
            }

        # Convert to requested unit
        if output_unit == 'kg/m3':
            rho_output = rho_gcm3 * 1000.0  # g/cm³ to kg/m³
        elif output_unit == 'g/cm3':
            rho_output = rho_gcm3
        else:
            return {
                'status': 'error',
                'error': f"Unknown output_unit: {output_unit}. Use 'kg/m3' or 'g/cm3'",
                'error_type': 'ValueError'
            }

        # Compute statistics
        rho_array = np.asarray(rho_output)
        statistics = {
            'min': float(np.min(rho_array)),
            'max': float(np.max(rho_array)),
            'mean': float(np.mean(rho_array)),
            'std': float(np.std(rho_array)),
            'shape': rho_array.shape
        }

        # Metadata
        metadata = {
            'relation': relation,
            'relation_description': relation_desc,
            'output_unit': output_unit,
            'parameters': kwargs
        }

        return {
            'status': 'success',
            'density': rho_output,
            'density_unit': output_unit,
            'relation': relation,
            'statistics': statistics,
            'metadata': metadata
        }

    except Exception as e:
        return {
            'status': 'error',
            'error': str(e),
            'error_type': type(e).__name__
        }


__all__ = [
    'build_density_from_velocity',
    'gardner_relation',
    'ludwig_nafe_relation',
    'brocher_relation',
    'constant_density'
]
