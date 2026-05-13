"""
Tushare 数据采集脚本
用于采集 A 股市场的历史数据和实时行情，存储到 SQLite 数据库
"""

import os
import time
import logging
from datetime import datetime, timedelta
from typing import List, Optional
import pandas as pd
import tushare as ts

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/data/logs/data_collector.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class DataCollector:
    """Tushare 数据采集器"""

    def __init__(self, token: str, db_path: str = "/data/database/vnpy.db"):
        """
        初始化数据采集器

        Args:
            token: Tushare API Token
            db_path: SQLite 数据库路径
        """
        self.token = token
        self.db_path = db_path
        self.pro = ts.pro_api(token)
        logger.info(f"DataCollector initialized with db_path: {db_path}")

    def init_database(self):
        """初始化数据库表结构"""
        import sqlite3
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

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

        conn.commit()
        conn.close()
        logger.info("Database initialized successfully")

    def get_stock_list(self) -> List[str]:
        """
        获取 A 股股票列表

        Returns:
            股票代码列表
        """
        try:
            df = self.pro.stock_basic(exchange='', list_status='L', fields='ts_code')
            stock_list = df['ts_code'].tolist()
            logger.info(f"Got {len(stock_list)} stocks")
            return stock_list
        except Exception as e:
            logger.error(f"Failed to get stock list: {e}")
            return []

    def get_index_list(self) -> List[str]:
        """
        获取主要指数列表

        Returns:
            指数代码列表
        """
        # 主要指数代码
        indices = [
            '000300.SH',  # 沪深300
            '000905.SH',  # 中证500
            '000001.SH',  # 上证指数
            '399001.SZ',  # 深证成指
            '399006.SZ',  # 创业板指
        ]
        return indices

    def collect_daily_data(self, ts_code: str, start_date: str, end_date: str):
        """
        采集日线数据

        Args:
            ts_code: 股票代码
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)
        """
        try:
            df = self.pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
            if df is not None and not df.empty:
                import sqlite3
                conn = sqlite3.connect(self.db_path)
                df.to_sql('daily', conn, if_exists='append', index=False)
                conn.close()
                logger.debug(f"Collected daily data for {ts_code}: {len(df)} records")
        except Exception as e:
            logger.error(f"Failed to collect daily data for {ts_code}: {e}")

    def collect_index_daily(self, ts_code: str, start_date: str, end_date: str):
        """
        采集指数日线数据

        Args:
            ts_code: 指数代码
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)
        """
        try:
            df = self.pro.index_daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
            if df is not None and not df.empty:
                import sqlite3
                conn = sqlite3.connect(self.db_path)
                df.to_sql('daily', conn, if_exists='append', index=False)
                conn.close()
                logger.debug(f"Collected index daily data for {ts_code}: {len(df)} records")
        except Exception as e:
            logger.error(f"Failed to collect index daily data for {ts_code}: {e}")

    def run_initial_collection(self, days: int = 365):
        """
        运行初始数据采集（采集最近 N 天的历史数据）

        Args:
            days: 采集最近 N 天的数据
        """
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=days)).strftime('%Y%m%d')

        logger.info(f"Starting initial collection from {start_date} to {end_date}")

        # 初始化数据库
        self.init_database()

        # 采集股票基本信息
        try:
            df = self.pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,area,industry,fullname,enname,cnspell,market,exchange,curr_type,list_status,list_date,delist_date,is_hs')
            import sqlite3
            conn = sqlite3.connect(self.db_path)
            df.to_sql('stock_basic', conn, if_exists='replace', index=False)
            conn.close()
            logger.info(f"Collected stock basic info: {len(df)} records")
        except Exception as e:
            logger.error(f"Failed to collect stock basic info: {e}")

        # 采集股票日线数据
        stock_list = self.get_stock_list()
        for i, ts_code in enumerate(stock_list):
            self.collect_daily_data(ts_code, start_date, end_date)
            if (i + 1) % 100 == 0:
                logger.info(f"Progress: {i + 1}/{len(stock_list)}")
            time.sleep(0.1)  # 避免触发 Tushare 限流

        # 采集指数日线数据
        index_list = self.get_index_list()
        for ts_code in index_list:
            self.collect_index_daily(ts_code, start_date, end_date)

        logger.info("Initial collection completed")

    def run_realtime_collection(self):
        """运行实时数据采集"""
        logger.info("Starting realtime collection...")

        # 获取当前交易日的日线数据
        today = datetime.now().strftime('%Y%m%d')
        stock_list = self.get_stock_list()

        for ts_code in stock_list[:100]:  # 限制数量，避免超时
            self.collect_daily_data(ts_code, today, today)

        logger.info("Realtime collection completed")


def main():
    """主函数"""
    token = os.getenv('TUSHARE_TOKEN')
    if not token:
        logger.error("TUSHARE_TOKEN not set")
        return

    db_path = os.getenv('DATABASE_PATH', '/data/database/vnpy.db')
    collector = DataCollector(token=token, db_path=db_path)

    # 运行初始采集
    collector.run_initial_collection(days=365)

    # 可以设置定时任务运行实时采集
    # collector.run_realtime_collection()


if __name__ == '__main__':
    main()
