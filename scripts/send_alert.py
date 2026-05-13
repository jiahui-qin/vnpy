"""
邮件通知工具脚本
用于发送测试邮件、策略信号通知和异常告警
"""

import argparse
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def send_email(smtp_host: str, smtp_port: int, smtp_user: str,
               smtp_password: str, alert_email: str, subject: str,
               content: str, html_content: str = None):
    """
    发送邮件

    Args:
        smtp_host: SMTP 服务器地址
        smtp_port: SMTP 端口
        smtp_user: 邮箱账号
        smtp_password: 邮箱密码
        alert_email: 接收邮箱
        subject: 邮件主题
        content: 邮件内容（纯文本）
        html_content: 邮件内容（HTML格式）
    """
    try:
        # 创建邮件
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = smtp_user
        msg['To'] = alert_email

        # 添加纯文本内容
        text_part = MIMEText(content, 'plain', 'utf-8')
        msg.attach(text_part)

        # 添加 HTML 内容（如果提供）
        if html_content:
            html_part = MIMEText(html_content, 'html', 'utf-8')
            msg.attach(html_part)

        # 连接 SMTP 服务器并发送
        server = smtplib.SMTP(smtp_host, smtp_port)
        server.starttls()  # 启用 TLS 加密
        server.login(smtp_user, smtp_password)
        server.send_message(msg)
        server.quit()

        logger.info(f"Email sent successfully to {alert_email}")
        return True

    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False

def format_signal_notification(symbol: str, signal_type: str, price: float,
                               volume: int, reason: str) -> tuple:
    """
    格式化策略信号通知内容

    Args:
        symbol: 股票代码
        signal_type: 信号类型（BUY/SELL）
        price: 价格
        volume: 数量
        reason: 触发原因

    Returns:
        (subject, content, html_content)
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

    return subject, content, html_content

def format_alert(subject: str, message: str, level: str = "INFO") -> tuple:
    """
    格式化告警邮件内容

    Args:
        subject: 邮件主题
        message: 告警信息
        level: 告警级别（INFO/WARNING/ERROR/CRITICAL）

    Returns:
        (subject, content, html_content)
    """
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    level_color = {
        "INFO": "#2196F3",
        "WARNING": "#FF9800",
        "ERROR": "#f44336",
        "CRITICAL": "#d32f2f"
    }.get(level, "#2196F3")

    email_subject = f"[VNPy {level}] {subject}"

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

    return email_subject, content, html_content

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="VNPy 邮件通知工具")

    subparsers = parser.add_subparsers(dest='command', help='Command')

    # 测试邮件命令
    test_parser = subparsers.add_parser('test', help='Send test email')
    test_parser.add_argument('--smtp-host', type=str, default=os.getenv('SMTP_HOST'), required=False, help='SMTP server host')
    test_parser.add_argument('--smtp-port', type=int, default=int(os.getenv('SMTP_PORT', '587')), help='SMTP server port')
    test_parser.add_argument('--smtp-user', type=str, default=os.getenv('SMTP_USER'), required=False, help='SMTP username')
    test_parser.add_argument('--smtp-password', type=str, default=os.getenv('SMTP_PASSWORD'), required=False, help='SMTP password')
    test_parser.add_argument('--alert-email', type=str, default=os.getenv('ALERT_EMAIL'), required=False, help='Alert email address')

    # 信号通知命令
    signal_parser = subparsers.add_parser('signal', help='Send strategy signal notification')
    signal_parser.add_argument('--symbol', type=str, required=True, help='Stock symbol')
    signal_parser.add_argument('--type', type=str, choices=['BUY', 'SELL'], required=True, help='Signal type')
    signal_parser.add_argument('--price', type=float, required=True, help='Price')
    signal_parser.add_argument('--volume', type=int, required=True, help='Volume')
    signal_parser.add_argument('--reason', type=str, required=True, help='Reason')
    signal_parser.add_argument('--smtp-host', type=str, default=os.getenv('SMTP_HOST'), required=False, help='SMTP server host')
    signal_parser.add_argument('--smtp-port', type=int, default=int(os.getenv('SMTP_PORT', '587')), help='SMTP server port')
    signal_parser.add_argument('--smtp-user', type=str, default=os.getenv('SMTP_USER'), required=False, help='SMTP username')
    signal_parser.add_argument('--smtp-password', type=str, default=os.getenv('SMTP_PASSWORD'), required=False, help='SMTP password')
    signal_parser.add_argument('--alert-email', type=str, default=os.getenv('ALERT_EMAIL'), required=False, help='Alert email address')

    # 告警命令
    alert_parser = subparsers.add_parser('alert', help='Send alert notification')
    alert_parser.add_argument('--subject', type=str, required=True, help='Alert subject')
    alert_parser.add_argument('--message', type=str, required=True, help='Alert message')
    alert_parser.add_argument('--level', type=str, choices=['INFO', 'WARNING', 'ERROR', 'CRITICAL'], default='INFO', help='Alert level')
    alert_parser.add_argument('--smtp-host', type=str, default=os.getenv('SMTP_HOST'), required=False, help='SMTP server host')
    alert_parser.add_argument('--smtp-port', type=int, default=int(os.getenv('SMTP_PORT', '587')), help='SMTP server port')
    alert_parser.add_argument('--smtp-user', type=str, default=os.getenv('SMTP_USER'), required=False, help='SMTP username')
    alert_parser.add_argument('--smtp-password', type=str, default=os.getenv('SMTP_PASSWORD'), required=False, help='SMTP password')
    alert_parser.add_argument('--alert-email', type=str, default=os.getenv('ALERT_EMAIL'), required=False, help='Alert email address')

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return

    # 获取 SMTP 配置
    smtp_host = args.smtp_host if hasattr(args, 'smtp_host') else os.getenv('SMTP_HOST')
    smtp_port = args.smtp_port if hasattr(args, 'smtp_port') else int(os.getenv('SMTP_PORT', '587'))
    smtp_user = args.smtp_user if hasattr(args, 'smtp_user') else os.getenv('SMTP_USER')
    smtp_password = args.smtp_password if hasattr(args, 'smtp_password') else os.getenv('SMTP_PASSWORD')
    alert_email = args.alert_email if hasattr(args, 'alert_email') else os.getenv('ALERT_EMAIL')

    if not all([smtp_host, smtp_user, smtp_password, alert_email]):
        logger.error("Missing SMTP configuration. Please set environment variables or provide command-line arguments.")
        logger.error("Required: SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, ALERT_EMAIL")
        return

    # 执行命令
    if args.command == 'test':
        subject = "VNPy 邮件通知测试"
        content = f"这是一封来自 VNPy 的测试邮件。\n\n发送时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        send_email(smtp_host, smtp_port, smtp_user, smtp_password, alert_email, subject, content)
        logger.info("Test email sent")

    elif args.command == 'signal':
        subject, content, html = format_signal_notification(
            args.symbol, args.type, args.price, args.volume, args.reason
        )
        send_email(smtp_host, smtp_port, smtp_user, smtp_password, alert_email, subject, content, html)
        logger.info(f"Signal notification sent: {args.symbol} {args.type}")

    elif args.command == 'alert':
        subject, content, html = format_alert(args.subject, args.message, args.level)
        send_email(smtp_host, smtp_port, smtp_user, smtp_password, alert_email, subject, content, html)
        logger.info(f"Alert notification sent: {args.level} - {args.subject}")

if __name__ == '__main__':
    main()
