# Mcode

一个本地优先的 AI 编程助手，原生支持 macOS，并可在 Windows 上以 Web UI 模式运行。

Mcode 是一个全栈 coding agent：Python 后端 + DeepSeek API + React 前端 +（可选）macOS WKWebView 原生 App。支持工具调用、流式输出、深度思考、思维链可视化、Skills 系统、子 Agent、分层安全审查等完整特性。

## 快速开始

### 前提

- **macOS**（原生 App 仅支持 macOS）或 **Windows 10/11**（Web UI）
- **Python 3.12+**（建议 conda）
- **Node.js 22+**
- **DeepSeek API Key**

### 1. 安装依赖

```bash
# Python
pip install -r requirements.txt

# 前端（仅构建 App 时需要）
cd mcode-ui/frontend && npm install && cd ../..
```

### 2. 配置 API Key

```bash
export DEEPSEEK_API_KEY="sk-your-key-here"
```

或写入 `mcode-config.json` 中（不推荐提交到 Git）。

### 3. 运行

```bash
# CLI 交互模式
python scripts/agent_chat.py

# Web 模式（需同时启动后端和前端）
cd mcode-ui/backend && uvicorn app:app --port 8008 &
cd mcode-ui/frontend && npm run dev   # 开发模式，http://localhost:5173
```

**Windows 一键启动 Web UI：**

```powershell
$env:DEEPSEEK_API_KEY = "sk-your-key-here"
.\scripts\start-windows.ps1
```

浏览器打开 http://127.0.0.1:5173 。Shell 默认使用 PowerShell；可在 `mcode-config.json` 的 `runtime.shell` 中指定 `pwsh.exe` 或 Git Bash 路径。

### 4. 构建 Windows 桌面 App

需要 **Windows 10/11**、已安装 **WebView2 Runtime**（Win11 通常已内置）、**Node.js 22+**、**Python 3.12+**。

```powershell
cd c:\111\mcode
.\mcode-ui\windows\build_app.ps1
```

构建完成后运行：

```powershell
.\mcode-ui\dist\Mcode\Mcode.exe
```

桌面 App 与 Web UI 共用同一套 React 前端和 FastAPI 后端，内嵌 WebView2 窗口加载本地服务（默认端口 18080+）。用户数据保存在 `%LOCALAPPDATA%\Mcode`。

开发调试（不打包，直接启动桌面壳）：

```powershell
cd mcode-ui\frontend; npm run build; cd ..\..
python mcode-ui\windows\main.py
```

### 5. 构建 macOS App

```bash
bash mcode-ui/macos/build_app.sh
open mcode-ui/dist/Mcode.app
```

## 项目结构

```
.
├── mini_agent_lab/          # 核心 Agent 库
│   ├── agent/agent.py       # Agent 主循环
│   ├── provider/            # LLM Provider（DeepSeek / OpenAI 兼容）
│   ├── tool/                # 工具系统（read_file, write_file, bash, grep...）
│   ├── safety.py            # 分层安全审查
│   ├── auto_review.py       # 自动化审批 Agent
│   ├── skill.py             # Skills 系统
│   ├── subagent.py          # 子 Agent 委派
│   ├── plan.py              # Plan Mode（先规划后执行）
│   ├── compact.py           # 上下文压缩
│   ├── trace.py             # 流式事件追踪
│   ├── run_recorder.py      # 事件记录与回放
│   ├── session_store.py     # 会话持久化
│   └── ...
├── mcode-ui/
│   ├── frontend/            # React + TypeScript + Vite
│   │   └── src/
│   │       ├── components/  # ThoughtChain, ChatWorkspace, Composer...
│   │       ├── state/       # 事件流 → UI 状态
│   │       └── api/         # 后端 API 客户端
│   ├── backend/             # FastAPI 后端
│   │   └── app.py           # REST + WebSocket + SSE
│   └── macos/               # Swift WKWebView 原生 App
│       ├── McodeApp.swift
│       └── build_app.sh
├── scripts/
│   └── agent_chat.py        # CLI 入口 + System Prompt
├── docs/                    # 设计文档
├── mcode-policy.json        # 安全策略
└── mcode-config.json        # 项目配置
```

## 核心能力

### 工具系统
- `read_file` / `write_file` / `edit_file` — 文件操作（写后自动静态检查）
- `bash` / `python_run` — 命令执行
- `grep` / `glob` — 代码搜索
- `task`（子 Agent）— 复杂任务委派
- `todo_write` — 任务进度管理
- Skills — 可复用工作流

### 安全审批（三层）
| 层级 | 规则 | 示例 |
|------|------|------|
| Tier 0: 自动放行 | 白名单匹配 | `ls`, `git status`, `npm test` |
| Tier 1: 自动审查 | AutoReviewAgent 判断 | `git commit`, `python_run` |
| Tier 2: 人工审批 | 高风险命令 | `sudo`, `rm -rf /`, `git push --force` |

### 思维链可视化
- 工具调用和思考过程实时展示
- 流式事件追踪（reasoning → tool_call → result）
- 完成后自动折叠，显示统计信息

### Skills
```yaml
# .mcode/skills/review/SKILL.md
---
name: review
description: 代码审查
context: 逐文件审查，关注正确性、风险、测试
checklist:
  - 类型错误是否修复
  - 边界情况是否处理
  - 是否有遗留日志
---
# 审查步骤...
```

从底部 `+ Skill` 按钮或输入框 `/skill review` 调用。

## 配置

### mcode-config.json
```json
{
  "provider": {
    "base_url": "https://api.deepseek.com",
    "model": "deepseek-v4-pro",
    "temperature": 0.2
  },
  "agent": { "max_steps": 300 },
  "runtime": { "python": "", "shell": "" }
}
```

留空 `shell` 时：macOS 默认 `/bin/zsh`，Windows 默认 PowerShell。

### mcode-policy.json
安全策略配置（白名单、审批规则、strictness）。

## 外观

设置面板 → 外观 → 可选 **Codex Light** / **Codex Dark**

- 强调色 `#339CFF`
- Light: 背景 `#FFF` 前景 `#1A1C1F`
- Dark: 背景 `#181818` 前景 `#FFF`

## Requirements

```
fastapi
uvicorn
httpx
pydantic
openai
```

## License

MIT
