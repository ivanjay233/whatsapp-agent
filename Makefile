.PHONY: install install-dev test example clean lint format

install:
	pip install -e .

install-dev:
	pip install -e ".[dev]"
	pip install pytest pytest-asyncio pytest-mock httpx pytest-httpx

test:
	python -m pytest tests/ -v --tb=short

example:
	python -m examples.send_message --help

clean:
	rm -rf build/ dist/ *.egg-info/ .pytest_cache/ __pycache__/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name '*.pyc' -delete

lint:
	python -m pip install ruff
	python -m ruff check whatsapp_agent/ tests/

format:
	python -m pip install ruff
	python -m ruff format whatsapp_agent/ tests/
