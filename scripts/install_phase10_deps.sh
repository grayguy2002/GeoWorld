#!/bin/bash
# ============================================================================
# GeoWorld V2 Phase 10 Dependencies Installation Script
# ============================================================================
#
# This script installs all required dependencies for Phase 10 seismic forward
# modeling tools in CPU-only mode. GPU acceleration is explicitly excluded
# to control computational complexity.
#
# Usage:
#   bash scripts/install_phase10_deps.sh
#
# Requirements:
#   - Python >= 3.8, < 3.14
#   - pip
#   - (Optional) Docker for Devito containerized environment
#
# ============================================================================

set -e  # Exit on error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Helper functions
print_header() {
    echo -e "${BLUE}============================================================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}============================================================================${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠  $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ  $1${NC}"
}

# ============================================================================
# Main Installation
# ============================================================================

print_header "GeoWorld V2 Phase 10 依赖安装（CPU-only 模式）"

# Step 1: Check Python version
print_info "检查 Python 版本..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
python_major=$(echo $python_version | cut -d. -f1)
python_minor=$(echo $python_version | cut -d. -f2)

if [ "$python_major" -lt 3 ] || ([ "$python_major" -eq 3 ] && [ "$python_minor" -lt 8 ]); then
    print_error "Python 版本必须 >= 3.8，当前版本: $python_version"
    exit 1
fi

if [ "$python_major" -eq 3 ] && [ "$python_minor" -ge 14 ]; then
    print_warning "Python 版本 >= 3.14 可能不兼容 Devito，当前版本: $python_version"
    print_warning "建议使用 Python 3.10-3.12"
fi

print_success "Python 版本: $python_version"

# Step 2: Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    print_warning "虚拟环境未激活！建议激活虚拟环境后再安装"
    read -p "是否继续安装到全局环境? [y/N] " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_info "安装已取消。请先激活虚拟环境："
        print_info "  source .venv/bin/activate  # (从 GeoWorld 根目录)"
        exit 0
    fi
else
    print_success "虚拟环境已激活: $VIRTUAL_ENV"
fi

# Step 3: Upgrade pip
print_info "升级 pip..."
python3 -m pip install --upgrade pip
print_success "pip 已升级"

# Step 4: Install core dependencies
print_header "安装核心依赖包"

echo "安装以下包："
echo "  - pykonal>=0.3.0        (射线追踪)"
echo "  - PyWavelets>=1.4.0     (小波分析)"
echo "  - h5py>=3.7.0           (HDF5 模型文件)"
echo "  - imageio>=2.31.0       (波场动画)"
echo "  - requests              (HTTP 请求)"
echo

python3 -m pip install pykonal>=0.3.0 PyWavelets>=1.4.0 h5py>=3.7.0 imageio>=2.31.0 requests
print_success "核心依赖安装完成"

# Step 5: Install telewavesim
print_header "安装 telewavesim（反射率法）"
print_info "telewavesim 用于一维反射率法正演"

python3 -m pip install telewavesim
print_success "telewavesim 安装完成"

# Step 6: Install optional dependencies
print_header "安装可选依赖"

echo "安装以下包："
echo "  - tqdm         (进度条显示)"
echo "  - pytest       (测试框架)"
echo

python3 -m pip install tqdm pytest
print_success "可选依赖安装完成"

# Step 7: Verify installations
print_header "验证依赖安装"

verify_package() {
    package_name=$1
    import_name=${2:-$1}

    if python3 -c "import $import_name" 2>/dev/null; then
        version=$(python3 -c "import $import_name; print(getattr($import_name, '__version__', 'unknown'))" 2>/dev/null)
        print_success "$package_name ($version)"
        return 0
    else
        print_error "$package_name 安装失败"
        return 1
    fi
}

verify_package "NumPy" "numpy"
verify_package "SciPy" "scipy"
verify_package "Matplotlib" "matplotlib"
verify_package "PyKonal" "pykonal"
verify_package "PyWavelets" "pywt"
verify_package "H5py" "h5py"
verify_package "Imageio" "imageio"
verify_package "telewavesim" "telewavesim"

# Step 8: Docker setup (optional)
print_header "Docker 环境配置（可选）"

if command -v docker &> /dev/null; then
    print_success "Docker 已安装"

    read -p "是否配置 Devito Docker 环境（CPU-only）? [y/N] " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_info "开始构建 Docker 镜像..."
        docker-compose build devito

        if [ $? -eq 0 ]; then
            print_success "Docker 镜像构建成功"
            print_info "使用方法:"
            print_info "  docker-compose run devito bash"
        else
            print_error "Docker 镜像构建失败"
        fi
    fi
else
    print_warning "Docker 未安装，跳过 Docker 配置"
    print_info "如需使用 Docker，请先安装 Docker: https://docs.docker.com/get-docker/"
fi

# Step 9: Summary
print_header "安装总结"

cat <<EOF

✅ Phase 10 核心依赖安装完成（CPU-only 模式）

📦 已安装的包:
   - pykonal        (射线追踪)
   - PyWavelets     (小波分析)
   - h5py           (模型加载)
   - imageio        (波场可视化)
   - telewavesim    (反射率法)
   - tqdm, pytest   (辅助工具)

⚠️  重要提示:
   - 所有计算均为 CPU 模式（无 GPU 加速）
   - 建议模型尺寸 < 500x500（避免计算过载）
   - 大模型（>300x300）计算时间可能 > 1 分钟

🔗 下一步:
   1. 测试依赖: python3 -c "import pykonal; import telewavesim; print('✓ OK')"
   2. 运行测试: make test
   3. 开始开发: Phase 10 工具实现

📚 文档:
   - Phase 10 计划: docs/plan/SEISMIC_FORWARD_TOOLKIT_EXPANSION.md
   - 安装指南: docs/PHASE10_INSTALLATION_GUIDE.md (待创建)

EOF

print_success "安装完成！"

exit 0
