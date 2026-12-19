# 🐍 CodeExplainer (Python 报错解释器)

基于 Ollama + FastAPI 的本地化 Python 报错解释助手。支持在本地低资源环境下运行大模型，为 Python 初学者提供报错解析、修复建议与代码示例。

## ✨ 功能特性
- 本地部署大模型（Qwen2.5-1.5B），无需付费 API，数据隐私安全
- 前后端完整闭环，支持网页端直接交互
- **流式输出**（SSE，打字机效果，前端逐段渲染 Markdown）
- 提供 REST API 接口，方便二次开发
- 针对低资源环境（16G 内存）进行适配

## 🛠️ 技术栈
- 后端：Python / FastAPI / httpx
- 大模型：Ollama / Qwen2.5-1.5B
- 前端：原生 HTML / CSS / JavaScript（fetch + ReadableStream 接收 SSE，marked 渲染，DOMPurify 消毒）

## 🚀 快速开始

1. 安装并启动 Ollama，拉取模型：

   ```bash
   ollama pull qwen2.5:1.5b
   ```

2. 安装依赖：

   ```bash
   pip install -r requirements.txt
   ```

3. 启动服务：

   ```bash
   uvicorn app:app --reload
   ```

4. 浏览器访问 http://127.0.0.1:8000

## ⚙️ 配置项

通过环境变量配置，均有默认值，不设置也可直接运行：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `OLLAMA_URL` | `http://localhost:11434/api/chat` | Ollama 聊天接口地址 |
| `OLLAMA_MODEL` | `qwen2.5:1.5b` | 使用的模型 |
| `OLLAMA_TIMEOUT` | `120` | 请求超时时间（秒） |

## 📡 API

| 接口 | 说明 |
|---|---|
| `POST /api/chat/stream` | 流式接口，返回 SSE，前端默认使用 |
| `POST /api/ask` | 非流式接口，一次性返回完整回答，保留作为备用 |

请求体均为 `{"question": "你的报错信息"}`，长度限制 1–20000 字符。

Ollama 连接失败时，非流式接口返回 502，流式接口会推送一条 `{"error": ...}` 事件。
