#!/bin/bash
# 调度器管理脚本（随机间隔模式）

set -e

WORK_DIR=$(pwd)
RUN_SCRIPT="$WORK_DIR/shell/run_scheduler_random.sh"
PID_FILE="$WORK_DIR/shell/scheduler_random.pid"

# 函数：显示使用说明
show_usage() {
    echo "用法: $0 [start|stop|restart|status]"
    echo ""
    echo "命令:"
    echo "  start   - 启动调度器"
    echo "  stop    - 停止调度器"
    echo "  restart - 重启调度器"
    echo "  status  - 查看调度器状态"
    echo ""
    echo "无参数时进入交互模式"
}

# 函数：检查调度器是否运行
is_running() {
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p "$PID" > /dev/null 2>&1; then
            return 0
        fi
    fi
    return 1
}

# 函数：启动调度器
start_scheduler() {
    if is_running; then
        PID=$(cat "$PID_FILE")
        echo "[WARNING] 调度器已在运行 (PID: $PID)"
        return 1
    fi
    
    # 验证文件存在
    if [ ! -f "$RUN_SCRIPT" ]; then
        echo "[ERROR] 运行脚本不存在: $RUN_SCRIPT"
        return 1
    fi
    
    # 设置执行权限
    chmod +x "$RUN_SCRIPT"
    
    # 启动
    echo "[INFO] 启动调度器..."
    nohup "$RUN_SCRIPT" > /dev/null 2>&1 &
    NEW_PID=$!
    echo $NEW_PID > "$PID_FILE"
    
    sleep 2
    
    if is_running; then
        echo "[SUCCESS] 调度器已启动 (PID: $NEW_PID)"
        echo ""
        echo "管理命令:"
        echo "  查看日志: tail -f logs/cron_\$(date +%Y%m%d).log"
        echo "  查看状态: $0 status"
        echo "  停止运行: $0 stop"
        return 0
    else
        echo "[ERROR] 调度器启动失败"
        return 1
    fi
}

# 函数：停止调度器
stop_scheduler() {
    if ! is_running; then
        echo "[INFO] 调度器未运行"
        rm -f "$PID_FILE"
        return 0
    fi
    
    PID=$(cat "$PID_FILE")
    echo "[INFO] 停止调度器 (PID: $PID)..."
    
    kill "$PID" 2>/dev/null
    
    # 等待进程结束
    for i in {1..10}; do
        if ! ps -p "$PID" > /dev/null 2>&1; then
            echo "[SUCCESS] 调度器已停止"
            rm -f "$PID_FILE"
            return 0
        fi
        sleep 1
    done
    
    # 强制终止
    echo "[WARNING] 进程未响应，强制终止..."
    kill -9 "$PID" 2>/dev/null
    rm -f "$PID_FILE"
    echo "[SUCCESS] 调度器已强制停止"
    return 0
}

# 函数：重启调度器
restart_scheduler() {
    echo "[INFO] 重启调度器..."
    stop_scheduler
    sleep 2
    start_scheduler
}

# 函数：显示状态
show_status() {
    echo "======================================"
    echo "调度器状态"
    echo "======================================"
    
    if is_running; then
        PID=$(cat "$PID_FILE")
        echo "状态: 运行中"
        echo "PID: $PID"
        echo ""
        
        # 显示进程信息
        echo "进程信息:"
        ps -p "$PID" -o pid,etime,cmd 2>/dev/null || echo "无法获取进程信息"
        
        echo ""
        echo "最新日志:"
        LOG_FILE="logs/cron_$(date +%Y%m%d).log"
        if [ -f "$LOG_FILE" ]; then
            tail -n 5 "$LOG_FILE"
        else
            echo "日志文件不存在"
        fi
    else
        echo "状态: 未运行"
        if [ -f "$PID_FILE" ]; then
            echo "(发现残留 PID 文件，已过期)"
            rm -f "$PID_FILE"
        fi
    fi
    
    echo "======================================"
}

# 函数：交互模式
interactive_mode() {
    echo "======================================"
    echo "调度器管理（随机间隔模式）"
    echo "======================================"
    echo ""
    echo "随机间隔说明："
    echo "• 每个 ASN 执行后随机等待 20-30 分钟"
    echo "• 每个 Part 之间随机等待 5-8 分钟"
    echo "• 扫描后等待 3-5 秒再验证"
    echo ""
    
    # 显示当前状态
    if is_running; then
        PID=$(cat "$PID_FILE")
        echo "当前状态: 运行中 (PID: $PID)"
    else
        echo "当前状态: 未运行"
    fi
    
    echo ""
    echo "请选择操作:"
    echo "1. 启动调度器"
    echo "2. 停止调度器"
    echo "3. 重启调度器"
    echo "4. 查看状态"
    echo "5. 退出"
    echo ""
    
    read -p "请选择 [1-5]: " choice
    
    case $choice in
        1)
            start_scheduler
            ;;
        2)
            stop_scheduler
            ;;
        3)
            restart_scheduler
            ;;
        4)
            show_status
            ;;
        5)
            echo "退出"
            exit 0
            ;;
        *)
            echo "[ERROR] 无效选择"
            exit 1
            ;;
    esac
}

# 主逻辑
case "${1:-}" in
    start)
        start_scheduler
        ;;
    stop)
        stop_scheduler
        ;;
    restart)
        restart_scheduler
        ;;
    status)
        show_status
        ;;
    -h|--help)
        show_usage
        ;;
    "")
        interactive_mode
        ;;
    *)
        echo "[ERROR] 未知命令: $1"
        show_usage
        exit 1
        ;;
esac
