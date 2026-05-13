"""
数据库初始化脚本
用于创建 SQLite 数据库和表结构，注册数据网关
"""

import os
import sqlite3
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_database(db_path: str = "/data/database/vnpy.db"):
    """
    创建 SQLite 数据库和表结构

    Args:
        db_path: 数据库文件路径
    """
    # 确保目录存在
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    logger.info(f"Creating database at: {db_path}")

    # 创建日线行情表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS daily (
            ts_code TEXT,
            trade_date TEXT,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            pre_close REAL,
            change REAL,
            pct_chg REAL,
            vol REAL,
            amount REAL,
            PRIMARY KEY (ts_code, trade_date)
        )
    """)
    logger.info("Created table: daily")

    # 创建分钟线行情表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS minute (
            ts_code TEXT,
            trade_time TEXT,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            vol REAL,
            amount REAL,
            PRIMARY KEY (ts_code, trade_time)
        )
    """)
    logger.info("Created table: minute")

    # 创建股票基本信息表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_basic (
            ts_code TEXT PRIMARY KEY,
            symbol TEXT,
            name TEXT,
            area TEXT,
            industry TEXT,
            fullname TEXT,
            enname TEXT,
            cnspell TEXT,
            market TEXT,
            exchange TEXT,
            curr_type TEXT,
            list_status TEXT,
            list_date TEXT,
            delist_date TEXT,
            is_hs TEXT
        )
    """)
    logger.info("Created table: stock_basic")

    # 创建指数日线行情表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS index_daily (
            ts_code TEXT,
            trade_date TEXT,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            pre_close REAL,
            change REAL,
            pct_chg REAL,
            vol REAL,
            amount REAL,
            PRIMARY KEY (ts_code, trade_date)
        )
    """)
    logger.info("Created table: index_daily")

    # 创建 Tick 数据表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tick (
            ts_code TEXT,
            trade_time TEXT,
            price REAL,
            volume REAL,
            amount REAL,
            bid_price REAL,
            ask_price REAL,
            bid_volume REAL,
            ask_volume REAL,
            PRIMARY KEY (ts_code, trade_time)
        )
    """)
    logger.info("Created table: tick")

    # 创建合约信息表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS contract (
            symbol TEXT PRIMARY KEY,
            exchange TEXT,
            name TEXT,
            type TEXT,
            size INTEGER,
            pricetick REAL,
            min_volume INTEGER
        )
    """)
    logger.info("Created table: contract")

    # 创建订单记录表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            orderid TEXT PRIMARY KEY,
            symbol TEXT,
            exchange TEXT,
            direction TEXT,
            offset TEXT,
            price REAL,
            volume INTEGER,
            traded INTEGER,
            status TEXT,
            datetime TEXT
        )
    """)
    logger.info("Created table: orders")

    # 创建成交记录表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            tradeid TEXT PRIMARY KEY,
            orderid TEXT,
            symbol TEXT,
            exchange TEXT,
            direction TEXT,
            offset TEXT,
            price REAL,
            volume INTEGER,
            datetime TEXT
        )
    """)
    logger.info("Created table: trades")

    # 创建索引以提高查询性能
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_daily_date ON daily(trade_date)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_daily_code ON daily(ts_code)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_minute_time ON minute(trade_time)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_tick_time ON tick(trade_time)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_datetime ON orders(datetime)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_trades_datetime ON trades(datetime)")

    logger.info("Created indexes for better query performance")

    conn.commit()
    conn.close()

    logger.info(f"Database initialization completed: {db_path}")
    return db_path

def register_data_gateway(db_path: str = "/data/database/vnpy.db"):
    """
    注册数据网关配置

    Args:
        db_path: 数据库文件路径
    """
    config = {
        "database": {
            "type": "sqlite",
            "path": db_path
        },
        "datafeed": {
            "name": "tushare",
            "token": os.getenv("TUSHARE_TOKEN", "")
        }
    }

    config_path = "/app/config/database_config.json"
    import json
    os.makedirs(os.path.dirname(config_path), exist_ok=True)

    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=4, ensure_ascii=False)

    logger.info(f"Data gateway config saved to: {config_path}")
    return config_path

def check_database(db_path: str = "/data/database/vnpy.db"):
    """
    检查数据库状态

    Args:
        db_path: 数据库文件路径
    """
    if not os.path.exists(db_path):
        logger.warning(f"Database not found: {db_path}")
        return False

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 获取所有表
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()

    logger.info(f"Database: {db_path}")
    logger.info(f"Tables: {len(tables)}")

    for table in tables:
        table_name = table[0]
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()[0]
        logger.info(f"  - {table_name}: {count} records")

    conn.close()
    return True

def main():
    """主函数"""
    db_path = os.getenv('DATABASE_PATH', '/data/database/vnpy.db')

    logger.info("=" * 50)
    logger.info("VNPy Database Initialization")
    logger.info("=" * 50)

    # 创建数据库
    db_path = create_database(db_path)

    # 注册数据网关
    register_data_gateway(db_path)

    # 检查数据库
    check_database(db_path)

    logger.info("=" * 50)
    logger.info("Initialization completed successfully")
    logger.info("=" * 50)

if __name__ == '__main__':
    main()
