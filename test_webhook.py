"""
Hermes 金融智能体 - 钉钉 Webhook 连通性测试工具

功能：
- 读取配置文件中的钉钉 Webhook 和密钥
- 发送测试消息验证连接是否正常
- 诊断常见问题（密钥错误、网络问题等）

使用方法：
    python test_webhook.py
"""

import json
import os
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from dingtalk_notifier import DingTalkNotifier


def load_config() -> dict:
    """加载配置文件"""
    config_paths = [
        "config/config.json",
        "../config/config.json"
    ]
    
    for path in config_paths:
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
    
    raise FileNotFoundError("未找到配置文件，请先运行 setup_webhook.py 完成配置")


def test_connection():
    """测试钉钉连接"""
    print("=" * 60)
    print("Hermes 金融智能体 - 钉钉 Webhook 连通性测试")
    print("=" * 60)
    
    try:
        # 加载配置
        print("\n[1/3] 加载配置文件...")
        config = load_config()
        
        webhook = config.get("dingtalk_webhook", "")
        secret = config.get("dingtalk_secret", "")
        
        if not webhook:
            print("❌ 错误：配置文件中缺少 dingtalk_webhook")
            print("\n💡 解决方案:")
            print("   1. 打开 config/config.json")
            print("   2. 填入你的钉钉机器人 Webhook URL")
            print("   3. 重新运行此脚本")
            return False
        
        print(f"✓ Webhook: {webhook[:50]}...")
        print(f"✓ 加签密钥：{'已配置' if secret else '未配置（推荐配置）'}")
        
        # 初始化推送器
        print("\n[2/3] 初始化钉钉推送器...")
        notifier = DingTalkNotifier(webhook=webhook, secret=secret)
        print("✓ 推送器初始化成功")
        
        # 发送测试消息
        print("\n[3/3] 发送测试消息...")
        result = notifier.test_connection()
        
        if result.get("success"):
            print("\n" + "=" * 60)
            print("✅ 测试通过！钉钉 Webhook 配置正确")
            print("=" * 60)
            print("\n接下来你可以:")
            print("1. 修改 config/config.json 添加要监控的股票")
            print("2. 运行 python skills/stock_monitor.py 启动监控")
            print("3. 等待股票告警消息推送\n")
            return True
        else:
            error_msg = result.get("error", {})
            errcode = error_msg.get("errcode") if isinstance(error_msg, dict) else None
            
            print("\n" + "=" * 60)
            print("❌ 测试失败")
            print("=" * 60)
            
            if errcode == 310000:
                print("\n错误代码：310000")
                print("原因：access_token 无效或已过期")
                print("\n💡 解决方案:")
                print("   1. 检查 Webhook URL 是否正确复制")
                print("   2. 确认 access_token 参数完整")
                print("   3. 重新创建钉钉机器人获取新的 Webhook")
            
            elif errcode == 310001:
                print("\n错误代码：310001")
                print("原因：签名验证失败")
                print("\n💡 解决方案:")
                print("   1. 检查 dingtalk_secret 是否正确")
                print("   2. 确认创建机器人时勾选了「加签」选项")
                print("   3. SEC 密钥需要完整复制（包含 SEC 前缀）")
            
            elif errcode == 310002:
                print("\n错误代码：310002")
                print("原因：时间戳过期")
                print("\n💡 解决方案:")
                print("   这是临时性问题，请重试")
            
            else:
                print(f"\n错误详情：{error_msg}")
                print("\n💡 建议:")
                print("   1. 检查网络连接")
                print("   2. 确认钉钉机器人未被禁用")
                print("   3. 查看 config/config.json 配置是否正确")
            
            return False
            
    except FileNotFoundError as e:
        print(f"\n❌ {e}")
        print("\n💡 解决方案:")
        print("   运行 python setup_webhook.py 完成交互式配置")
        return False
    
    except json.JSONDecodeError as e:
        print(f"\n❌ 配置文件 JSON 格式错误：{e}")
        print("\n💡 解决方案:")
        print("   检查 config/config.json 文件格式是否正确")
        return False
    
    except Exception as e:
        print(f"\n❌ 未知错误：{e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)
