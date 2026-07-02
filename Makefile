.PHONY: install dev api litellm-proxy demo test lint format docker-up docker-down

install:
	pip install -e ".[dev]"
	crawl4ai-setup

litellm-proxy:
	export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && litellm --config litellm_config.yaml --port 4000

dev:
	python -m coldsignal.ui.app

api:
	uvicorn coldsignal.api.main:app --reload --port 8000

demo:
	python main.py --url https://stripe.com --demo

test:
	pytest tests/ -v

lint:
	ruff check .

format:
	ruff format .

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down
