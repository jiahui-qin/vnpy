"""
邮件通知模块
提供 SMTP 连接管理和异步邮件发送功能
"""

import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class AlertManager:
    """
    邮件告警管理器
    支持 SMTP 邮件发送，提供异步发送和告警级别分类
    """

    def __init__(self):
        """初始化告警管理器"""
        self.smtp_host: Optional[str] = None
        self.smtp_port: Optional[int] = None
        self.smtp_user: Optional[str] = None
        self.smtp_password: Optional[str] = None
        self.alert_email: Optional[str] = None
        self.enabled: bool = False

        logger.info("AlertManager initialized")

    def configure(self, config: Dict[str, Any]):
        """
        配置邮件服务器

        Args:
            config: 配置字典，包含 SMTP 配置
        """
        self.smtp_host = config.get("smtp_host") or os.getenv("SMTP_HOST")
        self.smtp_port = config.get("smtp_port") or int(os.getenv("SMTP_PORT", "587"))
        self.smtp_user = config.get("smtp_user") or os.getenv("SMTP_USER")
        self.smtp_password = config.get("smtp_password") or os.getenv("SMTP_PASSWORD")
        self.alert_email = config.get("alert_email") or os.getenv("ALERT_EMAIL")

        if all([self.smtp_host, self.smtp_port, self.smtp_user, self.smtp_password, self.alert_email]):
            self.enabled = True
            logger.info(f"AlertManager configured successfully, alerts will be sent to {self.alert_email}")
        else:
            self.enabled = False
            logger.warning("AlertManager not fully configured, alerts are disabled")

    def send_email(self, subject: str, content: str, html_content: Optional[str] = None) -> bool:
        """
        发送邮件

        Args:
            subject: 邮件主题
            content: 纯文本内容
            html_content: HTML 内容（可选）

        Returns:
            是否发送成功
        """
        if not self.enabled:
            logger.warning("AlertManager is not enabled, email not sent")
            return False

        try:
            # 创建邮件
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.smtp_user
            msg['To'] = self.alert_email

            # 添加纯文本部分
            text_part = MIMEText(content, 'plain', 'utf-8')
            msg.attach(text_part)

            # 添加 HTML 部分（如果提供）
            if html_content:
                html_part = MIMEText(html_content, 'html', 'utf-8')
                msg.attach(html_part)

            # 连接 SMTP 服务器并发送
            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            server.starttls()
            server.login(self.smtp_user, self.smtp_password)
            server.send_message(msg)
            server.quit()

            logger.info(f"Email sent successfully: {subject}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False

    def send_alert(self, message: str, level: str = "INFO") -> bool:
        """
        发送告警通知

        Args:
            message: 告警信息
            level: 告警级别（INFO/WARNING/ERROR/CRITICAL）

        Returns:
            是否发送成功
        """
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        subject = f"[VNPy {level}] 系统告警"

        content = f"""
VNPy 系统告警

========================
告警级别: {level}
告警时间: {timestamp}
告警信息:
{message}
========================

此邮件由 VNPy 自动发送，请勿回复。
"""

        # HTML 模板
        level_color = {
            "INFO": "#2196F3",
            "WARNING": "#FF9800",
            "ERROR": "#f44336",
            "CRITICAL": "#d32f2f"
        }.get(level, "#2196F3")

        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background-color: {level_color}; color: white; padding: 15px; text-align: center; }}
        .content {{ padding: 20px; background-color: #f9f9f9; }}
        .field {{ margin: 10px 0; }}
        .label {{ font-weight: bold; }}
        .message {{ padding: 15px; background-color: white; border-left: 4px solid {level_color}; }}
        .footer {{ padding: 10px; text-align: center; font-size: 12px; color: #666; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h2>VNPy 系统告警 - {level}</h2>
        </div>
        <div class="content">
            <div class="field">
                <span class="label">告警级别:</span> {level}
            </div>
            <div class="field">
                <span class="label">告警时间:</span> {timestamp}
            </div>
            <div class="field">
                <span class="label">告警信息:</span>
            </div>
            <div class="message">
                {message}
            </div>
        </div>
        <div class="footer">
            此邮件由 VNPy 自动发送，请勿回复。
        </div>
    </div>
</body>
</html>
"""

        return self.send_email(subject, content, html_content)

    def send_signal_notification(self, symbol: str, signal_type: str,
                                 price: float, volume: int, reason: str) -> bool:
        """
        发送策略信号通知

        Args:
            symbol: 股票代码
            signal_type: 信号类型（BUY/SELL）
            price: 价格
            volume: 数量
            reason: 触发原因

        Returns:
            是否发送成功
        """
        direction = "买入" if signal_type == "BUY" else "卖出"
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        subject = f"[VNPy 策略信号] {symbol} - {direction}信号"

        content = f"""
VNPy 策略信号通知

========================
交易标的: {symbol}
信号类型: {direction}
委托价格: {price:.2f}
委托数量: {volume}
触发原因: {reason}
信号时间: {timestamp}
========================

此邮件由 VNPy 自动发送，请勿回复。
"""

        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background-color: #4CAF50; color: white; padding: 15px; text-align: center; }}
        .danger {{ background-color: #f44336; }}
        .content {{ padding: 20px; background-color: #f9f9f9; }}
        .field {{ margin: 10px 0; }}
        .label {{ font-weight: bold; }}
        .footer {{ padding: 10px; text-align: center; font-size: 12px; color: #666; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header {'danger' if signal_type == 'SELL' else ''}">
            <h2>VNPy 策略信号通知</h2>
        </div>
        <div class="content">
            <div class="field">
                <span class="label">交易标的:</span> {symbol}
            </div>
            <div class="field">
                <span class="label">信号类型:</span> {direction}
            </div>
            <div class="field">
                <span class="label">委托价格:</span> {price:.2f}
            </div>
            <div class="field">
                <span class="label">委托数量:</span> {volume}
            </div>
            <div class="field">
                <span class="label">触发原因:</span> {reason}
            </div>
            <div class="field">
                <span class="label">信号时间:</span> {timestamp}
            </div>
        </div>
        <div class="footer">
            此邮件由 VNPy 自动发送，请勿回复。
        </div>
    </div>
</body>
</html>
"""

        return self.send_email(subject, content, html_content)


# 全局告警管理器实例
_alert_manager: Optional[AlertManager] = None


def get_alert_manager() -> AlertManager:
    """
    获取全局告警管理器实例（单例模式）

    Returns:
        AlertManager 实例
    """
    global _alert_manager
    if _alert_manager is None:
        _alert_manager = AlertManager()
    return _alert_manager


def configure_alert(config: Dict[str, Any]):
    """
    配置全局告警管理器

    Args:
        config: 配置字典
    """
    manager = get_alert_manager()
    manager.configure(config)


def send_alert(message: str, level: str = "INFO") -> bool:
    """
    发送告警通知（全局函数）

    Args:
        message: 告警信息
        level: 告警级别

    Returns:
        是否发送成功
    """
    manager = get_alert_manager()
    return manager.send_alert(message, level)


def send_signal(symbol: str, signal_type: str, price: float,
                volume: int, reason: str) -> bool:
    """
    发送策略信号通知（全局函数）

    Args:
        symbol: 股票代码
        signal_type: 信号类型
        price: 价格
        volume: 数量
        reason: 触发原因

    Returns:
        是否发送成功
    """
    manager = get_alert_manager()
    return manager.send_signal_notification(symbol, signal_type, price, volume, reason)
