"""
法规爬虫 - 爬取国家法律法规数据库
数据来源: https://flk.npc.gov.cn/ (全国人大法律法规数据库)
"""

import asyncio
import json
import re
from pathlib import Path
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, asdict

import httpx
from bs4 import BeautifulSoup
from loguru import logger


@dataclass
class LawArticle:
    """法律条文"""
    article_num: str          # 条文编号 (如 "第一条")
    content: str              # 条文内容
    level: int                # 层级 (1=条, 2=款, 3=项)


@dataclass
class LawDocument:
    """法律文档"""
    id: str                   # 法规ID
    name: str                 # 法规名称
    category: str             # 分类 (宪法/法律/行政法规/部门规章)
    status: str               # 状态 (现行/废止/修订)
    publish_date: str         # 发布日期
    effective_date: str       # 生效日期
    source: str               # 来源
    articles: list            # 条文列表
    references: list          # 引用关系
    
    def to_dict(self):
        return asdict(self)


class LawCrawler:
    """法规爬虫"""
    
    # 国家法律法规数据库 API
    BASE_URL = "https://flk.npc.gov.cn"
    
    # 重要法律法规列表（先爬取这些）
    IMPORTANT_LAWS = [
        # 合同相关
        "中华人民共和国民法典",
        "中华人民共和国合同法",  # 已废止，但历史引用
        # 租赁相关
        "中华人民共和国城市房地产管理法",
        "商品房屋租赁管理办法",
        "城镇房屋租赁管理办法",
        # 消费者权益
        "中华人民共和国消费者权益保护法",
        # 其他基础法律
        "中华人民共和国宪法",
        "中华人民共和国民事诉讼法",
        "中华人民共和国仲裁法",
    ]
    
    def __init__(self, output_dir: str = "data/laws"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.client = httpx.AsyncClient(timeout=30.0, follow_redirects=True)
        
    async def close(self):
        await self.client.aclose()
    
    async def search_law(self, keyword: str) -> Optional[dict]:
        """搜索法规"""
        try:
            # 搜索接口
            url = f"{self.BASE_URL}/api/search"
            params = {"keyword": keyword, "page": 1, "size": 10}
            
            resp = await self.client.get(url, params=params)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("data") and len(data["data"]) > 0:
                    return data["data"][0]  # 返回第一个结果
        except Exception as e:
            logger.warning(f"搜索法规失败 [{keyword}]: {e}")
        return None
    
    async def get_law_detail(self, law_id: str) -> Optional[dict]:
        """获取法规详情"""
        try:
            url = f"{self.BASE_URL}/api/detail/{law_id}"
            resp = await self.client.get(url)
            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            logger.warning(f"获取法规详情失败 [{law_id}]: {e}")
        return None
    
    def parse_articles(self, content: str) -> list[LawArticle]:
        """解析法律条文"""
        articles = []
        
        # 条文编号正则
        article_pattern = re.compile(
            r'([第][一二三四五六七八九十百零]+[条])'
        )
        
        # 分割条文
        lines = content.split('\n')
        current_article = None
        current_content = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            match = article_pattern.match(line)
            if match:
                # 保存上一个条文
                if current_article and current_content:
                    articles.append(LawArticle(
                        article_num=current_article,
                        content='\n'.join(current_content).strip(),
                        level=1
                    ))
                current_article = match.group(1)
                current_content = [line[len(current_article):].strip()]
            elif current_article:
                current_content.append(line)
        
        # 保存最后一个条文
        if current_article and current_content:
            articles.append(LawArticle(
                article_num=current_article,
                content='\n'.join(current_content).strip(),
                level=1
            ))
        
        return articles
    
    def extract_references(self, articles: list[LawArticle]) -> list[dict]:
        """提取引用关系"""
        references = []
        
        # 引用正则
        ref_patterns = [
            re.compile(r'根据《(.+?)》第(.+?)条'),
            re.compile(r'依照《(.+?)》'),
            re.compile(r'参照《(.+?)》'),
            re.compile(r'违反《(.+?)》'),
        ]
        
        for article in articles:
            for pattern in ref_patterns:
                matches = pattern.findall(article.content)
                for match in matches:
                    if isinstance(match, tuple):
                        ref_law = match[0]
                        ref_article = match[1] if len(match) > 1 else None
                    else:
                        ref_law = match
                        ref_article = None
                    
                    references.append({
                        "source_article": article.article_num,
                        "target_law": ref_law,
                        "target_article": ref_article,
                    })
        
        return references
    
    async def crawl_law(self, law_name: str) -> Optional[LawDocument]:
        """爬取单个法规"""
        logger.info(f"爬取法规: {law_name}")
        
        # 搜索
        search_result = await self.search_law(law_name)
        if not search_result:
            logger.warning(f"未找到法规: {law_name}")
            return None
        
        law_id = search_result.get("id")
        
        # 获取详情
        detail = await self.get_law_detail(law_id)
        if not detail:
            logger.warning(f"未获取详情: {law_id}")
            return None
        
        # 解析条文
        content = detail.get("content", "")
        articles = self.parse_articles(content)
        
        # 提取引用
        references = self.extract_references(articles)
        
        # 构建文档
        law_doc = LawDocument(
            id=law_id,
            name=detail.get("name", law_name),
            category=detail.get("category", "法律"),
            status=detail.get("status", "现行"),
            publish_date=detail.get("publishDate", ""),
            effective_date=detail.get("effectiveDate", ""),
            source=self.BASE_URL,
            articles=[a.to_dict() for a in articles],
            references=references,
        )
        
        return law_doc
    
    async def crawl_all_important(self) -> list[LawDocument]:
        """爬取所有重要法规"""
        laws = []
        
        for law_name in self.IMPORTANT_LAWS:
            law_doc = await self.crawl_law(law_name)
            if law_doc:
                laws.append(law_doc)
                # 保存到文件
                self.save_law(law_doc)
                logger.success(f"爬取完成: {law_name} ({len(law_doc.articles)} 条)")
            
            # 避免请求过快
            await asyncio.sleep(1)
        
        return laws
    
    def save_law(self, law: LawDocument):
        """保存法规到文件"""
        filename = f"{law.name}.json"
        filepath = self.output_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(law.to_dict(), f, ensure_ascii=False, indent=2)
        
        logger.info(f"保存法规: {filepath}")
    
    async def run(self):
        """运行爬虫"""
        logger.info("开始爬取法规数据...")
        
        laws = await self.crawl_all_important()
        
        # 保存索引
        index = {
            "total": len(laws),
            "crawl_time": datetime.now().isoformat(),
            "laws": [{"name": l.name, "id": l.id, "articles": len(l.articles)} for l in laws]
        }
        
        index_path = self.output_dir / "index.json"
        with open(index_path, 'w', encoding='utf-8') as f:
            json.dump(index, f, ensure_ascii=False, indent=2)
        
        logger.success(f"爬取完成！共 {len(laws)} 部法规")
        
        return laws


async def main():
    """主函数"""
    crawler = LawCrawler()
    try:
        await crawler.run()
    finally:
        await crawler.close()


if __name__ == "__main__":
    asyncio.run(main())