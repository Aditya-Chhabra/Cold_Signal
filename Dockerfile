FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml .
RUN pip install -e ".[dev]" && crawl4ai-setup

COPY . .

EXPOSE 8000 7860
