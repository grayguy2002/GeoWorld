# Dockerfile for GeoWorld V2 Phase 10 - Devito 2D Seismic Forward Modeling
# Based on official Devito CPU-only image
#
# This Dockerfile sets up a CPU-only environment for 2D seismic forward modeling.
# GPU support is explicitly disabled to control computational complexity.
#
# Build: docker-compose build devito
# Run:   docker-compose up devito

FROM devitocodes/devito:cpu-latest

# Set maintainer
LABEL maintainer="GeoWorld Team"
LABEL description="GeoWorld V2 Phase 10 - 2D Seismic Forward Modeling (CPU-only)"

# Configure Devito for CPU-only mode
ENV DEVITO_ARCH=gcc
ENV DEVITO_PLATFORM=cpu64
ENV DEVITO_LANGUAGE=openmp
ENV DEVITO_LOGGING=INFO

# Disable GPU-related settings
ENV DEVITO_GPU=0
ENV CUDA_VISIBLE_DEVICES=""

# Set OpenMP thread count (adjust based on system)
ENV OMP_NUM_THREADS=4

# Upgrade pip
RUN pip install --upgrade pip

# Install Phase 10 dependencies
RUN pip install --no-cache-dir \
    pykonal>=0.3.0 \
    telewavesim \
    PyWavelets>=1.4.0 \
    h5py>=3.7.0 \
    imageio>=2.31.0 \
    requests

# Install additional scientific computing libraries
RUN pip install --no-cache-dir \
    scipy>=1.9.0 \
    matplotlib>=3.5.0 \
    tqdm

# Set working directory
WORKDIR /workspace/geoworld

# Copy project files (will be overridden by volume mount in docker-compose)
COPY . /workspace/geoworld

# Expose port for potential Jupyter notebook (optional)
EXPOSE 8888

# Default command
CMD ["/bin/bash"]
