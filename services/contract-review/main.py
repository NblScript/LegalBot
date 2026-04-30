"""
合同审查服务 - 租赁合同风险审查
"""

import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import Optional
from loguru import logger

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from libs.legal_core.parser.document_parser import ContractParser
from libs.legal_core.agents.contract_reviewer import LeaseContractReviewer


app = FastAPI(title="合同审查服务", version="1.0.0")

contract_parser = ContractParser()
reviewer = LeaseContractReviewer()


# ========== 数据模型 ==========

class ReviewRequest(BaseModel):
    contract_text: str
    contract_type: str = "lease"  # lease, labor, sales


class ReviewResponse(BaseModel):
    success: bool
    data: dict
    report: str


# ========== API 端点 ==========

@app.get("/health")
async def health():
    return {"status": "ok", "service": "contract-review"}


@app.post("/review", response_model=ReviewResponse)
async def review_contract(request: ReviewRequest):
    """审查合同"""
    try:
        # 1. 解析合同
        contract = contract_parser.parse_contract(request.contract_text)
        
        # 2. 提取关键信息
        parties = contract_parser.extract_parties(contract)
        key_terms = contract_parser.extract_key_terms(contract)
        
        contract["parties"] = parties
        contract["key_terms"] = key_terms
        
        # 3. 审查风险
        review_result = reviewer.review(contract)
        
        # 4. 生成报告
        report = reviewer.generate_report(review_result)
        
        return ReviewResponse(
            success=True,
            data={
                "contract": contract,
                "review": review_result
            },
            report=report
        )
    except Exception as e:
        logger.error(f"审查失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/upload")
async def upload_contract(file: UploadFile = File(...)):
    """上传合同文件"""
    try:
        content = await file.read()
        
        # 根据文件类型解析
        if file.filename.endswith('.pdf'):
            import fitz  # PyMuPDF
            doc = fitz.open(stream=content, filetype="pdf")
            text = "\n".join([page.get_text() for page in doc])
        elif file.filename.endswith('.docx'):
            from docx import Document
            doc = Document(stream=content)
            text = "\n".join([para.text for para in doc.paragraphs])
        else:
            text = content.decode('utf-8', errors='ignore')
        
        # 审查合同
        contract = contract_parser.parse_contract(text)
        review_result = reviewer.review(contract)
        report = reviewer.generate_report(review_result)
        
        return {
            "success": True,
            "filename": file.filename,
            "data": {
                "contract": contract,
                "review": review_result
            },
            "report": report
        }
    except Exception as e:
        logger.error(f"上传处理失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/templates")
async def list_templates():
    """获取合同模板列表"""
    return {
        "success": True,
        "data": [
            {
                "id": "lease_standard",
                "name": "标准房屋租赁合同",
                "type": "lease",
                "description": "适用于普通住宅租赁"
            },
            {
                "id": "lease_commercial",
                "name": "商业用房租赁合同",
                "type": "lease",
                "description": "适用于商铺、写字楼租赁"
            }
        ]
    }


@app.get("/templates/{template_id}")
async def get_template(template_id: str):
    """获取合同模板"""
    templates = {
        "lease_standard": """
房屋租赁合同

一、出租人信息
出租人（甲方）：
身份证号：
联系电话：

二、承租人信息
承租人（乙方）：
身份证号：
联系电话：

三、房屋基本情况
房屋坐落：
建筑面积： 平方米
房屋用途：居住

四、租赁期限
租赁期限自 年 月 日起至 年 月 日止。

五、租金及支付方式
1. 月租金为人民币 元（大写： ）
2. 支付方式：押一付三/押一付一
3. 支付时间：每月 日前支付下月租金

六、押金
押金为人民币 元，租赁期满且无违约情形时，甲方应在 日内全额退还。

七、房屋使用
1. 乙方应按约定用途使用房屋
2. 未经甲方书面同意，乙方不得转租

八、维修责任
1. 房屋主体结构及固定设施由甲方负责维修
2. 因乙方使用不当造成的损坏由乙方负责维修

九、合同解除
1. 经双方协商一致可解除合同
2. 一方严重违约，另一方有权解除合同

十、违约责任
1. 甲方违约，应退还剩余租金并赔偿乙方损失
2. 乙方违约，甲方有权扣除押金并要求赔偿损失

十一、争议解决
本合同发生争议，双方协商解决；协商不成的，可向房屋所在地人民法院起诉。

十二、其他约定


甲方（签字）：          乙方（签字）：
日期：      年    月    日
"""
    }
    
    if template_id not in templates:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    return {
        "success": True,
        "data": {
            "id": template_id,
            "content": templates[template_id]
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)