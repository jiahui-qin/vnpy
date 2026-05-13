# VNPy 无 GUI 交易部署指南

本文档介绍如何在无 GUI 环境下（如 NAS Docker 容器）部署和使用 VNPy 量化交易平台。

## 目录

- [环境准备](#环境准备)
- [连接 NAS Docker](#连接-nas-docker)
- [策略编写规范](#策略编写规范)
- [回测方法](#回测方法)
- [实盘部署](#实盘部署)
- [常见问题](#常见问题)

## 环境准备

### 1. 安装 Docker

确保您的 NAS（如极空间 Z2S）已安装 Docker 服务。

### 2. 获取 VNPy ARM64 镜像

```bash
docker pull ghcr.io/jiahui-qin/vnpy:latest
```

### 3. 启动容器

```bash
docker run -d \
  --name vnpy \
  -p 5555:5555 \
  -v /volume1/docker/vnpy/data:/data \
  -e TUSHARE_TOKEN=your_tushare_token \
  -e SMTP_HOST=smtp.qq.com \
  -e SMTP_PORT=587 \
  -e SMTP_USER=your@qq.com \
  -e SMTP_PASSWORD=your_password \
  -e ALERT_EMAIL=alert@qq.com \
  ghcr.io/jiahui-qin/vnpy:latest
```

### 4. 验证运行状态

```bash
# 查看容器日志
docker logs vnpy

# 查看容器进程
docker exec vnpy ps aux

# 检查 RPC 服务
telnet localhost 5555
```

## 连接 NAS Docker

### 使用 VNPy 客户端连接 RPC 服务器

在本地机器上创建 Python 脚本连接远程 RPC 服务：

```python
from vnpy.rpc import RpcClient

# 连接到 NAS 上的 RPC 服务器
client = RpcClient()
client.connect(host="192.168.1.100", port=5555)

# 查询历史数据
from datetime import datetime
data = client.get_bar_data(
    symbol="000001.SZ",
    exchange="SZSE",
    interval="1d",
    start=datetime(2024, 1, 1),
    end=datetime(2024, 12, 31)
)

print(f"Got {len(data)} bars")
```

### 配置本地连接参数

创建 `config/client_config.json`：

```json
{
  "rpc": {
    "host": "192.168.1.100",
    "port": 5555
  }
}
```

## 策略编写规范

### 1. 创建策略文件

在 `strategies/` 目录下创建策略文件，例如 `my_strategy.py`：

```python
from vnpy.app.cta_strategy import (
    CtaTemplate,
    StopOrder,
    TickData,
    BarData,
    TradeData,
    OrderData,
    ArrayManager
)


class MyStrategy(CtaTemplate):
    """我的自定义策略"""

    author = "Your Name"

    # 定义参数
    fast_window = 10
    slow_window = 20

    # 定义变量
    fast_ma = 0.0
    slow_ma = 0.0

    parameters = ["fast_window", "slow_window"]
    variables = ["fast_ma", "slow_ma"]

    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        """"""
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)

        self.bg = None
        self.am = ArrayManager()

    def on_init(self):
        """策略初始化"""
        self.write_log("策略初始化")
        self.load_bar(10)  # 加载 10 天历史数据

    def on_start(self):
        """策略启动"""
        self.write_log("策略启动")

    def on_stop(self):
        """策略停止"""
        self.write_log("策略停止")

    def on_tick(self, tick: TickData):
        """Tick 数据更新"""
        self.bg.update_tick(tick)

    def on_bar(self, bar: BarData):
        """K线数据更新"""
        self.am.update_bar(bar)

        if not self.am.inited:
            return

        # 计算技术指标
        self.fast_ma = self.am.sma(self.fast_window)
        self.slow_ma = self.am.sma(self.slow_window)

        # 交易信号
        if self.fast_ma > self.slow_ma and self.pos == 0:
            self.buy(bar.close_price, 1)
            self.send_alert("买入信号触发")  # 发送邮件通知

        elif self.fast_ma < self.slow_ma and self.pos > 0:
            self.sell(bar.close_price, 1)
            self.send_alert("卖出信号触发")

        self.put_event()

    def send_alert(self, message: str):
        """发送告警通知"""
        from vnpy.trader.alert import send_alert
        send_alert(message, level="INFO")
```

### 2. 策略参数说明

- **parameters**: 策略参数列表，可在 UI 中调整
- **variables**: 策略变量列表，可在 UI 中查看
- **on_init**: 策略初始化时调用
- **on_start**: 策略启动时调用
- **on_stop**: 策略停止时调用
- **on_tick**: 收到 Tick 数据时调用
- **on_bar**: 收到 K 线数据时调用

### 3. 添加邮件通知

在策略中引入告警模块：

```python
from vnpy.trader.alert import send_alert, send_signal

# 发送普通告警
send_alert("策略启动成功", level="INFO")

# 发送交易信号通知
send_signal(
    symbol="000001.SZ",
    signal_type="BUY",
    price=10.50,
    volume=100,
    reason="MACD 金叉"
)
```

## 回测方法

### 1. 使用数据管理器下载历史数据

```python
from vnpy.app.data_manager import DataManagerApp
from vnpy.trader.engine import MainEngine
from vnpy.event import EventEngine

# 初始化引擎
event_engine = EventEngine()
main_engine = MainEngine(event_engine)
data_manager = main_engine.add_app(DataManagerApp)

# 下载历史数据
from vnpy_tushare import TushareGateway
gateway = TushareGateway(main_engine, "tushare")

# 下载日线数据
gateway.download_daily_data(
    symbol="000001.SZ",
    start_date="20240101",
    end_date="20241231"
)
```

### 2. 运行回测

创建回测脚本 `scripts/backtest.py`：

```python
from vnpy.app.cta_strategy.backtesting import BacktestingEngine
from datetime import datetime
from strategies.my_strategy import MyStrategy

# 创建回测引擎
engine = BacktestingEngine()

# 设置回测参数
engine.set_parameters(
    vt_symbol="000001.SZ.SZSE",
    interval="1d",
    start=datetime(2024, 1, 1),
    end=datetime(2024, 12, 31),
    rate=0.0003,
    slippage=0.01,
    size=1,
    pricetick=0.01,
    capital=100000
)

# 添加策略
engine.add_strategy(MyStrategy, {
    "fast_window": 10,
    "slow_window": 20
})

# 加载数据
engine.load_data()

# 运行回测
engine.run_backtesting()

# 计算统计结果
stats = engine.calculate_result()
print(stats)

# 保存结果
engine.save_trading_records("trading_records.csv")
```

### 3. 查看回测结果

```bash
# 在本地查看回测结果
cat trading_records.csv

# 或使用 pandas 分析
import pandas as pd
df = pd.read_csv("trading_records.csv")
print(df.describe())
```

## 实盘部署

### 1. 上传策略到 NAS

```bash
# 将策略文件复制到容器中
docker cp my_strategy.py vnpy:/app/strategies/

# 重启容器使策略生效
docker restart vnpy
```

### 2. 配置策略运行

通过 RPC 客户端配置策略：

```python
from vnpy.rpc import RpcClient
from vnpy.app.cta_strategy import CtaStrategyApp

# 连接 RPC 服务器
client = RpcClient()
client.connect(host="192.168.1.100", port=5555)

# 初始化策略引擎
cta_engine = client.get_app(CtaStrategyApp)

# 添加策略
cta_engine.add_strategy(
    strategy_class=MyStrategy,
    strategy_name="my_strategy_1",
    vt_symbol="000001.SZ.SZSE",
    setting={
        "fast_window": 10,
        "slow_window": 20
    }
)

# 初始化策略
cta_engine.init_strategy("my_strategy_1")

# 启动策略
cta_engine.start_strategy("my_strategy_1")

print("策略已启动，开始运行...")
```

### 3. 监控策略运行

```bash
# 查看策略状态
docker exec vnpy cat /data/logs/cta_strategy.log

# 查看交易记录
docker exec vnpy cat /data/logs/trades.log

# 实时监控日志
docker logs -f vnpy
```

### 4. 停止策略

```python
# 停止策略
cta_engine.stop_strategy("my_strategy_1")

# 移除策略
cta_engine.remove_strategy("my_strategy_1")
```

## 常见问题

### Q1: RPC 连接失败怎么办？

**A**: 检查以下几点：
1. 确保 NAS 和本地机器在同一局域网
2. 检查防火墙是否开放 5555 端口
3. 查看容器日志 `docker logs vnpy`
4. 确认 RPC 服务已启动

### Q2: Tushare 数据下载失败？

**A**: 检查以下几点：
1. 确认 TUSHARE_TOKEN 环境变量已正确设置
2. Tushare 免费账号有调用次数限制，请升级到付费版
3. 检查网络连接是否正常

### Q3: 邮件发送失败？

**A**: 检查以下几点：
1. 确认 SMTP 配置正确（host、port、user、password）
2. QQ 邮箱需要使用授权码，不是登录密码
3. 检查 ALERT_EMAIL 是否正确设置

### Q4: 如何查看数据库内容？

**A**: 使用 SQLite 命令行工具：

```bash
# 进入容器
docker exec -it vnpy /bin/bash

# 连接数据库
sqlite3 /data/database/vnpy.db

# 查询数据
SELECT * FROM daily LIMIT 10;
SELECT COUNT(*) FROM daily;
```

### Q5: 策略运行异常如何调试？

**A**: 可以通过以下方式调试：
1. 查看策略日志 `docker logs vnpy | grep "策略名称"`
2. 在策略中添加 `self.write_log()` 输出调试信息
3. 使用回测功能验证策略逻辑
4. 检查数据是否正常加载

## 参考资料

- VNPy 官方文档: https://www.vnpy.com/docs/
- Tushare 文档: https://tushare.pro/document/2
- 极空间 Z2S 官网: https://www.zspace.cn/

---

*本文档由 VNPy Docker ARM64 部署方案自动生成*
