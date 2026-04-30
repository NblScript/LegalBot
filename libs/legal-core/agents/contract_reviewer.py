"""
合同审查 Agent - 租赁合同风险识别
"""

import re
from dataclasses import dataclass
from typing import Optional
from enum import Enum


class RiskLevel(Enum):
    """风险等级"""
    HIGH = "高风险"
    MEDIUM = "中风险"
    LOW = "低风险"
    INFO = "提示"


@dataclass
class RiskItem:
    """风险项"""
    level: RiskLevel
    clause_num: str
    clause_content: str
    risk_type: str
    description: str
    suggestion: str
    law_reference: Optional[str] = None
    
    def to_dict(self):
        return {
            "level": self.level.value,
            "clause_num": self.clause_num,
            "clause_content": self.clause_content,
            "risk_type": self.risk_type,
            "description": self.description,
            "suggestion": self.suggestion,
            "law_reference": self.law_reference
        }


class LeaseContractReviewer:
    """租赁合同审查 Agent"""
    
    # 高风险条款特征
    HIGH_RISK_PATTERNS = [
        {
            "pattern": r'违约金.*?\d+万',
            "type": "违约金过高",
            "desc": "违约金金额过高，可能超过实际损失的30%",
            "suggestion": "建议约定违约金不超过月租金的1-2倍",
            "law": "民法典第585条"
        },
        {
            "pattern": r'概不负责|不承担任何责任',
            "type": "免责条款",
            "desc": "出租方单方免除自身责任，可能构成无效条款",
            "suggestion": "建议删除或修改为合理分担责任",
            "law": "民法典第497条"
        },
        {
            "pattern": r'中途退租.*不退押金|押金不予退还',
            "type": "押金条款不公平",
            "desc": "押金扣除条件不明确，可能损害承租人权益",
            "suggestion": "建议明确押金退还条件和时限",
            "law": "民法典第714条"
        },
        {
            "pattern": r'房东可随时收回房屋',
            "type": "解除权不对等",
            "desc": "出租方单方解除权过于宽泛，侵犯承租人稳定居住权",
            "suggestion": "建议限定解除条件，如需提前30天书面通知",
            "law": "民法典第711条"
        },
    ]
    
    # 中风险条款特征
    MEDIUM_RISK_PATTERNS = [
        {
            "pattern": r'水电费.*承租人承担',
            "type": "费用承担不明",
            "desc": "水电费用承担约定不够明确",
            "suggestion": "建议明确水电费用的计算方式和缴纳主体",
            "law": None
        },
        {
            "pattern": r'维修.*承租人负责',
            "type": "维修责任转移",
            "desc": "将房屋维修责任完全转移给承租人可能不公平",
            "suggestion": "建议区分日常维修和重大维修责任",
            "law": "民法典第712条"
        },
        {
            "pattern": r'转租.*禁止|不得转租',
            "type": "转租限制",
            "desc": "转租限制可能过于严格",
            "suggestion": "建议约定经出租人同意可转租",
            "law": "民法典第716条"
        },
        {
            "pattern": r'涨租.*房东.*决定',
            "type": "租金调整权",
            "desc": "出租方单方决定涨租，可能侵犯承租人权益",
            "suggestion": "建议约定涨幅上限或协商机制",
            "law": None
        },
    ]
    
    # 必备条款检查
    REQUIRED_CLAUSES = [
        {
            "name": "租金条款",
            "keywords": ["租金", "每月租金", "月租"],
            "importance": "必须",
            "law": "民法典第703条"
        },
        {
            "name": "租赁期限",
            "keywords": ["租期", "租赁期限", "期限"],
            "importance": "必须",
            "law": "民法典第704条"
        },
        {
            "name": "房屋信息",
            "keywords": ["房屋坐落", "地址", "房屋面积"],
            "importance": "必须",
            "law": "民法典第704条"
        },
        {
            "name": "押金条款",
            "keywords": ["押金", "保证金"],
            "importance": "重要",
            "law": None
        },
        {
            "name": "维修责任",
            "keywords": ["维修", "修缮"],
            "importance": "重要",
            "law": "民法典第712条"
        },
        {
            "name": "违约责任",
            "keywords": ["违约", "违约金"],
            "importance": "重要",
            "law": "民法典第577条"
        },
        {
            "name": "解除条件",
            "keywords": ["解除", "终止", "退租"],
            "importance": "重要",
            "law": "民法典第563条"
        },
    ]
    
    def __init__(self):
        pass
    
    def review(self, contract: dict) -> dict:
        """审查合同"""
        result = {
            "contract_title": contract.get("title", "未命名合同"),
            "risks": [],
            "missing_clauses": [],
            "summary": {},
            "score": 100
        }
        
        clauses = contract.get("clauses", [])
        clause_contents = " ".join([c["content"] for c in clauses])
        
        # 1. 检查高风险条款
        for pattern_info in self.HIGH_RISK_PATTERNS:
            for clause in clauses:
                if re.search(pattern_info["pattern"], clause["content"]):
                    result["risks"].append(RiskItem(
                        level=RiskLevel.HIGH,
                        clause_num=clause["number"],
                        clause_content=clause["content"][:100],
                        risk_type=pattern_info["type"],
                        description=pattern_info["desc"],
                        suggestion=pattern_info["suggestion"],
                        law_reference=pattern_info["law"]
                    ).to_dict())
                    result["score"] -= 15
        
        # 2. 检查中风险条款
        for pattern_info in self.MEDIUM_RISK_PATTERNS:
            for clause in clauses:
                if re.search(pattern_info["pattern"], clause["content"]):
                    result["risks"].append(RiskItem(
                        level=RiskLevel.MEDIUM,
                        clause_num=clause["number"],
                        clause_content=clause["content"][:100],
                        risk_type=pattern_info["type"],
                        description=pattern_info["desc"],
                        suggestion=pattern_info["suggestion"],
                        law_reference=pattern_info["law"]
                    ).to_dict())
                    result["score"] -= 8
        
        # 3. 检查必备条款
        for required in self.REQUIRED_CLAUSES:
            found = False
            for keyword in required["keywords"]:
                if keyword in clause_contents:
                    found = True
                    break
            
            if not found:
                result["missing_clauses"].append({
                    "name": required["name"],
                    "importance": required["importance"],
                    "law_reference": required["law"]
                })
                result["score"] -= 5
        
        # 4. 生成摘要
        high_risks = len([r for r in result["risks"] if r["level"] == "高风险"])
        medium_risks = len([r for r in result["risks"] if r["level"] == "中风险"])
        
        result["summary"] = {
            "total_risks": len(result["risks"]),
            "high_risks": high_risks,
            "medium_risks": medium_risks,
            "missing_clauses": len(result["missing_clauses"]),
            "score": max(0, result["score"]),
            "conclusion": self._generate_conclusion(result)
        }
        
        return result
    
    def _generate_conclusion(self, result: dict) -> str:
        """生成审查结论"""
        score = result["score"]
        
        if score >= 90:
            return "合同整体规范，风险较低，建议签署前再次确认关键条款。"
        elif score >= 70:
            return "合同存在一定风险，建议修改风险条款后再签署。"
        elif score >= 50:
            return "合同存在较多风险，强烈建议修改后再签署。"
        else:
            return "合同风险较高，多处条款对承租人不公平，不建议直接签署。"
    
    def generate_report(self, review_result: dict) -> str:
        """生成审查报告"""
        lines = []
        lines.append("=" * 50)
        lines.append("        租赁合同审查报告")
        lines.append("=" * 50)
        lines.append(f"\n合同名称: {review_result['contract_title']}")
        lines.append(f"审查评分: {review_result['summary']['score']} 分")
        lines.append(f"审查结论: {review_result['summary']['conclusion']}")
        lines.append("\n" + "-" * 50)
        
        # 风险条款
        if review_result["risks"]:
            lines.append("\n【风险条款】")
            for risk in review_result["risks"]:
                lines.append(f"\n{risk['level']}: {risk['risk_type']}")
                lines.append(f"  条款{risk['clause_num']}: {risk['clause_content'][:50]}...")
                lines.append(f"  风险说明: {risk['description']}")
                lines.append(f"  修改建议: {risk['suggestion']}")
                if risk['law_reference']:
                    lines.append(f"  法律依据: {risk['law_reference']}")
        
        # 缺失条款
        if review_result["missing_clauses"]:
            lines.append("\n【缺失条款】")
            for missing in review_result["missing_clauses"]:
                importance = f"[{missing['importance']}]" if missing['importance'] == "必须" else ""
                lines.append(f"  - {missing['name']} {importance}")
                if missing['law_reference']:
                    lines.append(f"    法律依据: {missing['law_reference']}")
        
        lines.append("\n" + "=" * 50)
        lines.append("        审查完成")
        lines.append("=" * 50)
        
        return "\n".join(lines)


# 使用示例
if __name__ == "__main__":
    # 测试合同
    test_contract = {
        "title": "房屋租赁合同",
        "clauses": [
            {"number": "1", "content": "出租人：张三，身份证号：xxx"},
            {"number": "2", "content": "承租人：李四，身份证号：xxx"},
            {"number": "3", "content": "房屋地址：北京市朝阳区xxx"},
            {"number": "4", "content": "租金每月5000元，押一付三"},
            {"number": "5", "content": "租期自2024年1月1日至2024年12月31日"},
            {"number": "6", "content": "如违约，违约金10万元，房东可随时收回房屋"},
            {"number": "7", "content": "水电费由承租人承担，房东概不负责"},
            {"number": "8", "content": "房屋维修由承租人负责"},
        ]
    }
    
    reviewer = LeaseContractReviewer()
    result = reviewer.review(test_contract)
    report = reviewer.generate_report(result)
    print(report)