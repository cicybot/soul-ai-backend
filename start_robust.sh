#!/bin/bash

# --- 基础配置 ---
APP_NAME="soul-ai-backend"
LOG_DIR="$HOME/log"
STDOUT_LOG="$LOG_DIR/$APP_NAME.log"
STDERR_LOG="$LOG_DIR/$APP_NAME-error.log"
DEFAULT_PORT=8103
PORT=${1:-$DEFAULT_PORT}  # 支持参数自定义端口
START_CMD="uvicorn main:app --host 0.0.0.0 --port $PORT"  # FastAPI 启动命令

mkdir -p "$LOG_DIR"

function cleanup_port() {
    local target_port=$1
    local pid=$(lsof -t -i:$target_port 2>/dev/null)
    if [ -n "$pid" ]; then
        echo "⚠️ 端口 $target_port 被占用 (PID: $pid)，正在强制清理..."
        kill -9 $pid 2>/dev/null || true
        sleep 1
    fi
}

function start_service() {
    echo "🏗️ 正在启动服务，端口: $PORT..."
    # 清空旧的错误日志以便重新检测
    > "$STDERR_LOG"
    
    nohup $START_CMD > "$STDOUT_LOG" 2> "$STDERR_LOG" &
    local new_pid=$!
    echo $new_pid
}

function check_and_fix() {
    local retry_count=0
    local max_retries=3

    while [ $retry_count -lt $max_retries ]; do
        sleep 3  # 等待应用完成初始化
        
        if [ -s "$STDERR_LOG" ]; then
            echo "🚨 检测到启动错误！内容如下："
            cat "$STDERR_LOG"
            
            # --- 自动修复逻辑示例 ---
            ERROR_MSG=$(cat "$STDERR_LOG")
            if [[ "$ERROR_MSG" == *"Address already in use"* ]] || [[ "$ERROR_MSG" == *"EADDRINUSE"* ]]; then
                echo "🔧 发现端口冲突，尝试二次清理..."
                cleanup_port $PORT
            elif [[ "$ERROR_MSG" == *"ModuleNotFoundError"* ]] || [[ "$ERROR_MSG" == *"No module named"* ]]; then
                echo "🔧 发现依赖缺失，正在尝试修复 (pip install -r requirements.txt)..."
                pip install -r requirements.txt
            elif [[ "$ERROR_MSG" == *"redis"* ]] && [[ "$ERROR_MSG" == *"Connection"* ]]; then
                echo "🔧 发现 Redis 连接问题，检查 Redis 服务..."
                if ! pgrep redis-server > /dev/null; then
                    echo "🔧 启动 Redis 服务..."
                    nohup redis-server --requirepass pwd123456 >> "$LOG_DIR/redis.log" 2>&1 &
                    sleep 2
                fi
            else
                echo "❌ 无法自动识别的错误，请人工介入。"
                return 1
            fi
            
            echo "🔄 正在尝试重新启动 (尝试第 $((retry_count+1)) 次)..."
            start_service > /dev/null
            ((retry_count++))
        else
            echo "✅ 服务启动成功，无错误输出。"
            truncate -s 0 "$STDERR_LOG" 2>/dev/null || true  # 确保 error log 最终为空
            return 0
        fi
    done
    return 1
}

# --- 执行流程 ---
cleanup_port $PORT
SERVICE_PID=$(start_service)

if check_and_fix; then
    echo "--------------------------------------"
    echo "🚀 FastAPI 服务已就绪！"
    echo "📍 Port: $PORT"
    echo "🆔 PID: $(lsof -t -i:$PORT 2>/dev/null)"
    echo "📄 日志流: tail -f $STDOUT_LOG"
    echo "🌐 API 文档: http://localhost:$PORT/docs"
    echo "--------------------------------------"
else
    echo "❌ 服务启动失败，请检查 $STDERR_LOG"
    exit 1
fi