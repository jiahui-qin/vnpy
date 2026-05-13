#!/bin/bash
set -e

echo "=========================================="
echo "VNPy Docker ARM64 Container Starting..."
echo "=========================================="

# 配置时区
export TZ=${TZ:-Asia/Shanghai}
ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

echo "Timezone set to: $TZ"

# 初始化数据库目录
if [ ! -d "/data/database" ]; then
    echo "Creating database directory..."
    mkdir -p /data/database
    chown -R vnpy:vnpy /data
fi

# 初始化日志目录
if [ ! -d "/data/logs" ]; then
    echo "Creating logs directory..."
    mkdir -p /data/logs
    chown -R vnpy:vnpy /data
fi

echo "Data directory: /data"
echo "Database directory: /data/database"
echo "Logs directory: /data/logs"

# 检查环境变量
echo "=========================================="
echo "Environment Configuration:"
echo "RPC_PORT: ${RPC_PORT:-5555}"
echo "TUSHARE_TOKEN: ${TUSHARE_TOKEN:+"[SET]"}"
echo "SMTP_HOST: ${SMTP_HOST:-"[NOT SET]"}"
echo "ALERT_EMAIL: ${ALERT_EMAIL:-"[NOT SET]"}"
echo "=========================================="

# 切换到工作目录
cd /app

echo "Starting RPC service on port ${RPC_PORT:-5555}..."

# 启动 RPC 服务（已经以 vnpy 用户运行）
exec python scripts/run_rpc.py \
    --rpc-port ${RPC_PORT:-5555} \
    --config config/rpc_config.json
