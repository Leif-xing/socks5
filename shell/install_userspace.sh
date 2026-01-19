#!/bin/bash
# 用户目录安装脚本（适用于精简版 Ubuntu VPS）
# 所有软件安装在 ~/homebrew 目录

set -e

echo "======================================"
echo "代理扫描系统安装脚本（用户目录版本）"
echo "======================================"

# 变量定义
WORK_DIR=$(pwd)
HOME_DIR=~
HOMEBREW_DIR="$HOME_DIR/homebrew"
PYTHON_VERSION="3.12"

echo "[INFO] 工作目录: $WORK_DIR"
echo "[INFO] 用户目录: $HOME_DIR"
echo "[INFO] Homebrew 目录: $HOMEBREW_DIR"

# 1. 安装 Homebrew
echo ""
echo "[1/6] 安装 Homebrew..."
if [ ! -d "$HOMEBREW_DIR" ]; then
    mkdir -p "$HOMEBREW_DIR"
    echo "[INFO] 下载 Homebrew..."
    curl -L https://github.com/Homebrew/brew/tarball/master | tar xz --strip 1 -C "$HOMEBREW_DIR"
    echo "[SUCCESS] Homebrew 下载完成"
else
    echo "[INFO] Homebrew 已存在"
fi

# 设置环境变量
export PATH="$HOMEBREW_DIR/bin:$PATH"

# 更新 .bashrc
if ! grep -q "$HOMEBREW_DIR/bin" ~/.bashrc; then
    echo "[INFO] 添加 Homebrew 到 PATH"
    echo "export PATH=\"$HOMEBREW_DIR/bin:\$PATH\"" >> ~/.bashrc
fi

# 2. 安装 Python
echo ""
echo "[2/6] 安装 Python $PYTHON_VERSION..."
if ! command -v python3 &> /dev/null || ! python3 --version | grep -q "$PYTHON_VERSION"; then
    brew install python@$PYTHON_VERSION
    echo "[SUCCESS] Python $PYTHON_VERSION 安装完成"
else
    echo "[INFO] Python $PYTHON_VERSION 已安装"
fi

# 3. 安装 wget
echo ""
echo "[3/6] 安装 wget..."
if ! command -v wget &> /dev/null; then
    brew install wget
    echo "[SUCCESS] wget 安装完成"
else
    echo "[INFO] wget 已安装"
fi

# 4. 安装 libpcap
echo ""
echo "[4/6] 安装 libpcap..."
brew install libpcap

# 设置 libpcap 环境变量
LIBPCAP_PATH="$HOMEBREW_DIR/opt/libpcap/lib"
export LD_LIBRARY_PATH="$LIBPCAP_PATH:$LD_LIBRARY_PATH"

if ! grep -q "LD_LIBRARY_PATH.*libpcap" ~/.bashrc; then
    echo "[INFO] 添加 libpcap 到 LD_LIBRARY_PATH"
    echo "export LD_LIBRARY_PATH=\"\$(brew --prefix libpcap)/lib:\$LD_LIBRARY_PATH\"" >> ~/.bashrc
fi

echo "[SUCCESS] libpcap 安装完成"

# 5. 安装 Masscan
echo ""
echo "[5/6] 安装 Masscan..."
brew install masscan

# 验证 masscan 安装
if ! command -v masscan &> /dev/null; then
    echo "[ERROR] Masscan 安装失败"
    exit 1
fi

MASSCAN_PATH=$(which masscan)
echo "[SUCCESS] Masscan 已安装: $MASSCAN_PATH"
masscan --version

# 更新 config.json 中的 masscan 路径
if [ -f "config/config.json" ]; then
    echo "[INFO] 更新 config/config.json 中的 masscan 路径..."
    sed -i.bak "s|\"masscan_path\": \".*\"|\"masscan_path\": \"$MASSCAN_PATH\"|" config/config.json
    echo "[SUCCESS] config/config.json 已更新"
fi

# 6. 安装 Python 依赖
echo ""
echo "[6/6] 安装 Python 依赖..."

pip3 install --upgrade pip
if [ -f "requirements.txt" ]; then
    pip3 install -r requirements.txt
else
    pip3 install requests beautifulsoup4 aiohttp
fi

echo "[SUCCESS] Python 依赖安装完成"

# 创建必要的目录
echo ""
echo "[INFO] 创建目录结构..."
mkdir -p cache/cidr
mkdir -p results
mkdir -p logs
mkdir -p temp

echo "[SUCCESS] 目录结构创建完成"

# 设置文件权限
echo ""
echo "[INFO] 设置文件权限..."
chmod +x scripts/scheduler.py 2>/dev/null || true
chmod +x scripts/asn_queue_manager.py 2>/dev/null || true
chmod +x scripts/cidr_fetcher.py 2>/dev/null || true
chmod +x scripts/ubuntu_scanner.py 2>/dev/null || true
chmod +x shell/*.sh 2>/dev/null || true

echo "[SUCCESS] 权限设置完成"

# 完成
echo ""
echo "======================================"
echo "安装完成！"
echo "======================================"
echo ""
echo "环境变量设置:"
echo "  source ~/.bashrc"
echo ""
echo "下一步操作:"
echo "1. 重新加载环境: source ~/.bashrc"
echo "2. 编辑配置文件: nano config/config.json"
echo "3. 检查 ASN 列表: cat config/isp_asn_list.txt"
echo "4. 测试运行: python3 scripts/scheduler.py --mode once"
echo "5. 设置定时任务: ./shell/setup_cron_userspace.sh"
echo ""
echo "重要路径:"
echo "  Homebrew: $HOMEBREW_DIR"
echo "  Masscan: $MASSCAN_PATH"
echo "  Python: $(which python3)"
echo ""
