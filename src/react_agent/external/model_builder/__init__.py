"""Model Building Utilities for Geophysical Forward Modeling

This module provides utilities for building and loading geophysical models,
including velocity models, density models, and other physical property models.

Key Features:
- Density model construction from velocity (Gardner's relation, Ludwig-Nafe, etc.)
- Velocity model loading from various sources (files, standard models, etc.)
- Model format conversion and validation
- Standard geophysical model library (Marmousi, layered models, etc.)

Physical Relations:
- Gardner's relation: ρ = a × vp^b (for sedimentary rocks)
- Ludwig-Nafe relation: ρ = 1.0 + 0.7v (for marine sediments, v in km/s)
- Brocher's relation: ρ = f(vp) (empirical polynomial)

Example:
    >>> from react_agent.external.model_builder import build_density_from_velocity
    >>> velocity_model = {...}
    >>> density_model = build_density_from_velocity(
    ...     velocity_model=velocity_model,
    ...     relation='gardner',
    ...     a=0.31,
    ...     b=0.25
    ... )

References:
- Gardner et al. (1974). Formation velocity and density - The diagnostic basics for stratigraphic traps.
- Brocher (2005). Empirical relations between elastic wavespeeds and density in the Earth's crust.
- Ludwig et al. (1970). The Sea, Vol. 4, Part 1.
"""

from .density_builder import (
    build_density_from_velocity,
    gardner_relation,
    ludwig_nafe_relation,
    brocher_relation,
    constant_density
)

from .velocity_loader import (
    load_velocity_model,
    create_layered_model,
    create_gradient_model,
    get_standard_model
)

__all__ = [
    # Density builders
    'build_density_from_velocity',
    'gardner_relation',
    'ludwig_nafe_relation',
    'brocher_relation',
    'constant_density',

    # Velocity loaders
    'load_velocity_model',
    'create_layered_model',
    'create_gradient_model',
    'get_standard_model'
]
