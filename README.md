# LegalBot - AI 法律助手

智能法律文档 RAG 系统，专注于租赁合同审查和法律问答。

## 功能特性

- **法规智能检索** - 爬取国家法律法规数据库，语义检索法律条文
- **租赁合同审查** - 自动识别风险条款、缺漏条款，生成审查报告
- **法律问答** - 基于法规库的专业法律问答，精确引用法条
- **法律文书辅助** - 租赁合同模板生成

## 快速开始

```bash
# 克隆项目
git clone https://github.com/NblScript/LegalBot.git
cd LegalBot

# 配置环境
cp .env.example .env
# 编辑 .env 填写 API Key

# 安装依赖
pip install -r requirements.txt

# 启动服务
make up
```

## 项目结构

```
legalbot/
├── services/           # 微服务
│   ├── law-retrieval/  # 法规检索服务
│   ├── contract-review/ # 合同审查服务
│   └── chat/           # 对话服务
├── crawlers/           # 数据爬虫
│   └── law_crawler.py  # 法规爬虫
├── libs/legal-core/    # 法律核心库
│   ├── parser/         # 法律文档解析器
│   ├── graph/          # 法律知识图谱
│   └── agents/         # AI Agent
├── web/                # 前端界面
├── data/               # 数据存储
│   ├── laws/           # 法规数据
│   ├── contracts/      # 合同模板
│   └── cases/          # 案例数据
├── config/             # 配置文件
├── scripts/            # 工具脚本
└── docs/               # 文档
```

## MVP 功能

1. 法规爬取与检索
2. 租赁合同风险审查
3. 法律问答（租房相关）