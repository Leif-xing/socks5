#!/bin/bash
# 随机间隔运行调度器脚本（用户空间版本）
# 每次执行后随机等待 8-12 分钟再次执行

# 设置环境变量
export PATH="$HOME/homebrew/bin:$PATH"
export LD_LIBRARY_PATH="$($HOME/homebrew/bin/brew --prefix libpcap)/lib:$LD_LIBRARY_PATH"

WORK_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG_DIR="$WORK_DIR/logs"
mkdir -p "$LOG_DIR"

# 日志文件
LOG_FILE="$LOG_DIR/cron_$(date +%Y%m%d).log"

# 日志格式函数
log_msg() {
    echo "$(date '+%Y-%m-%d %H:%M:%S'),000 [INFO] $1" >> "$LOG_FILE"
}

# 记录开始时间
echo "========================================" >> "$LOG_FILE"
log_msg "调度器启动"

# 切换到工作目录
cd "$WORK_DIR"

# 运行调度器
python3 scripts/scheduler.py --mode once >> "$LOG_FILE" 2>&1
EXIT_CODE=$?

# 记录结束时间
log_msg "调度器结束 (退出码: $EXIT_CODE)"

# 随机等待 20-30 分钟（1200-1800 秒）
RANDOM_DELAY=$((1200 + RANDOM % 601))  # 1200 + (0-600)
log_msg "ASN 间随机延时 $RANDOM_DELAY 秒 ($((RANDOM_DELAY/60)) 分钟)"

sleep $RANDOM_DELAY

# 递归调用自己（无限循环）
exec "$0"
