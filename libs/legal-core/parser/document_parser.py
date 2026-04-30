"""
法律核心库 - 文档解析器
解析法律文档的层级结构、条文编号、引用关系
"""

import re
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class LawLevel(Enum):
    """法律层级"""
    CONSTITUTION = "宪法"
    LAW = "法律"
    ADMIN_REGULATION = "行政法规"
    DEPT_REGULATION = "部门规章"
    LOCAL_REGULATION = "地方性法规"
    JUDICIAL_INTERPRETATION = "司法解释"


class ArticleLevel(Enum):
    """条文层级"""
    ARTICLE = 1      # 条
    PARAGRAPH = 2    # 款
    ITEM = 3         # 项


@dataclass
class ParsedArticle:
    """解析后的条文"""
    number: str                    # 编号 (如 "第十条")
    level: ArticleLevel           # 层级
    content: str                   # 内容
    parent: Optional[str] = None   # 父级编号
    children: list = field(default_factory=list)
    
    def to_dict(self):
        return {
            "number": self.number,
            "level": self.level.name,
            "content": self.content,
            "parent": self.parent,
            "children": self.children
        }


class LegalDocumentParser:
    """法律文档解析器"""
    
    # 中文数字映射
    CHINESE_NUM_MAP = {
        "零": 0, "一": 1, "二": 2, "三": 3, "四": 4,
        "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
        "十": 10, "百": 100
    }
    
    # 条文编号正则
    ARTICLE_PATTERN = re.compile(r'^第([一二三四五六七八九十百零]+)条')
    
    # 款编号正则（数字开头）
    PARAGRAPH_PATTERN = re.compile(r'^(\d+)\.')
    
    # 项编号正则（括号数字或中文数字）
    ITEM_PATTERN = re.compile(r'^[（(]([一二三四五六七八九十]+)[)）]')
    
    # 引用正则
    REFERENCE_PATTERNS = [
        re.compile(r'《(.+?)》'),
        re.compile(r'第([一二三四五六七八九十百零]+)条'),
        re.compile(r'本法第([一二三四五六七八九十百零]+)条'),
    ]
    
    def __init__(self):
        pass
    
    def chinese_to_int(self, chinese: str) -> int:
        """中文数字转整数"""
        if not chinese:
            return 0
        
        # 简单情况
        if chinese in self.CHINESE_NUM_MAP:
            return self.CHINESE_NUM_MAP[chinese]
        
        # 复杂数字（如二十一）
        result = 0
        temp = 0
        
        for char in chinese:
            num = self.CHINESE_NUM_MAP.get(char, 0)
            if num >= 10:
                result += temp * num if temp > 0 else num
                temp = 0
            else:
                temp = temp * 10 + num
        
        result += temp
        return result
    
    def parse_document(self, text: str) -> list[ParsedArticle]:
        """解析法律文档"""
        articles = []
        lines = text.strip().split('\n')
        
        current_article = None
        current_paragraph = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 尝试匹配条文
            article_match = self.ARTICLE_PATTERN.match(line)
            if article_match:
                # 保存上一个条文
                if current_article:
                    articles.append(current_article)
                
                number = f"第{article_match.group(1)}条"
                current_article = ParsedArticle(
                    number=number,
                    level=ArticleLevel.ARTICLE,
                    content=line[len(number):].strip()
                )
                current_paragraph = None
                continue
            
            # 尝试匹配款
            paragraph_match = self.PARAGRAPH_PATTERN.match(line)
            if paragraph_match and current_article:
                para_num = paragraph_match.group(1)
                current_paragraph = ParsedArticle(
                    number=f"{current_article.number}第{para_num}款",
                    level=ArticleLevel.PARAGRAPH,
                    content=line[len(para_num)+1:].strip(),
                    parent=current_article.number
                )
                current_article.children.append(current_paragraph.number)
                articles.append(current_paragraph)
                continue
            
            # 尝试匹配项
            item_match = self.ITEM_PATTERN.match(line)
            if item_match and current_article:
                item_num = f"第{item_match.group(1)}项"
                parent = current_paragraph.number if current_paragraph else current_article.number
                item = ParsedArticle(
                    number=f"{parent}{item_num}",
                    level=ArticleLevel.ITEM,
                    content=line[item_match.end():].strip(),
                    parent=parent
                )
                articles.append(item)
                continue
            
            # 普通文本，追加到当前条文
            if current_article:
                current_article.content += '\n' + line
        
        # 保存最后一个条文
        if current_article:
            articles.append(current_article)
        
        return articles
    
    def extract_references(self, text: str) -> list[dict]:
        """提取引用关系"""
        references = []
        
        # 提取引用的法律名称
        law_refs = self.REFERENCE_PATTERNS[0].findall(text)
        
        # 提取引用的条文编号
        article_refs = []
        for pattern in self.REFERENCE_PATTERNS[1:]:
            article_refs.extend(pattern.findall(text))
        
        return {
            "laws": law_refs,
            "articles": [f"第{a}条" for a in article_refs]
        }
    
    def build_structure(self, articles: list[ParsedArticle]) -> dict:
        """构建文档结构树"""
        structure = {
            "articles": {},
            "hierarchy": []
        }
        
        for article in articles:
            structure["articles"][article.number] = article.to_dict()
            
            if article.level == ArticleLevel.ARTICLE:
                structure["hierarchy"].append({
                    "number": article.number,
                    "children": []
                })
        
        return structure


class ContractParser:
    """合同解析器"""
    
    # 合同章节正则
    SECTION_PATTERN = re.compile(r'^[一二三四五六七八九十]+[、\.](.+)$')
    
    # 合同条款编号正则
    CLAUSE_PATTERN = re.compile(r'^(\d+)\.')
    
    def __init__(self):
        pass
    
    def parse_contract(self, text: str) -> dict:
        """解析租赁合同"""
        contract = {
            "title": "",
            "parties": [],
            "sections": [],
            "clauses": [],
            "signatures": []
        }
        
        lines = text.strip().split('\n')
        current_section = None
        current_clause = None
        
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
            
            # 第一行为标题
            if i == 0 and "合同" in line:
                contract["title"] = line
                continue
            
            # 匹配章节
            section_match = self.SECTION_PATTERN.match(line)
            if section_match:
                current_section = {
                    "name": section_match.group(1),
                    "clauses": []
                }
                contract["sections"].append(current_section)
                continue
            
            # 匹配条款
            clause_match = self.CLAUSE_PATTERN.match(line)
            if clause_match:
                clause_num = clause_match.group(1)
                clause = {
                    "number": clause_num,
                    "content": line[len(clause_num)+1:].strip(),
                    "section": current_section["name"] if current_section else None,
                    "risks": []  # 风险点，后续填充
                }
                contract["clauses"].append(clause)
                if current_section:
                    current_section["clauses"].append(clause_num)
                current_clause = clause
                continue
            
            # 追加到当前条款
            if current_clause:
                current_clause["content"] += '\n' + line
        
        return contract
    
    def extract_parties(self, contract: dict) -> list[dict]:
        """提取合同当事人"""
        parties = []
        
        # 常见当事人标识
        patterns = [
            (r'出租人[：:]\s*(.+)', '出租人'),
            (r'承租人[：:]\s*(.+)', '承租人'),
            (r'甲方[：:]\s*(.+)', '甲方'),
            (r'乙方[：:]\s*(.+)', '乙方'),
        ]
        
        # 在条款中查找
        for clause in contract.get("clauses", []):
            for pattern, role in patterns:
                match = re.search(pattern, clause["content"])
                if match:
                    parties.append({
                        "role": role,
                        "name": match.group(1).strip(),
                        "clause": clause["number"]
                    })
        
        return parties
    
    def extract_key_terms(self, contract: dict) -> dict:
        """提取合同关键条款"""
        terms = {
            "rent": None,           # 租金
            "deposit": None,        # 押金
            "period": None,         # 租期
            "area": None,           # 面积
            "address": None,        # 地址
            "payment_date": None,   # 支付日期
        }
        
        # 关键信息正则
        patterns = {
            "rent": r'租金[：:每]?\s*(\d+)',
            "deposit": r'押金[：:]\s*(\d+)',
            "period": r'租期[：:从自]?\s*(.+?)(?=，|$)',
            "area": r'面积[：:]\s*(\d+)',
            "address": r'坐落[于在]?[：:]?\s*(.+?)(?=，|$)',
            "payment_date": r'每[月年][底末]?(?:前)?[：:]?\s*(\d+)[号日]',
        }
        
        for clause in contract.get("clauses", []):
            content = clause["content"]
            for key, pattern in patterns.items():
                match = re.search(pattern, content)
                if match and not terms[key]:
                    terms[key] = match.group(1).strip()
        
        return terms