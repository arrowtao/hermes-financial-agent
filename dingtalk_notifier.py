"""
Hermes 金融智能体 - 钉钉通知模块
负责向钉钉群发送 Markdown 格式的股票告警消息
支持加签模式，确保消息推送安全性
"""

import hmac
import hashlib
import base64
import urllib.parse
import time
import requests
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class DingTalkNotifier:
    """钉钉消息推送器"""
    
    def __init__(self, webhook: str, secret: Optional[str] = None):
        """
        初始化钉钉推送器
        
        Args:
            webhook: 钉钉机器人 Webhook URL
            secret: 加签密钥（可选但推荐）
        """
        self.webhook = webhook
        self.secret = secret
        
        if not webhook:
            raise ValueError("Webhook URL 不能为空")
        
        logger.info(f"钉钉推送器已初始化：{webhook[:50]}...")
    
    def _generate_sign(self, timestamp: str) -> str:
        """
        生成加签签名
        
        Args:
            timestamp: 时间戳（毫秒）
            
        Returns:
            URL 编码后的签名
        """
        if not self.secret:
            return ""
        
        string_to_sign = f'{timestamp}\n{self.secret}'
        hmac_code = hmac.new(
            self.secret.encode('utf-8'),
            string_to_sign.encode('utf-8'),
            digestmod=hashlib.sha256
        ).digest()
        
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
        return sign
    
    def _build_webhook_url(self) -> str:
        """构建带签名的 Webhook URL"""
        if not self.secret:
            return self.webhook
        
        timestamp = str(round(time.time() * 1000))
        sign = self._generate_sign(timestamp)
        
        separator = "&" if "?" in self.webhook else "?"
        return f"{self.webhook}{separator}timestamp={timestamp}&sign={sign}"
    
    def send_text(self, content: str, mentioned_all: bool = False) -> Dict[str, Any]:
        """
        发送文本消息
        
        Args:
            content: 消息内容
            mentioned_all: 是否@所有人
            
        Returns:
            API 响应结果
        """
        url = self._build_webhook_url()
        
        payload = {
            "msgtype": "text",
            "text": {
                "content": content
            }
        }
        
        if mentioned_all:
            payload["at"] = {"isAtAll": True}
        
        try:
            response = requests.post(url, json=payload, timeout=10)
            result = response.json()
            
            if result.get("errcode") == 0:
                logger.info("钉钉消息发送成功")
                return {"success": True, "data": result}
            else:
                logger.error(f"钉钉消息发送失败：{result}")
                return {"success": False, "error": result}
                
        except Exception as e:
            logger.error(f"发送钉钉消息异常：{e}")
            return {"success": False, "error": str(e)}
    
    def send_markdown(self, title: str, text: str, mentioned_all: bool = False) -> Dict[str, Any]:
        """
        发送 Markdown 格式消息
        
        Args:
            title: 消息标题
            text: Markdown 格式的消息内容
            mentioned_all: 是否@所有人
            
        Returns:
            API 响应结果
        """
        url = self._build_webhook_url()
        
        payload = {
            "msgtype": "markdown",
            "markdown": {
                "title": title,
                "text": text
            }
        }
        
        if mentioned_all:
            payload["at"] = {"isAtAll": True}
        
        try:
            response = requests.post(url, json=payload, timeout=10)
            result = response.json()
            
            if result.get("errcode") == 0:
                logger.info(f"钉钉 Markdown 消息发送成功：{title}")
                return {"success": True, "data": result}
            else:
                logger.error(f"钉钉 Markdown 消息发送失败：{result}")
                return {"success": False, "error": result}
                
        except Exception as e:
            logger.error(f"发送钉钉 Markdown 消息异常：{e}")
            return {"success": False, "error": str(e)}
    
    def send_stock_alert(self, stock_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        发送股票告警消息（专用 Markdown 模板）
        
        Args:
            stock_data: 股票数据字典，包含 code, name, price, change_percent 等字段
            
        Returns:
            API 响应结果
        """
        code = stock_data.get("code", "N/A")
        name = stock_data.get("name", "未知股票")
        current_price = stock_data.get("current_price", 0)
        open_price = stock_data.get("open_price", 0)
        prev_close = stock_data.get("prev_close", 0)
        high = stock_data.get("high", 0)
        low = stock_data.get("low", 0)
        change_percent = stock_data.get("change_percent", 0)
        change_amount = stock_data.get("change_amount", 0)
        volume = stock_data.get("volume", 0)
        alert_type = stock_data.get("alert_type", "涨跌幅告警")
        
        # 根据涨跌幅设置颜色
        color = "red" if change_percent > 0 else "green"
        arrow = "🔺" if change_percent > 0 else "🔻"
        
        markdown_text = f"""## {arrow} {alert_type}

**股票名称**: {name}  
**股票代码**: `{code}`  

### 实时行情
| 项目 | 数值 |
|------|------|
| 当前价格 | <font color="{color}">{current_price:.2f}</font> |
| 涨跌幅度 | <font color="{color}">{change_percent:+.2f}%</font> |
| 涨跌金额 | <font color="{color}">{change_amount:+.2f}</font> |
| 开盘价 | {open_price:.2f} |
| 最高价 | {high:.2f} |
| 最低价 | {low:.2f} |
| 昨收价 | {prev_close:.2f} |
| 成交量 | {volume:,} 手 |

---
⏰ 监控时间：{time.strftime('%Y-%m-%d %H:%M:%S')}  
🤖 Hermes 金融智能体"""

        title = f"{name}({code}) {alert_type}"
        
        return self.send_markdown(title, markdown_text, mentioned_all=True)
    
    def test_connection(self) -> Dict[str, Any]:
        """
        测试钉钉连接是否正常
        
        Returns:
            测试结果
        """
        test_text = """## 🎉 Hermes 金融智能体 - 连接测试成功！

✅ 钉钉 Webhook 配置正确  
✅ 加签验证通过（如已配置）  
✅ 消息推送功能正常  

---
💡 接下来你可以：
1. 修改 `config/config.json` 添加你要监控的股票
2. 运行 `python skills/stock_monitor.py` 启动监控
3. 收到第一条股票告警消息！

_测试时间：""" + time.strftime('%Y-%m-%d %H:%M:%S') + "_"
        
        return self.send_markdown("🤖 Hermes 连接测试", test_text)


if __name__ == "__main__":
    # 测试示例
    import json
    import os
    
    logging.basicConfig(level=logging.INFO)
    
    config_path = "config/config.json"
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        notifier = DingTalkNotifier(
            webhook=config.get("dingtalk_webhook"),
            secret=config.get("dingtalk_secret")
        )
        
        print("\n=== 测试钉钉连接 ===")
        result = notifier.test_connection()
        print(f"测试结果：{result}")
        
        print("\n=== 测试股票告警 ===")
        test_stock = {
            "code": "sh600519",
            "name": "贵州茅台",
            "current_price": 1688.50,
            "open_price": 1680.00,
            "prev_close": 1675.00,
            "high": 1695.00,
            "low": 1672.00,
            "change_percent": 0.81,
            "change_amount": 13.50,
            "volume": 125800,
            "alert_type": "测试告警"
        }
        
        result = notifier.send_stock_alert(test_stock)
        print(f"告警结果：{result}")
    else:
        print(f"配置文件不存在：{config_path}")
        print("请先运行 setup_webhook.py 完成配置")
