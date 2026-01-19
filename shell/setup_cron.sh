#!/bin/bash
# 设置 Cron 定时任务

set -e

echo "======================================"
echo "设置 Cron 定时任务"
echo "======================================"

# 检查是否为 root 权限
if [ "$EUID" -ne 0 ]; then 
    echo "[ERROR] 请使用 sudo 运行此脚本"
    exit 1
fi

# 获取实际用户
REAL_USER=${SUDO_USER:-$USER}
WORK_DIR=$(pwd)
SCHEDULER_SCRIPT="$WORK_DIR/scripts/scheduler.py"

# 验证文件存在
if [ ! -f "$SCHEDULER_SCRIPT" ]; then
    echo "[ERROR] 调度器脚本不存在: $SCHEDULER_SCRIPT"
    exit 1
fi

# 创建 cron 任务脚本
CRON_SCRIPT="$WORK_DIR/run_scheduler.sh"

echo "[INFO] 创建 Cron 任务脚本: $CRON_SCRIPT"

cat > "$CRON_SCRIPT" << EOF
#!/bin/bash
# 自动生成的调度器运行脚本

cd "$WORK_DIR"
python3 scripts/scheduler.py --mode once >> logs/cron_\$(date +\%Y\%m\%d).log 2>&1
EOF

chmod +x "$CRON_SCRIPT"
chown $REAL_USER:$REAL_USER "$CRON_SCRIPT"

echo "[SUCCESS] Cron 脚本创建完成"

# 显示 cron 任务配置
echo ""
echo "======================================"
echo "Cron 任务配置选项"
echo "======================================"
echo "1. 每小时执行一次（推荐）"
echo "2. 每 2 小时执行一次"
echo "3. 每 6 小时执行一次"
echo "4. 每天凌晨 2 点执行"
echo "5. 自定义"
echo "6. 取消，手动配置"
echo ""

read -p "请选择 [1-6，默认 1]: " choice
choice=${choice:-1}

case $choice in
    1)
        CRON_SCHEDULE="0 * * * *"
        CRON_DESC="每小时执行一次"
        ;;
    2)
        CRON_SCHEDULE="0 */2 * * *"
        CRON_DESC="每 2 小时执行一次"
        ;;
    3)
        CRON_SCHEDULE="0 */6 * * *"
        CRON_DESC="每 6 小时执行一次"
        ;;
    4)
        CRON_SCHEDULE="0 2 * * *"
        CRON_DESC="每天凌晨 2 点执行"
        ;;
    5)
        read -p "请输入 Cron 表达式（如 0 * * * *）: " CRON_SCHEDULE
        CRON_DESC="自定义: $CRON_SCHEDULE"
        ;;
    6)
        echo "[INFO] 取消自动配置"
        echo ""
        echo "手动配置方法:"
        echo "1. 编辑 crontab: sudo crontab -e -u $REAL_USER"
        echo "2. 添加以下行:"
        echo "   0 * * * * $CRON_SCRIPT"
        echo ""
        exit 0
        ;;
    *)
        echo "[ERROR] 无效选择"
        exit 1
        ;;
esac

# 添加到 crontab
echo ""
echo "[INFO] 添加 Cron 任务: $CRON_DESC"
echo "[INFO] Cron 表达式: $CRON_SCHEDULE"

# 检查是否已存在相同的任务
if sudo -u $REAL_USER crontab -l 2>/dev/null | grep -q "$CRON_SCRIPT"; then
    echo "[WARNING] Cron 任务已存在，正在移除旧任务..."
    sudo -u $REAL_USER crontab -l 2>/dev/null | grep -v "$CRON_SCRIPT" | sudo -u $REAL_USER crontab -
fi

# 添加新任务
(sudo -u $REAL_USER crontab -l 2>/dev/null; echo "$CRON_SCHEDULE $CRON_SCRIPT") | sudo -u $REAL_USER crontab -

echo "[SUCCESS] Cron 任务添加成功"

# 显示当前的 crontab
echo ""
echo "======================================"
echo "当前的 Crontab 配置"
echo "======================================"
sudo -u $REAL_USER crontab -l

echo ""
echo "======================================"
echo "设置完成！"
echo "======================================"
echo ""
echo "任务信息:"
echo "  执行时间: $CRON_DESC"
echo "  执行脚本: $CRON_SCRIPT"
echo "  日志目录: $WORK_DIR/logs/"
echo ""
echo "管理命令:"
echo "  查看 crontab: sudo crontab -l -u $REAL_USER"
echo "  编辑 crontab: sudo crontab -e -u $REAL_USER"
echo "  查看日志: tail -f logs/cron_\$(date +%Y%m%d).log"
echo ""
