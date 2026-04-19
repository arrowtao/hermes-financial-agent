"""
Hermes 金融智能体 - 股票数据获取测试工具

功能：
- 测试腾讯财经 API 连接
- 验证股票代码格式
- 显示实时股价数据
- 诊断数据获取问题

使用方法：
    python test_monitor.py
    python test_monitor.py --code sh600519
"""

import sys
import json
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from skills.stock_monitor import TencentStockAPI


def print_stock_data(stock_data: dict):
    """格式化显示股票数据"""
    if not stock_data:
        print("❌ 数据获取失败")
        return
    
    print("\n" + "=" * 60)
    print(f"{stock_data['name']}({stock_data['code']}) 实时行情")
    print("=" * 60)
    
    # 设置颜色
    change = stock_data.get('change_percent', 0)
    color_up = "\033[91m" if change > 0 else ""  # 红色
    color_down = "\033[92m" if change < 0 else ""  # 绿色
    color_reset = "\033[0m"
    
    print(f"\n当前价格：{color_up if change > 0 else color_down}{stock_data['current_price']:.2f}{color_reset}")
    print(f"涨跌幅度：{color_up if change > 0 else color_down}{change:+.2f}%{color_reset}")
    print(f"涨跌金额：{color_up if change > 0 else color_down}{stock_data['change_amount']:+.2f}{color_reset}")
    
    print(f"\n开盘价：  {stock_data['open_price']:.2f}")
    print(f"最高价：  {stock_data['high']:.2f}")
    print(f"最低价：  {stock_data['low']:.2f}")
    print(f"昨收价：  {stock_data['prev_close']:.2f}")
    print(f"成交量：  {stock_data['volume']:,} 手")
    
    print(f"\n数据时间：{stock_data['timestamp']}")
    print("=" * 60)


def test_single_stock(code: str):
    """测试单只股票"""
    print(f"\n正在获取 {code} 的实时数据...\n")
    
    api = TencentStockAPI(timeout=10)
    data = api.fetch_stock_data(code)
    
    print_stock_data(data)
    
    return data is not None


def test_default_stocks():
    """测试默认股票列表"""
    default_stocks = [
        ("sh600519", "贵州茅台"),
        ("sz000001", "平安银行"),
        ("hk00700", "腾讯控股"),
        ("gbAAPL", "苹果公司")
    ]
    
    print("测试默认股票列表:\n")
    
    api = TencentStockAPI(timeout=10)
    results = {}
    
    for code, name in default_stocks:
        print(f"[{code}] {name}...", end=" ")
        data = api.fetch_stock_data(code)
        
        if data:
            print(f"✓ {data['current_price']:.2f} ({data['change_percent']:+.2f}%)")
            results[code] = True
        else:
            print("✗ 获取失败")
            results[code] = False
        
        # 短暂延迟
        import time
        time.sleep(0.1)
    
    # 统计结果
    success_count = sum(results.values())
    total_count = len(results)
    
    print(f"\n测试结果：{success_count}/{total_count} 成功\n")
    
    return success_count > 0


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Hermes 股票数据测试工具")
    parser.add_argument("--code", "-c", help="要测试的股票代码")
    parser.add_argument("--all", "-a", action="store_true", help="测试所有默认股票")
    parser.add_argument("--json", "-j", action="store_true", help="以 JSON 格式输出")
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("Hermes 金融智能体 - 股票数据获取测试")
    print("=" * 60)
    
    try:
        if args.code:
            # 测试指定股票
            success = test_single_stock(args.code)
            
            if args.json:
                api = TencentStockAPI()
                data = api.fetch_stock_data(args.code)
                print(json.dumps(data, ensure_ascii=False, indent=2) if data else "null")
        
        elif args.all:
            # 测试所有默认股票
            success = test_default_stocks()
        
        else:
            # 交互模式
            print("\n请选择测试模式:\n")
            print("1. 测试默认股票列表")
            print("2. 测试指定股票代码")
            print("3. 退出\n")
            
            choice = input("请输入选项 (1/2/3): ").strip()
            
            if choice == "1":
                success = test_default_stocks()
            elif choice == "2":
                code = input("请输入股票代码 (如 sh600519): ").strip().lower()
                success = test_single_stock(code)
            else:
                print("👋 已退出")
                sys.exit(0)
        
        # 返回结果
        if success:
            print("\n✅ 测试通过！API 连接正常\n")
            sys.exit(0)
        else:
            print("\n❌ 测试失败！请检查:\n")
            print("   1. 网络连接是否正常")
            print("   2. 股票代码格式是否正确")
            print("   3. 股市是否已开市（非交易时间可能无数据）\n")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\n👋 测试已中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 测试异常：{e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
