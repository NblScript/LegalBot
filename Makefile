.PHONY: install run crawl test clean help

help:
	@echo "LegalBot - AI法律助手"
	@echo ""
	@echo "使用方法:"
	@echo "  make install     安装依赖"
	@echo "  make run         启动服务"
	@echo "  make crawl       爬取法规数据"
	@echo "  make test        运行测试"
	@echo "  make clean       清理临时文件"
	@echo ""
	@echo "Docker:"
	@echo "  make build       构建 Docker 镜像"
	@echo "  make up          启动 Docker 服务"
	@echo "  make down        停止 Docker 服务"
	@echo "  make logs        查看日志"

install:
	pip install -r requirements.txt
	playwright install chromium

run:
	uvicorn services.law-retrieval.main:app --host 0.0.0.0 --port 8001 & \
	uvicorn services.contract-review.main:app --host 0.0.0.0 --port 8002 & \
	uvicorn services.chat.main:app --host 0.0.0.0 --port 8003 & \
	echo "服务已启动: http://localhost:8000"

crawl:
	python crawlers/law_crawler.py

test:
	pytest tests/ -v

build:
	docker-compose build

up:
	docker-compose up -d
	@echo "服务已启动: http://localhost:8000"

down:
	docker-compose down

logs:
	docker-compose logs -f

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache