"""
法规检索服务 - 法律条文语义检索
"""

import json
from pathlib import Path
from typing import Optional
from dataclasses import dataclass

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from loguru import logger

# 导入核心库
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from libs.legal_core.parser.document_parser import LegalDocumentParser, ParsedArticle


app = FastAPI(title="法规检索服务", version="1.0.0")

parser = LegalDocumentParser()


# ========== 数据模型 ==========

class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    category: Optional[str] = None
    status: str = "现行"


class SearchResult(BaseModel):
    law_id: str
    law_name: str
    article_num: str
    content: str
    score: float
    references: list[str]


class SearchResponse(BaseModel):
    success: bool
    data: list[SearchResult]
    total: int


# ========== 模拟数据存储 ==========

@dataclass
class LawStorage:
    """法规存储（简化版，生产环境用 Milvus）"""
    laws: dict = None
    
    def __post_init__(self):
        self.laws = {}
        self.load_local_data()
    
    def load_local_data(self):
        """加载本地法规数据"""
        data_dir = Path(__file__).parent.parent.parent / "data" / "laws"
        
        if data_dir.exists():
            for file_path in data_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        law = json.load(f)
                        self.laws[law["id"]] = law
                        logger.info(f"加载法规: {law['name']}")
                except Exception as e:
                    logger.warning(f"加载失败 {file_path}: {e}")
    
    def search(self, query: str, top_k: int = 5, category: str = None, status: str = "现行") -> list:
        """搜索法规（简化版关键词搜索）"""
        results = []
        
        for law_id, law in self.laws.items():
            # 过滤状态
            if status and law.get("status") != status:
                continue
            
            # 过滤分类
            if category and law.get("category") != category:
                continue
            
            # 搜索条文
            for article in law.get("articles", []):
                content = article.get("content", "")
                article_num = article.get("article_num", "")
                
                # 简单匹配（生产环境用向量检索）
                score = 0
                query_lower = query.lower()
                
                # 关键词匹配
                for word in query_lower.split():
                    if word in content.lower():
                        score += 1
                    if word in article_num:
                        score += 2
                
                if score > 0:
                    results.append(SearchResult(
                        law_id=law_id,
                        law_name=law["name"],
                        article_num=article_num,
                        content=content[:200] + "..." if len(content) > 200 else content,
                        score=float(score),
                        references=[]
                    ))
        
        # 排序并返回 top_k
        results.sort(key=lambda x: x.score, reverse=True)
        return results[:top_k]


storage = LawStorage()


# ========== API 端点 ==========

@app.get("/health")
async def health():
    return {"status": "ok", "service": "law-retrieval"}


@app.get("/laws")
async def list_laws():
    """列出所有法规"""
    return {
        "success": True,
        "data": [
            {"id": law_id, "name": law["name"], "category": law.get("category"), "articles": len(law.get("articles", []))}
            for law_id, law in storage.laws.items()
        ]
    }


@app.get("/laws/{law_id}")
async def get_law(law_id: str):
    """获取法规详情"""
    law = storage.laws.get(law_id)
    if not law:
        raise HTTPException(status_code=404, detail="法规不存在")
    return {"success": True, "data": law}


@app.post("/search", response_model=SearchResponse)
async def search_law(request: SearchRequest):
    """搜索法规条文"""
    results = storage.search(
        query=request.query,
        top_k=request.top_k,
        category=request.category,
        status=request.status
    )
    
    return SearchResponse(
        success=True,
        data=results,
        total=len(results)
    )


@app.post("/parse")
async def parse_law_text(text: str):
    """解析法律文本"""
    articles = parser.parse_document(text)
    
    return {
        "success": True,
        "data": {
            "total": len(articles),
            "articles": [a.to_dict() for a in articles]
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)