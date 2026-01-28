#!/bin/bash

# Soul AI Backend Start Script
# Auto-repair and robust startup with error detection
# Author: Senior DevOps Engineer
# Version: 1.0

set -e  # Exit on any error

# Configuration
DEFAULT_PORT=8103
LOG_DIR="$HOME/log"
APP_LOG="$LOG_DIR/soul-ai-backend.log"
ERROR_LOG="$LOG_DIR/soul-ai-backend-error.log"
MAX_RETRIES=3
RETRY_DELAY=2

# Parse command line arguments
PORT=${1:-$DEFAULT_PORT}
RELOAD_MODE=${2:-false}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $1"
}

# Create log directory
create_log_dir() {
    if [ ! -d "$LOG_DIR" ]; then
        log_info "Creating log directory: $LOG_DIR"
        mkdir -p "$LOG_DIR"
    fi
}

# Check if port is occupied and kill process
check_and_kill_port() {
    local port=$1
    log_info "Checking port $port..."
    
    # Find PID using the port
    local pid=$(lsof -ti:$port 2>/dev/null)
    
    if [ -n "$pid" ]; then
        log_warning "Port $port is occupied by PID: $pid"
        log_info "Killing process $pid..."
        kill -9 $pid 2>/dev/null || true
        sleep 1
        
        # Verify port is free
        local check_pid=$(lsof -ti:$port 2>/dev/null)
        if [ -n "$check_pid" ]; then
            log_error "Failed to kill process on port $port"
            return 1
        else
            log_success "Port $port is now free"
        fi
    else
        log_info "Port $port is available"
    fi
    return 0
}

# Check error log and analyze for auto-repair
analyze_and_fix_errors() {
    if [ ! -f "$ERROR_LOG" ] || [ ! -s "$ERROR_LOG" ]; then
        log_info "No errors found in error log"
        return 0
    fi
    
    log_warning "Errors detected in error log, analyzing..."
    local error_content=$(cat "$ERROR_LOG")
    log_error "Error content:"
    echo "$error_content"
    
    # Common error patterns and fixes
    if echo "$error_content" | grep -q "ModuleNotFoundError"; then
        log_info "Detected missing module error, installing dependencies..."
        pip install -r requirements.txt 2>/dev/null || {
            log_error "Failed to install dependencies"
            return 1
        }
    elif echo "$error_content" | grep -q "Permission denied"; then
        log_info "Detected permission error, fixing file permissions..."
        chmod +x *.py 2>/dev/null || true
    elif echo "$error_content" | grep -q "Address already in use"; then
        log_info "Port conflict detected, ensuring port is free..."
        check_and_kill_port $PORT
    elif echo "$error_content" | grep -q "redis"; then
        log_info "Redis-related error detected, checking Redis service..."
        if ! pgrep redis-server > /dev/null; then
            log_info "Starting Redis service..."
            nohup redis-server --requirepass pwd123456 >> "$LOG_DIR/redis.log" 2>&1 &
            sleep 2
        fi
    fi
    
    # Clear error log for next attempt
    > "$ERROR_LOG"
    return 0
}

# Start the API server
start_server() {
    local attempt=1
    
    while [ $attempt -le $MAX_RETRIES ]; do
        log_info "Starting server (attempt $attempt/$MAX_RETRIES)..."
        
        # Clear logs for fresh start
        > "$APP_LOG"
        > "$ERROR_LOG"
        
        # Determine startup command
        local start_cmd=""
        if [ "$RELOAD_MODE" = "true" ]; then
            log_info "Starting in reload (hot-reload) mode"
            start_cmd="uvicorn main:app --host 0.0.0.0 --port $PORT --reload"
        else
            log_info "Starting in normal mode"
            start_cmd="uvicorn main:app --host 0.0.0.0 --port $PORT"
        fi
        
        # Start server with nohup
        log_info "Executing: $start_cmd"
        nohup bash -c "$start_cmd" >> "$APP_LOG" 2>> "$ERROR_LOG" &
        local server_pid=$!
        
        log_info "Server started with PID: $server_pid"
        
        # Wait for startup and check for errors
        sleep 3
        
        # Check if process is still running
        if ! kill -0 $server_pid 2>/dev/null; then
            log_error "Server process died immediately"
            analyze_and_fix_errors
            attempt=$((attempt + 1))
            sleep $RETRY_DELAY
            continue
        fi
        
        # Check for errors in log
        if [ -s "$ERROR_LOG" ]; then
            log_error "Server started but produced errors"
            analyze_and_fix_errors
            kill $server_pid 2>/dev/null || true
            attempt=$((attempt + 1))
            sleep $RETRY_DELAY
            continue
        fi
        
        # Verify port is listening
        sleep 2
        local listening_pid=$(lsof -ti:$PORT 2>/dev/null)
        if [ -n "$listening_pid" ]; then
            log_success "Server is successfully listening on port $PORT"
            log_success "PID: $listening_pid"
            return 0
        else
            log_error "Server failed to bind to port $PORT"
            analyze_and_fix_errors
            kill $server_pid 2>/dev/null || true
            attempt=$((attempt + 1))
            sleep $RETRY_DELAY
        fi
    done
    
    log_error "Failed to start server after $MAX_RETRIES attempts"
    return 1
}

# Verify server is running
verify_server() {
    local pid=$(lsof -ti:$PORT 2>/dev/null)
    if [ -n "$pid" ]; then
        log_success "✅ Server verification successful"
        log_success "📋 Service Details:"
        log_success "   Port: $PORT"
        log_success "   PID: $pid"
        log_success "   Logs: $APP_LOG"
        log_success "   Errors: $ERROR_LOG"
        log_info "🔧 Management Commands:"
        log_info "   Stop: kill $pid"
        log_info "   View logs: tail -f $APP_LOG"
        log_info "   View errors: tail -f $ERROR_LOG"
        log_info "   Restart: $0 $PORT $RELOAD_MODE"
        return 0
    else
        log_error "❌ Server verification failed - not listening on port $PORT"
        return 1
    fi
}

# Main execution
main() {
    log_info "🚀 Soul AI Backend Startup Script"
    log_info "=================================="
    log_info "Port: $PORT"
    log_info "Reload Mode: $RELOAD_MODE"
    
    # Create log directory
    create_log_dir
    
    # Check and kill existing process on port
    if ! check_and_kill_port $PORT; then
        log_error "Failed to prepare port $PORT"
        exit 1
    fi
    
    # Start server with auto-repair
    if start_server; then
        # Verify server is running
        if verify_server; then
            log_success "🎉 Startup completed successfully!"
            exit 0
        else
            log_error "❌ Startup failed - verification error"
            exit 1
        fi
    else
        log_error "❌ Startup failed - could not start server"
        exit 1
    fi
}

# Handle script interruption
trap 'log_warning "Script interrupted"; exit 1' INT TERM

# Execute main function
main "$@"