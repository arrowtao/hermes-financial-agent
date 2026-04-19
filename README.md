# Hermes 金融智能体

> 基于 AI 的股票盯盘与钉钉告警自动化系统

## 项目简介

Hermes 是一个智能金融监控助手，能够实时监控股票价格波动，并通过钉钉机器人自动发送告警消息。项目采用模块化设计，支持自定义监控策略和灵活的告警规则。

## 核心功能

### 📊 股票实时监控
- 支持 A 股、港股等多市场股票监控
- 基于腾讯财经 API 获取实时行情数据
- 可配置涨跌幅阈值触发告警
- 支持多只股票同时监控

### 🔔 钉钉智能告警
- 自动推送股价异动消息到钉钉群
- Markdown 格式消息，清晰展示关键数据
- 支持加签模式，保障消息安全性
- 可配置多个 Webhook，实现多群组通知

### 🛠️ 灵活配置
- 独立的配置文件管理
- 支持环境变量配置
- 提供完整的配置向导工具
- 敏感信息自动隔离，避免泄露风险

## 快速开始

### 环境要求

- Python 3.8+
- 钉钉群（需有管理员权限）
- Git

### 安装步骤

1. **克隆仓库**
```bash
git clone https://github.com/arrowtao/hermes-financial-agent.git
cd hermes-financial-agent
```

2. **安装依赖**
```bash
pip install -r requirements.txt
```

3. **配置钉钉 Webhook**

运行配置向导：
```bash
python setup_webhook.py
```

按照提示完成：
- 在钉钉群中添加「智能群助手」
- 选择「自定义」机器人
- ✅ 勾选「加签」选项
- 复制 Webhook URL 和密钥
- 将配置保存到 `config/dingtalk_config.json`

4. **测试连通性**
```bash
python test_webhook.py
```

收到测试消息即表示配置成功。

5. **启动股票监控**
```bash
python stock_monitor.py
```

## 项目结构

```
hermes-financial-agent/
├── config/                     # 配置文件目录（已加入 .gitignore）
│   └── dingtalk_config.json   # 钉钉 Webhook 配置
├── docs/                       # 项目文档
├── skills/                     # 技能模块
├── scripts/                    # 工具脚本
├── .gitignore                  # Git 忽略规则
├── env_template.txt            # 环境变量模板
├── requirements.txt            # Python 依赖
├── setup_webhook.py           # Webhook 配置向导
├── test_webhook.py            # Webhook 测试脚本
├── test_monitor.py            # 监控功能测试
└── README.md                   # 项目说明文档
```

## 配置说明

### 钉钉机器人配置

配置文件位于 `config/dingtalk_config.json`：

```json
{
  "dingtalk_webhook": "https://oapi.dingtalk.com/robot/send?access_token=xxx",
  "dingtalk_secret": "SECxxxxxxxxxxxxxxx"
}
```

⚠️ **重要安全提示**：
- 必须勾选「加签」选项，否则无法通过安全验证
- Webhook URL 和 SEC 密钥必须同时保存，缺一不可
- 配置文件已加入 `.gitignore`，严禁推送到公开仓库

### 监控参数配置

可通过修改 `stock_monitor.py` 中的参数调整监控策略：

- 监控股票代码列表
- 涨跌幅阈值（默认 ±3%）
- 检查频率（默认每 30 秒）
- 告警冷却时间（避免重复推送）

## 使用示例

### 监控贵州茅台

编辑监控脚本，添加股票代码：

```python
stocks = ["sh600519"]  # 贵州茅台
threshold = 3.0  # 涨跌幅超过 3% 触发告警
```

### 自定义告警消息

支持 Markdown 格式消息模板：

```markdown
## 📈 股价异动提醒

**股票**: 贵州茅台 (600519)
**当前价**: 1725.50 元
**涨跌幅**: +3.52%
**时间**: 2026-04-19 12:00:00
```

## 常见问题

### Q: 为什么收不到钉钉消息？

A: 检查以下几点：
1. 确认 Webhook URL 和密钥配置正确
2. 确保证书验证正常（网络环境可访问钉钉 API）
3. 查看控制台日志，确认签名计算无误
4. 测试工具 `test_webhook.py` 是否正常推送

### Q: 如何监控多只股票？

A: 在监控脚本中添加股票代码数组：
```python
stocks = ["sh600519", "sz000001", "hk00700"]
```

### Q: 可以设置不同的涨跌幅阈值吗？

A: 可以为不同股票设置不同的阈值：
```python
thresholds = {
    "sh600519": 5.0,  # 茅台设置 5%
    "sz000001": 3.0   # 平安设置 3%
}
```

## 技术栈

- **Python 3.8+**: 核心开发语言
- **Requests**: HTTP 请求库
- **腾讯财经 API**: 实时行情数据源
- **钉钉开放平台**: 消息推送服务
- **Git**: 版本控制

## 安全建议

1. **定期轮换密钥**: 建议每月更换一次钉钉机器人密钥
2. **限制访问范围**: 仅在必要的群组中启用机器人
3. **监控日志审计**: 定期检查推送日志，发现异常及时处理
4. **备份配置文件**: 妥善保存配置文件备份，避免丢失

## 项目总结

本项目完整实现了从股票数据获取、阈值判断到钉钉消息推送的闭环流程。主要亮点包括：

- ✅ 解决了腾讯财经 API 的访问稳定性问题
- ✅ 实现了钉钉加签模式的完整工具链
- ✅ 提供了友好的配置向导和测试工具
- ✅ 建立了完善的敏感信息保护机制
- ✅ 已推送到 GitHub 仓库，便于团队协作

## 后续优化方向

- [ ] 支持更多技术指标（均线、成交量等）
- [ ] 增加图形化配置界面
- [ ] 集成更多消息渠道（企业微信、飞书等）
- [ ] 添加历史数据回测功能
- [ ] 实现策略自动执行（模拟交易）

## 许可证

MIT License

## 联系方式

- **作者**: 箭人
- **GitHub**: [@arrowtao](https://github.com/arrowtao)
- **问题反馈**: 欢迎提交 Issue 或 Pull Request

---

*最后更新：2026 年 4 月 19 日*
