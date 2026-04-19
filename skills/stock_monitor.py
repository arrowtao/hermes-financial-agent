"""
Hermes 金融智能体 - 股票盯盘监控程序
实时监控 A 股/港股/美股股价，触发阈值时通过钉钉推送告警

核心功能：
- 使用腾讯财经 API 获取实时股价数据
- 支持多股票同时监控
- 自定义涨跌幅告警阈值
- 钉钉 Markdown 卡片消息推送
- 自动重连和异常处理机制

作者：箭人
版本：1.0.0
"""

import json
import time
import logging
import requests
import re
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

# 导入钉钉通知模块
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from dingtalk_notifier import DingTalkNotifier


# ==================== 日志配置 ====================
def setup_logging(log_level: str = "INFO") -> None:
    """配置日志系统"""
    level = getattr(logging, log_level.upper(), logging.INFO)
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('stock_monitor.log', encoding='utf-8')
        ]
    )


# ==================== 腾讯财经 API 封装 ====================
class TencentStockAPI:
    """腾讯财经 API 封装 - 获取实时股价数据"""
    
    BASE_URL = "http://qt.gtimg.cn/q="
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "http://qt.gtimg.cn/"
    }
    
    def __init__(self, timeout: int = 10):
        """
        初始化 API 客户端
        
        Args:
            timeout: 请求超时时间（秒）
        """
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
    
    def fetch_stock_data(self, stock_code: str) -> Optional[Dict[str, Any]]:
        """
        获取单只股票实时数据
        
        Args:
            stock_code: 股票代码（格式：sh600519, sz000001, hk00700, gbAAPL）
            
        Returns:
            股票数据字典，失败返回 None
        """
        try:
            url = f"{self.BASE_URL}{stock_code}"
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            # 腾讯 API 返回 JavaScript 变量格式：v_sh600519="51~贵州茅台~600519~..."
            text = response.text.strip()
            
            if not text or '=' not in text:
                logging.warning(f"股票 {stock_code} API 返回空值或格式异常")
                return None
            
            # 提取引号内的数据部分
            match = re.search(r'="(.+)"', text)
            if not match:
                logging.warning(f"股票 {stock_code} 数据解析失败")
                return None
            
            data_str = match.group(1)
            fields = data_str.split('~')
            
            # 腾讯 API 字段说明（索引从 0 开始）：
            # 0:未知，1:名称，2:代码，3:当前价，4:昨收，5:今开，6:最高，7:最低
            # 32:涨幅金额，33:涨幅百分比，36:成交量（手）
            
            if len(fields) < 37:
                logging.warning(f"股票 {stock_code} 数据字段不完整")
                return None
            
            stock_data = {
                'code': stock_code,
                'name': fields[1],
                'current_price': float(fields[3]) if fields[3] else 0,
                'prev_close': float(fields[4]) if fields[4] else 0,
                'open_price': float(fields[5]) if fields[5] else 0,
                'high': float(fields[6]) if fields[6] else 0,
                'low': float(fields[7]) if fields[7] else 0,
                'change_amount': float(fields[32]) if fields[32] else 0,
                'change_percent': float(fields[33]) if fields[33] else 0,
                'volume': int(float(fields[36]) if fields[36] else 0),
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            return stock_data
            
        except requests.Timeout:
            logging.error(f"股票 {stock_code} 请求超时")
            return None
        except requests.RequestException as e:
            logging.error(f"股票 {stock_code} 请求异常：{e}")
            return None
        except (ValueError, IndexError) as e:
            logging.error(f"股票 {stock_code} 数据解析错误：{e}")
            return None
    
    def fetch_multiple_stocks(self, stock_codes: List[str]) -> Dict[str, Optional[Dict[str, Any]]]:
        """
        批量获取多只股票数据
        
        Args:
            stock_codes: 股票代码列表
            
        Returns:
            字典 {code: stock_data}
        """
        results = {}
        
        for code in stock_codes:
            data = self.fetch_stock_data(code)
            results[code] = data
            
            if data:
                logging.info(f"✓ {data['name']}({code}): {data['current_price']:.2f} "
                           f"({data['change_percent']:+.2f}%)")
            else:
                logging.warning(f"✗ {code} 数据获取失败")
            
            # 避免请求过快，短暂延迟
            time.sleep(0.1)
        
        return results


# ==================== 股票监控器 ====================
class StockMonitor:
    """股票监控器 - 核心业务逻辑"""
    
    def __init__(self, config_path: str = "config/config.json"):
        """
        初始化监控器
        
        Args:
            config_path: 配置文件路径
        """
        self.config_path = Path(config_path)
        self.config = self._load_config()
        
        # 初始化组件
        self.api = TencentStockAPI(timeout=self.config.get("timeout_seconds", 10))
        self.notifier = DingTalkNotifier(
            webhook=self.config["dingtalk_webhook"],
            secret=self.config.get("dingtalk_secret")
        )
        
        # 监控状态
        self.last_alert_time: Dict[str, float] = {}  # 防止重复告警
        self.alert_cooldown = 300  # 5 分钟冷却时间
        
        logging.info(f"监控器已初始化，共 {len(self._get_enabled_stocks())} 只股票")
    
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"配置文件不存在：{self.config_path}\n"
                                  f"请先运行 setup_webhook.py 完成配置")
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # 验证必要字段
        if not config.get("dingtalk_webhook"):
            raise ValueError("配置文件中缺少 dingtalk_webhook")
        
        if not config.get("stocks"):
            raise ValueError("配置文件中缺少 stocks 配置")
        
        return config
    
    def _get_enabled_stocks(self) -> List[Dict[str, Any]]:
        """获取所有启用的股票配置"""
        return [
            stock for stock in self.config["stocks"]
            if stock.get("enable", True)
        ]
    
    def _check_alert_condition(self, stock_data: Dict[str, Any], 
                               threshold: float) -> Optional[str]:
        """
        检查是否触发告警条件
        
        Args:
            stock_data: 股票实时数据
            threshold: 告警阈值（百分比）
            
        Returns:
            告警类型描述，不触发返回 None
        """
        change_percent = abs(stock_data.get("change_percent", 0))
        
        if change_percent >= threshold:
            return "涨跌幅告警"
        
        # TODO: 可扩展其他告警条件
        # - 价格突破（突破关键价位）
        # - 成交量异动（成交量突然放大）
        # - 盘中急拉急跌
        
        return None
    
    def _should_send_alert(self, stock_code: str) -> bool:
        """检查是否在冷却期内，防止重复告警"""
        current_time = time.time()
        last_time = self.last_alert_time.get(stock_code, 0)
        
        if current_time - last_time > self.alert_cooldown:
            self.last_alert_time[stock_code] = current_time
            return True
        
        return False
    
    def monitor_once(self) -> Dict[str, Any]:
        """
        执行一次监控检查
        
        Returns:
            监控结果统计
        """
        enabled_stocks = self._get_enabled_stocks()
        stock_codes = [stock["code"] for stock in enabled_stocks]
        
        logging.info(f"\n{'='*60}")
        logging.info(f"开始第 {getattr(self, '_round', 0) + 1} 轮监控")
        logging.info(f"{'='*60}")
        
        # 获取所有股票数据
        stock_data_map = self.api.fetch_multiple_stocks(stock_codes)
        
        alerts_sent = 0
        alerts_triggered = 0
        
        # 检查每只股票
        for stock_config in enabled_stocks:
            code = stock_config["code"]
            threshold = stock_config.get("alert_threshold", 3.0)
            stock_data = stock_data_map.get(code)
            
            if not stock_data:
                continue
            
            # 添加配置信息到数据中
            stock_data["alert_threshold"] = threshold
            
            # 检查告警条件
            alert_type = self._check_alert_condition(stock_data, threshold)
            
            if alert_type:
                alerts_triggered += 1
                stock_data["alert_type"] = alert_type
                
                # 检查冷却期
                if self._should_send_alert(code):
                    logging.warning(f"🚨 {stock_data['name']} 触发告警：{alert_type} "
                                  f"({stock_data['change_percent']:+.2f}%)")
                    
                    # 发送钉钉告警
                    result = self.notifier.send_stock_alert(stock_data)
                    
                    if result.get("success"):
                        alerts_sent += 1
                        logging.info(f"✓ 告警消息已推送")
                    else:
                        logging.error(f"✗ 告警推送失败：{result.get('error')}")
                else:
                    logging.info(f"⏸️  {stock_data['name']} 告警在冷却期内，跳过推送")
        
        result = {
            "total": len(enabled_stocks),
            "alerts_triggered": alerts_triggered,
            "alerts_sent": alerts_sent,
            "timestamp": datetime.now().isoformat()
        }
        
        logging.info(f"本轮监控完成：{result['total']}只股票，"
                    f"触发{result['alerts_triggered']}次告警，"
                    f"推送{result['alerts_sent']}条消息")
        
        return result
    
    def start(self):
        """启动持续监控"""
        interval = self.config.get("check_interval_seconds", 60)
        
        logging.info(f"\n{'🎉'*20}")
        logging.info("Hermes 金融智能体 - 股票监控已启动！")
        logging.info(f"监控间隔：{interval}秒")
        logging.info(f"按 Ctrl+C 停止监控")
        logging.info(f"{'🎉'*20}\n")
        
        round_count = 0
        
        try:
            while True:
                round_count += 1
                setattr(self, '_round', round_count)
                
                self.monitor_once()
                
                # 等待下一轮
                logging.info(f"\n⏳  {interval}秒后开始下一轮监控...")
                time.sleep(interval)
                
        except KeyboardInterrupt:
            logging.info("\n\n👋 用户中断，监控已停止")
        except Exception as e:
            logging.error(f"\n❌ 监控异常终止：{e}")
            raise


# ==================== 主函数 ====================
def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Hermes 股票监控器")
    parser.add_argument("--config", "-c", default="config/config.json",
                       help="配置文件路径 (默认：config/config.json)")
    parser.add_argument("--once", action="store_true",
                       help="只执行一次监控，不持续运行")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                       default="INFO", help="日志级别")
    
    args = parser.parse_args()
    
    # 设置日志
    setup_logging(args.log_level)
    
    try:
        # 创建监控器
        monitor = StockMonitor(config_path=args.config)
        
        if args.once:
            # 单次监控模式
            logging.info("=== 单次监控模式 ===")
            result = monitor.monitor_once()
            print(f"\n监控结果：{json.dumps(result, ensure_ascii=False, indent=2)}")
        else:
            # 持续监控模式
            monitor.start()
            
    except FileNotFoundError as e:
        logging.error(f"❌ {e}")
        logging.error("\n💡 解决方案:")
        logging.error("   1. 运行 python setup_webhook.py 完成配置")
        logging.error("   2. 或手动创建 config/config.json 文件")
        sys.exit(1)
    except ValueError as e:
        logging.error(f"❌ 配置错误：{e}")
        sys.exit(1)
    except Exception as e:
        logging.error(f"❌ 程序异常：{e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
