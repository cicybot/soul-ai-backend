#!/bin/bash

# Redis One-Key Install and Start Script
# Password: 123456

set -e

echo "🚀 Installing and starting Redis..."

# Check if Redis is already installed
if command -v redis-server &> /dev/null; then
    echo "✅ Redis is already installed"
else
    echo "📦 Installing Redis..."
    
    # Detect OS and install Redis
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        if command -v apt-get &> /dev/null; then
            # Ubuntu/Debian
            sudo apt-get update
            sudo apt-get install -y redis-server
        elif command -v yum &> /dev/null; then
            # CentOS/RHEL
            sudo yum install -y epel-release
            sudo yum install -y redis
        elif command -v dnf &> /dev/null; then
            # Fedora
            sudo dnf install -y redis
        else
            echo "❌ Unsupported Linux distribution"
            exit 1
        fi
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        if command -v brew &> /dev/null; then
            brew install redis
        else
            echo "❌ Please install Homebrew first: https://brew.sh/"
            exit 1
        fi
    else
        echo "❌ Unsupported operating system: $OSTYPE"
        exit 1
    fi
fi

# Configure Redis with password
echo "🔧 Configuring Redis password..."
REDIS_CONF="/etc/redis/redis.conf"

if [[ -f "$REDIS_CONF" ]]; then
    # Backup original config
    sudo cp "$REDIS_CONF" "$REDIS_CONF.backup"
    
    # Set password
    sudo sed -i 's/^# requirepass .*/requirepass 123456/' "$REDIS_CONF"
    sudo sed -i '/^requirepass /!s/^# requirepass .*/requirepass 123456/' "$REDIS_CONF"
    
    # If no requirepass line exists, add it
    if ! grep -q "^requirepass" "$REDIS_CONF"; then
        echo "requirepass 123456" | sudo tee -a "$REDIS_CONF" > /dev/null
    fi
    
    # Allow external connections
    sudo sed -i 's/^bind 127.0.0.1 ::1/# bind 127.0.0.1 ::1/' "$REDIS_CONF"
    sudo sed -i 's/^protected-mode yes/protected-mode no/' "$REDIS_CONF"
else
    echo "❌ Redis configuration file not found at $REDIS_CONF"
    exit 1
fi

# Create logs directory
echo "📁 Creating logs directory..."
mkdir -p ~/logs

# Stop existing Redis service if running
echo "🛑 Stopping existing Redis service..."
if command -v systemctl &> /dev/null && sudo systemctl is-active redis &> /dev/null; then
    sudo systemctl stop redis
    sudo systemctl disable redis
elif command -v service &> /dev/null; then
    sudo service redis-server stop
elif command -v brew &> /dev/null; then
    brew services stop redis
fi

# Start Redis with nohup
echo "🚀 Starting Redis with nohup..."
nohup redis-server "$REDIS_CONF" >> ~/logs/redis.log 2>&1 &

# Verify Redis is running
echo "🔍 Verifying Redis installation..."
sleep 2

if pgrep redis-server > /dev/null; then
    echo "✅ Redis is running successfully!"
    echo ""
    echo "📋 Connection Details:"
    echo "   Host: localhost (or 0.0.0.0 for external access)"
    echo "   Port: 6379"
    echo "   Password: 123456"
    echo ""
    echo "🧪 Test connection:"
    echo "   redis-cli -a 123456 ping"
    echo ""
    echo "🔧 Management Commands:"
    echo "   Stop: pkill redis-server"
    echo "   Restart: pkill redis-server && nohup redis-server \"$REDIS_CONF\" >> ~/logs/redis.log 2>&1 &"
    echo "   Logs: tail -f ~/logs/redis.log"
    echo "   Status: ps aux | grep redis-server"
else
    echo "❌ Redis failed to start"
    exit 1
fi