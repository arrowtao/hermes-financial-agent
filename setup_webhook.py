"""
Hermes 金融智能体 - 钉钉 Webhook 配置向导

功能：
- 交互式引导用户完成钉钉机器人配置
- 自动创建配置文件
- 验证配置格式
- 提供详细的配置教程

使用方法：
    python setup_webhook.py
"""

import json
import os
import sys
from pathlib import Path


def print_banner():
    """打印欢迎横幅"""
    print("\n" + "=" * 70)
    print(" " * 20 + "🤖 Hermes 金融智能体")
    print(" " * 25 + "钉钉 Webhook 配置向导")
    print("=" * 70)
    print()


def print_step(step_num: int, total_steps: int, title: str):
    """打印步骤标题"""
    print(f"\n{'='*70}")
    print(f"步骤 {step_num}/{total_steps}: {title}")
    print(f"{'='*70}\n")


def get_input(prompt: str, required: bool = True, default: str = None) -> str:
    """获取用户输入"""
    if default:
        prompt = f"{prompt} [默认：{default}]"
    
    while True:
        try:
            value = input(prompt).strip()
            
            if not value:
                if default:
                    return default
                if required:
                    print("❌ 此项为必填项，请输入内容")
                    continue
            
            return value
            
        except KeyboardInterrupt:
            print("\n\n👋 配置已取消")
            sys.exit(0)
        except EOFError:
            print("\n\n❌ 输入错误")
            sys.exit(1)


def validate_webhook(url: str) -> bool:
    """验证 Webhook URL 格式"""
    if not url.startswith("https://oapi.dingtalk.com/robot/send?access_token="):
        return False
    
    token_part = url.replace("https://oapi.dingtalk.com/robot/send?access_token=", "")
    
    if len(token_part) < 32 or len(token_part) > 128:
        return False
    
    return True


def validate_secret(secret: str) -> bool:
    """验证加签密钥格式"""
    if not secret:
        return True  # 可选字段
    
    if not secret.startswith("SEC"):
        return False
    
    if len(secret) < 10:
        return False
    
    return True


def guide_dingtalk_setup():
    """引导用户在钉钉中创建机器人"""
    print_step(1, 6, "在钉钉群中创建机器人")
    
    print("请按照以下步骤操作：\n")
    print("1️⃣  打开钉钉，进入要接收告警的群聊")
    print("2️⃣  点击右上角「群设置」图标（⚙️）")
    print("3️⃣  找到「智能群助手」选项")
    print("4️⃣  点击「添加机器人」或右上角「+」")
    print("5️⃣  在机器人列表中选择「自定义」")
    print("6️⃣  填写机器人名称，例如：「股票小助手」")
    print("7️⃣  ⚠️ 重要：✅ 勾选「加签」选项（必须勾选！）")
    print("8️⃣  点击「完成」或「确认」")
    print("9️⃣  复制生成的 Webhook URL 和 SEC 密钥\n")
    
    print("📝 详细说明请参考项目文档：docs/钉钉机器人配置指南.md\n")
    
    input("✅ 完成后按回车键继续...")


def collect_webhook_info() -> tuple:
    """收集 Webhook 信息"""
    print_step(2, 6, "配置 Webhook URL")
    
    print("请输入钉钉机器人的 Webhook URL：\n")
    print("格式示例:")
    print("https://oapi.dingtalk.com/robot/send?access_token=abc123...xyz\n")
    
    while True:
        webhook = get_input("Webhook URL: ", required=True)
        
        if validate_webhook(webhook):
            print("✓ Webhook URL 格式正确")
            break
        else:
            print("❌ Webhook URL 格式不正确，请重新输入")
            print("   确保以 https://oapi.dingtalk.com/robot/send?access_token= 开头\n")
    
    return webhook


def collect_secret() -> str:
    """收集加签密钥"""
    print_step(3, 6, "配置加签密钥")
    
    print("请输入钉钉机器人的加签密钥（SEC 开头）：\n")
    print("格式示例：SECxxxxxxxxxxxxxxxxxxxx\n")
    print("💡 提示：如果创建时未勾选「加签」，请返回上一步重新创建机器人\n")
    
    while True:
        secret = get_input("加签密钥：", required=False, default="")
        
        if not secret:
            print("⚠️  未配置加签密钥（不推荐，可能存在安全风险）")
            confirm = input("   确定不使用加签吗？(y/N): ").strip().lower()
            if confirm == 'y':
                return ""
            continue
        
        if validate_secret(secret):
            print("✓ 加签密钥格式正确")
            break
        else:
            print("❌ 加签密钥格式不正确，必须以 SEC 开头")
            print("   请检查是否完整复制了密钥（包含 SEC 前缀）\n")
    
    return secret


def configure_stocks() -> list:
    """配置监控股票列表"""
    print_step(4, 6, "配置监控股票")
    
    print("默认会监控以下股票:\n")
    default_stocks = [
        {"code": "sh600519", "name": "贵州茅台", "threshold": 3.0},
        {"code": "sz000001", "name": "平安银行", "threshold": 2.5}
    ]
    
    for i, stock in enumerate(default_stocks, 1):
        print(f"  {i}. {stock['name']} ({stock['code']}) - 涨跌幅超过±{stock['threshold']}% 告警")
    
    print("\n💡 提示:")
    print("   - 稍后可以修改 config/config.json 添加更多股票")
    print("   - A 股代码格式：sh600519, sz000001")
    print("   - 港股代码格式：hk00700, hk09988")
    print("   - 美股代码格式：gbAAPL, gbTSLA\n")
    
    add_now = input("现在要添加其他股票吗？(y/N): ").strip().lower()
    
    stocks = default_stocks.copy()
    
    if add_now == 'y':
        while True:
            code = input("\n请输入股票代码 (如 sh600519，输入 q 结束): ").strip().lower()
            if code == 'q':
                break
            
            name = input("股票名称: ").strip()
            
            try:
                threshold = float(input("涨跌幅告警阈值 (%): ").strip() or "3.0")
            except ValueError:
                threshold = 3.0
            
            stocks.append({
                "code": code,
                "name": name,
                "alert_threshold": threshold,
                "enable": True
            })
            
            print(f"✓ 已添加 {name}({code})")
    
    return stocks


def set_monitor_params() -> dict:
    """设置监控参数"""
    print_step(5, 6, "设置监控参数")
    
    print("默认监控设置:\n")
    print("  • 检查间隔：60 秒")
    print("  • 日志级别：INFO")
    print("  • 请求超时：10 秒\n")
    
    check_interval = get_input("检查间隔 (秒) [60]: ", required=False, default="60")
    log_level = get_input("日志级别 [INFO]: ", required=False, default="INFO")
    timeout = get_input("请求超时 (秒) [10]: ", required=False, default="10")
    
    try:
        check_interval = int(check_interval)
    except ValueError:
        check_interval = 60
    
    return {
        "check_interval_seconds": check_interval,
        "log_level": log_level.upper(),
        "timeout_seconds": int(timeout) if timeout.isdigit() else 10
    }


def create_config_file(webhook: str, secret: str, stocks: list, params: dict) -> str:
    """创建配置文件"""
    print_step(6, 6, "生成配置文件")
    
    config_dir = Path("config")
    config_dir.mkdir(exist_ok=True)
    
    config_path = config_dir / "config.json"
    
    config = {
        "_comment": "Hermes 金融智能体配置文件",
        "_warning": "此文件包含敏感信息，请勿上传到公开仓库！",
        "dingtalk_webhook": webhook,
        "dingtalk_secret": secret,
        "check_interval_seconds": params["check_interval_seconds"],
        "log_level": params["log_level"],
        "timeout_seconds": params["timeout_seconds"],
        "stocks": stocks
    }
    
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    
    print(f"✓ 配置文件已创建：{config_path.absolute()}\n")
    
    return str(config_path)


def run_test(config_path: str):
    """运行连通性测试"""
    print("\n" + "=" * 70)
    print("正在运行连通性测试...")
    print("=" * 70)
    
    test_script = Path("test_webhook.py")
    
    if test_script.exists():
        import subprocess
        result = subprocess.run([sys.executable, str(test_script)], 
                              cwd=test_script.parent)
        
        if result.returncode == 0:
            print("\n🎉 配置完成！一切正常！")
        else:
            print("\n⚠️  测试未通过，请检查配置")
    else:
        print("⚠️  未找到 test_webhook.py，跳过测试")
    
    print("\n" + "=" * 70)
    print("下一步操作:")
    print("=" * 70)
    print("1. 运行 python test_webhook.py - 再次测试钉钉连接")
    print("2. 运行 python skills/stock_monitor.py - 启动股票监控")
    print("3. 修改 config/config.json - 调整监控股票和参数")
    print("4. 查看 README.md - 了解完整使用说明\n")


def main():
    """主函数"""
    print_banner()
    
    print("本向导将帮助你完成钉钉 Webhook 配置\n")
    print("预计需要 3-5 分钟\n")
    
    start = input("是否开始配置？(Y/n): ").strip().lower()
    if start == 'n':
        print("👋 已取消配置")
        sys.exit(0)
    
    try:
        # 步骤 1: 引导创建机器人
        guide_dingtalk_setup()
        
        # 步骤 2: 收集 Webhook
        webhook = collect_webhook_info()
        
        # 步骤 3: 收集密钥
        secret = collect_secret()
        
        # 步骤 4: 配置股票
        stocks = configure_stocks()
        
        # 步骤 5: 设置参数
        params = set_monitor_params()
        
        # 步骤 6: 创建配置文件
        config_path = create_config_file(webhook, secret, stocks, params)
        
        # 运行测试
        run_test(config_path)
        
        print("\n✅ 恭喜！配置完成！\n")
        
    except KeyboardInterrupt:
        print("\n\n👋 配置已取消")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 配置过程中出错：{e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
