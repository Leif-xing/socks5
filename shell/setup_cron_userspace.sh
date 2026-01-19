#!/bin/bash
# 设置 Cron 定时任务（用户目录版本）

set -e

echo "======================================"
echo "设置 Cron 定时任务（用户空间）"
echo "======================================"

WORK_DIR=$(pwd)
HOME_DIR=~
HOMEBREW_DIR="$HOME_DIR/homebrew"
SCHEDULER_SCRIPT="$WORK_DIR/scripts/scheduler.py"

# 验证文件存在
if [ ! -f "$SCHEDULER_SCRIPT" ]; then
    echo "[ERROR] 调度器脚本不存在: $SCHEDULER_SCRIPT"
    exit 1
fi

# 创建 cron 任务脚本
CRON_SCRIPT="$WORK_DIR/run_scheduler.sh"

echo "[INFO] 创建 Cron 任务脚本: $CRON_SCRIPT"

cat > "$CRON_SCRIPT" << 'EOF'
#!/bin/bash
# 自动生成的调度器运行脚本（用户空间版本）

# 设置环境变量
export PATH="$HOME/homebrew/bin:$PATH"
export LD_LIBRARY_PATH="$($HOME/homebrew/bin/brew --prefix libpcap)/lib:$LD_LIBRARY_PATH"

EOF

# 添加工作目录变量
echo "WORK_DIR=\"$WORK_DIR\"" >> "$CRON_SCRIPT"

cat >> "$CRON_SCRIPT" << 'EOF'

# 切换到工作目录
cd "$WORK_DIR"

# 运行调度器
python3 scripts/scheduler.py --mode once >> logs/cron_$(date +%Y%m%d).log 2>&1
EOF

chmod +x "$CRON_SCRIPT"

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
        echo "1. 编辑 crontab: crontab -e"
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
if crontab -l 2>/dev/null | grep -q "$CRON_SCRIPT"; then
    echo "[WARNING] Cron 任务已存在，正在移除旧任务..."
    crontab -l 2>/dev/null | grep -v "$CRON_SCRIPT" | crontab -
fi

# 添加新任务
(crontab -l 2>/dev/null; echo "$CRON_SCHEDULE $CRON_SCRIPT") | crontab -

echo "[SUCCESS] Cron 任务添加成功"

# 显示当前的 crontab
echo ""
echo "======================================"
echo "当前的 Crontab 配置"
echo "======================================"
crontab -l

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
echo "  查看 crontab: crontab -l"
echo "  编辑 crontab: crontab -e"
echo "  查看日志: tail -f logs/cron_\$(date +%Y%m%d).log"
echo ""
