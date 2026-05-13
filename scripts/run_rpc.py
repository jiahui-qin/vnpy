"""
RPC 服务启动脚本
启动 VNPy RPC 服务器，提供无 GUI 的数据和交易服务
"""

import argparse
import logging
import os
import sys
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/data/logs/rpc_service.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def init_event_engine():
    """
    初始化事件引擎

    Returns:
        EventEngine 实例
    """
    try:
        from vnpy.event import EventEngine
        event_engine = EventEngine()
        logger.info("EventEngine initialized")
        return event_engine
    except Exception as e:
        logger.error(f"Failed to initialize EventEngine: {e}")
        raise

def init_main_engine(event_engine):
    """
    初始化主引擎

    Args:
        event_engine: 事件引擎实例

    Returns:
        MainEngine 实例
    """
    try:
        from vnpy.trader.engine import MainEngine
        main_engine = MainEngine(event_engine)
        logger.info("MainEngine initialized")
        return main_engine
    except Exception as e:
        logger.error(f"Failed to initialize MainEngine: {e}")
        raise

def load_data_gateway(main_engine, gateway_name: str = "tushare"):
    """
    加载数据网关

    Args:
        main_engine: 主引擎实例
        gateway_name: 网关名称
    """
    try:
        if gateway_name.lower() == "tushare":
            from vnpy_tushare import TushareGateway
            main_engine.add_gateway(TushareGateway)
            logger.info(f"Gateway loaded: {gateway_name}")
        else:
            logger.warning(f"Unknown gateway: {gateway_name}")
    except Exception as e:
        logger.error(f"Failed to load gateway {gateway_name}: {e}")
        raise

def start_rpc_server(main_engine, rpc_port: int = 5555):
    """
    启动 RPC 服务器

    Args:
        main_engine: 主引擎实例
        rpc_port: RPC 端口
    """
    try:
        from vnpy.rpc import RpcServer

        rpc_server = RpcServer(main_engine)
        rpc_server.start(port=rpc_port)

        logger.info(f"RPC Server started on port {rpc_port}")
        return rpc_server
    except Exception as e:
        logger.error(f"Failed to start RPC Server: {e}")
        raise

def register_strategy_engine(main_engine):
    """
    注册策略引擎

    Args:
        main_engine: 主引擎实例
    """
    try:
        from vnpy.app.cta_strategy import CtaStrategyApp
        main_engine.add_app(CtaStrategyApp)
        logger.info("CTA Strategy Engine registered")
    except Exception as e:
        logger.warning(f"Failed to register CTA Strategy Engine: {e}")

    try:
        from vnpy.app.data_manager import DataManagerApp
        main_engine.add_app(DataManagerApp)
        logger.info("Data Manager registered")
    except Exception as e:
        logger.warning(f"Failed to register Data Manager: {e}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="VNPy RPC Service")
    parser.add_argument(
        "--rpc-port",
        type=int,
        default=int(os.getenv("RPC_PORT", "5555")),
        help="RPC service port (default: 5555)"
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/rpc_config.json",
        help="Configuration file path"
    )
    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("VNPy RPC Service Starting...")
    logger.info("=" * 60)
    logger.info(f"RPC Port: {args.rpc_port}")
    logger.info(f"Config File: {args.config}")
    logger.info("=" * 60)

    try:
        # 初始化事件引擎
        event_engine = init_event_engine()
        event_engine.start()
        logger.info("EventEngine started")

        # 初始化主引擎
        main_engine = init_main_engine(event_engine)

        # 加载数据网关
        gateway_name = "tushare"
        load_data_gateway(main_engine, gateway_name)

        # 注册策略引擎
        register_strategy_engine(main_engine)

        # 启动 RPC 服务器
        rpc_server = start_rpc_server(main_engine, args.rpc_port)

        logger.info("=" * 60)
        logger.info("VNPy RPC Service is running...")
        logger.info("=" * 60)
        logger.info("Press Ctrl+C to stop the service")

        # 保持运行
        import time
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Received shutdown signal")

        # 停止服务
        rpc_server.stop()
        event_engine.stop()
        logger.info("VNPy RPC Service stopped")

    except Exception as e:
        logger.error(f"Failed to start RPC Service: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
