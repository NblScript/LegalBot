"""
法律问答服务 - 基于法规库的智能问答
"""

import sys
import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from loguru import logger
import httpx

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


app = FastAPI(title="法律问答服务", version="1.0.0")

# 配置
LAW_RETRIEVAL_URL = os.getenv("LAW_RETRIEVAL_URL", "http://localhost:8001")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")


# ========== 数据模型 ==========

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    stream: bool = True


class ChatResponse(BaseModel):
    success: bool
    answer: str
    references: list[dict]


# ========== 法律问答提示词 ==========

LEGAL_SYSTEM_PROMPT = """你是一个专业的法律助手，专门回答中国法律相关问题。

你的职责：
1. 准确回答法律问题，引用具体法条
2. 使用通俗易懂的语言解释法律概念
3. 提供实用的法律建议
4. 声明：回答仅供参考，具体问题请咨询专业律师

回答格式：
1. 直接回答问题
2. 引用相关法律条文（如：《民法典》第XXX条规定...）
3. 提供具体建议

注意：
- 只回答中国法律相关问题
- 不确定的内容要明确说明
- 涉及重大利益的问题建议咨询律师"""


# ========== API 端点 ==========

@app.get("/health")
async def health():
    return {"status": "ok", "service": "chat"}


@app.post("/chat")
async def chat(request: ChatRequest):
    """法律问答"""
    try:
        # 1. 检索相关法规
        async with httpx.AsyncClient() as client:
            search_resp = await client.post(
                f"{LAW_RETRIEVAL_URL}/search",
                json={"query": request.message, "top_k": 3}
            )
        
        references = []
        context = ""
        
        if search_resp.status_code == 200:
            search_data = search_resp.json()
            if search_data.get("data"):
                context = "相关法规：\n\n"
                for i, item in enumerate(search_data["data"], 1):
                    context += f"{i}. {item.law_name} {item.article_num}\n{item.content}\n\n"
                    references.append({
                        "law_name": item.law_name,
                        "article": item.article_num,
                        "content": item.content[:100] + "..."
                    })
        
        # 2. 构建消息
        messages = [
            {"role": "system", "content": LEGAL_SYSTEM_PROMPT},
        ]
        
        if context:
            messages.append({
                "role": "user",
                "content": f"问题：{request.message}\n\n参考资料：\n{context}"
            })
        else:
            messages.append({"role": "user", "content": request.message})
        
        # 3. 调用 LLM
        if LLM_PROVIDER == "openai" and OPENAI_API_KEY:
            from openai import AsyncOpenAI
            
            client = AsyncOpenAI(api_key=OPENAI_API_KEY)
            
            if request.stream:
                # 流式响应
                async def generate():
                    stream = await client.chat.completions.create(
                        model=LLM_MODEL,
                        messages=messages,
                        stream=True,
                        temperature=0.7,
                        max_tokens=1000
                    )
                    
                    async for chunk in stream:
                        if chunk.choices[0].delta.content:
                            yield f"data: {chunk.choices[0].delta.content}\n\n"
                    
                    # 发送引用
                    yield f"data: [REFERENCES]{repr(references)}\n\n"
                    yield "data: [DONE]\n\n"
                
                return StreamingResponse(
                    generate(),
                    media_type="text/event-stream"
                )
            else:
                # 非流式响应
                response = await client.chat.completions.create(
                    model=LLM_MODEL,
                    messages=messages,
                    temperature=0.7,
                    max_tokens=1000
                )
                
                return ChatResponse(
                    success=True,
                    answer=response.choices[0].message.content,
                    references=references
                )
        else:
            # 无 API Key 时返回模拟回答
            return ChatResponse(
                success=True,
                answer=f"这是一个模拟回答。问题：{request.message}\n\n提示：请配置 OPENAI_API_KEY 以获得真实回答。",
                references=references
            )
            
    except Exception as e:
        logger.error(f"问答失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/examples")
async def get_examples():
    """获取常见问题示例"""
    return {
        "success": True,
        "data": [
            {
                "question": "房东不退押金怎么办？",
                "category": "租房纠纷"
            },
            {
                "question": "租赁合同没有约定租期怎么办？",
                "category": "合同效力"
            },
            {
                "question": "房东可以随意涨房租吗？",
                "category": "租金调整"
            },
            {
                "question": "租期内房东卖房，我还能继续租吗？",
                "category": "买卖不破租赁"
            },
            {
                "question": "房屋漏水谁负责维修？",
                "category": "维修责任"
            }
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)