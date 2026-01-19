#!/bin/bash
# Ubuntu 系统安装和部署脚本

set -e

echo "======================================"
echo "代理扫描系统安装脚本"
echo "======================================"

# 检查是否为 root 权限
if [ "$EUID" -ne 0 ]; then 
    echo "[ERROR] 请使用 sudo 运行此脚本"
    exit 1
fi

# 获取实际用户（非 root）
REAL_USER=${SUDO_USER:-$USER}
REAL_HOME=$(eval echo ~$REAL_USER)
WORK_DIR=$(pwd)

echo "[INFO] 工作目录: $WORK_DIR"
echo "[INFO] 用户: $REAL_USER"

# 1. 更新系统包
echo ""
echo "[1/6] 更新系统包..."
apt update

# 2. 安装系统依赖
echo ""
echo "[2/6] 安装系统依赖..."
apt install -y \
    python3 \
    python3-pip \
    python3-venv \
    masscan \
    libpcap-dev \
    libpcap0.8 \
    git

# 验证 masscan 安装
if ! command -v masscan &> /dev/null; then
    echo "[ERROR] Masscan 安装失败"
    exit 1
fi

echo "[SUCCESS] Masscan 已安装: $(masscan --version | head -n 1)"

# 3. 安装 Python 依赖
echo ""
echo "[3/6] 安装 Python 依赖..."
sudo -u $REAL_USER pip3 install --upgrade pip
if [ -f "requirements.txt" ]; then
    sudo -u $REAL_USER pip3 install -r requirements.txt
else
    sudo -u $REAL_USER pip3 install requests beautifulsoup4 aiohttp
fi

echo "[SUCCESS] Python 依赖安装完成"

# 4. 创建必要的目录
echo ""
echo "[4/6] 创建目录结构..."
sudo -u $REAL_USER mkdir -p cache/cidr
sudo -u $REAL_USER mkdir -p results
sudo -u $REAL_USER mkdir -p logs
sudo -u $REAL_USER mkdir -p temp

echo "[SUCCESS] 目录结构创建完成"

# 5. 设置文件权限
echo ""
echo "[5/6] 设置文件权限..."
chmod +x scripts/scheduler.py
chmod +x scripts/asn_queue_manager.py
chmod +x scripts/cidr_fetcher.py
chmod +x scripts/ubuntu_scanner.py
chmod +x shell/*.sh

chown -R $REAL_USER:$REAL_USER "$WORK_DIR"

echo "[SUCCESS] 权限设置完成"

# 完成
echo ""
echo "======================================"
echo "安装完成！"
echo "======================================"
echo ""
echo "下一步操作:"
echo "1. 编辑配置文件: nano config/config.json"
echo "2. 检查 ASN 列表: cat config/isp_asn_list.txt"
echo "3. 测试运行: python3 scripts/scheduler.py --mode once"
echo "4. 设置定时任务: sudo ./shell/setup_cron.sh"
echo ""
