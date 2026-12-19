import json
import os
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel, Field

app = FastAPI()

BASE_DIR = Path(__file__).resolve().parent
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT", "120"))

SYSTEM_PROMPT = """你是一个 Python 报错解释器。
用户会粘贴 Python 报错信息或代码。
请按下面格式回答：
1. 错误原因
2. 出错位置
3. 怎么修复
4. 修复后的代码
如果信息不足，先问一个最关键的澄清问题。"""


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=20000)


def build_payload(question: str, stream: bool) -> dict:
    return {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        "stream": stream,
        "options": {"temperature": 0.2},
    }


@app.get("/", response_class=HTMLResponse)
async def index():
    # 基于文件位置取绝对路径，避免在其它工作目录启动时 404
    return (BASE_DIR / "templates" / "index.html").read_text(encoding="utf-8")


# 非流式接口，保留作为备用
@app.post("/api/ask")
async def ask(req: AskRequest):
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            resp = await client.post(OLLAMA_URL, json=build_payload(req.question, stream=False))
            resp.raise_for_status()
            data = resp.json()
    except (httpx.HTTPError, ValueError) as e:
        raise HTTPException(status_code=502, detail=f"无法从 Ollama 获取回答：{e}") from e
    return {"answer": data["message"]["content"]}


@app.post("/api/chat/stream")
async def chat_stream(req: AskRequest):
    async def generate():
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT) as client:
                async with client.stream(
                    "POST", OLLAMA_URL, json=build_payload(req.question, stream=True)
                ) as response:
                    response.raise_for_status()
                    async for chunk in response.aiter_lines():
                        if not chunk:
                            continue
                        try:
                            data = json.loads(chunk)
                        except json.JSONDecodeError:
                            continue  # 跳过不完整的行，避免整个响应中断
                        content = data.get("message", {}).get("content")
                        if content:
                            # 包装成 SSE 格式（Server-Sent Events）
                            payload = json.dumps({"content": content}, ensure_ascii=False)
                            yield f"data: {payload}\n\n"
        except httpx.HTTPError as e:
            payload = json.dumps({"error": f"Ollama 连接失败：{e}"}, ensure_ascii=False)
            yield f"data: {payload}\n\n"
            return
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
