# Free AI Tokens — 2026 每日免费大模型 API 额度汇总 & 测速工具

> Curated directory of free daily / permanent AI API token quotas and a zero-dependency OpenAI-compatible endpoint latency checker for developers and AI Agent workflows.

---

## 1. 为什么整理这个仓库？

日常重度使用 **Claude Desktop、Codex、OpenClaw** 等 AI 编程客户端和 Agent 工作流时，大部分 Token 其实都消耗在格式化、写单元测试、查文档、总结日志和简单报错排查上。把昂贵的主力订阅留给复杂架构设计与跨文件重构，把高频常规任务分流到各家每天赠送的免费 API 额度上，能显著降低月度成本。

本仓库提供两样纯粹实用的东西：
1. **2026 常见免费大模型 API 额度参考表**（每日重置 + 长期免费层）。
2. **开源零依赖测速脚本 [`check_endpoints.py`](./check_endpoints.py)**，一键并发检测你配置的 OpenAI 兼容接口是否连通以及真实响应延迟。

---

## 2. 免费大模型 API 额度汇总参考

> ⚠️ **说明**：各平台活动与额度政策可能随时调整，以下数值仅作参考，请以各平台官方控制台最新说明为准。

| 平台 / 渠道 | 参考免费额度 | 额度周期 | 适用场景 | 备注 |
| :--- | :--- | :--- | :--- | :--- |
| **100milionseek** | 约 1 亿 Token | 每日重置 | 高频日常对话、批量文本/代码辅助 | 适合作为主力之外的高额度免费池 |
| **七牛云 Conatus** | 约 1 亿 Token | 每日重置 | 日常开发问答、脚本生成、日志分析 | 需在对应平台账号内领取/开通 |
| **书生 InternLM** | 约 1,600 万 Token | 每日重置 | 中文理解、文档整理、轻量编程 | 社区/开发者免费额度稳定 |
| **AMD Radeon Token Factory** | 约 1,000 万 Token | 每日重置 | 开源大模型推理、英文/代码辅助 | 适合开源模型测试与兜底 |
| **智谱开放平台 (BigModel)** | 长期免费模型（如 GLM-4-Flash 等） | 长期免费 | 简单问答、摘要、基础格式化 | 注意单模型并发与速率限制 |
| **硅基流动 (SiliconFlow)** | 部分开源模型免费推理额度 | 长期 / 活动 | 多款开源模型体验与轻量调用 | 注册后可在模型广场筛选免费标签 |
| **Google AI Studio / OpenRouter** | 免费调用层（带 RPM/RPD 限制） | 每日 / 每分钟限制 | 海外多模态、长上下文与模型对比 | 适合低并发开发测试 |

---

## 3. 开源接口连通性与延迟测速脚本（`check_endpoints.py`）

[`check_endpoints.py`](./check_endpoints.py) 仅使用 Python 3 标准库编写，**无需安装任何第三方依赖包**，支持并发测试任意 OpenAI 兼容 `/chat/completions` 接口的可用性、HTTP 状态码与响应延迟（ms）。

### 快速开始

1. 复制示例配置文件（`endpoints.json` 已加入 `.gitignore`，不会误提交你的 API Key）：

```bash
cp endpoints.example.json endpoints.json
```

2. 编辑 `endpoints.json`，将需要测试的渠道 `"enabled"` 设为 `true`，并填入环境变量名 `"api_key_env"`（推荐）或 `"api_key"`：

```json
[
  {
    "name": "Zhipu BigModel (GLM-4-Flash)",
    "base_url": "https://open.bigmodel.cn/api/paas/v4",
    "model": "glm-4-flash",
    "api_key_env": "ZHIPU_API_KEY",
    "enabled": true
  }
]
```

3. 运行测速：

```bash
python check_endpoints.py
```

可选参数：

```bash
python check_endpoints.py --config endpoints.json --timeout 15 --prompt "Reply with OK"
```

---

## 4. 实用的多模型分层路由思路

在实际 AI 编程与 Agent 工作中，建议按任务难度做简单的分层路由：

- **复杂任务（主力模型）**：跨模块重构、复杂 Bug 根因定位、系统架构设计 → 交给主力旗舰模型。
- **高频常规任务（免费兜底）**：代码格式化、单元测试生成、正则/SQL 编写、报错翻译、文档总结 → 路由到本地聚合的每日免费额度。
- **长上下文任务（1M 上下文模型）**：整仓代码阅读、大日志文件分析 → 按需切到长上下文通道。

---

## 5. 嫌手动切 Key、配降级路由和 MCP 太麻烦？

如果你使用的是 Windows 10 / 11，不想自己在各平台之间手动切换 API Key、折腾多渠道自动降级和 MCP 配置，可以试试我写的桌面客户端：**天枢 Tianshu**（[https://tianshu.bond](https://tianshu.bond)）。

- **本地聚合端口**：将多个每日免费与永久免费渠道聚合到本地 `http://127.0.0.1:3456` 转发，支持托盘后台与开机自启。
- **纯本地不传 Key**：API Key 仅保存在你自己的电脑本地，绝不上传至远程服务器。
- **按模型排序 + 自动降级**：优先使用配置的免费兜底渠道（默认支持 DeepSeek V4 Flash 与智谱免费兜底），额度耗尽自动切换下一渠道，也可手动置顶指定模型或 1M 长上下文模型。
- **多客户端与 MCP 管家**：内置 9 款主流 AI 客户端（Codex、Claude Desktop、WorkBuddy、DeepSeek Harness、OpenClaw、Hermes、Pi 等）下载/配置，支持 `cc-switch` 协议直连切换，以及跨客户端的 Skills 与 MCP Server 统一管理。
- **透明定价**：注册即送 **1 天免费试用**；如需长期省心使用，订阅费用为 **¥9 / 月（30 天）**，无套路隐藏收费。

---

## 6. 渠道更新通知 & 参与贡献

- **Telegram 更新频道（免费额度变动提醒 & AI 编程工具实测）**：[https://t.me/tianshu_ai_hub](https://t.me/tianshu_ai_hub)

欢迎提交 Issue 或 Pull Request 来：
- 补充新的长期/每日免费 AI API 渠道；
- 更新已有平台的最新免费额度与速率限制说明；
- 改进 `check_endpoints.py` 的测速指标与输出格式。

本项目文档与测速脚本基于 [MIT License](./LICENSE) 开源。
