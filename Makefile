# Short commands for everyday work. Run `make help` to list them.
.PHONY: help install data ingest run test lint format check up down logs clean

help:  ## List commands
	@grep -E '^[a-z]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-8s %s\n", $$1, $$2}'

install:  ## Create venv and install dev dependencies
	python3 -m venv .venv && .venv/bin/pip install -q -r requirements-dev.txt

data:  ## Generate 10,000 fake orders into data/orders.csv
	.venv/bin/python -m shoppulse.generate

ingest:  ## Validate and load data/orders.csv into the database
	.venv/bin/python -m shoppulse.ingest

run:  ## Start the API with auto-reload on http://localhost:8000
	.venv/bin/uvicorn shoppulse.api:app --reload

test:  ## Run the test suite
	.venv/bin/pytest -q

lint:  ## Check code style and common bugs
	.venv/bin/ruff check . && .venv/bin/ruff format --check .

format:  ## Auto-fix style
	.venv/bin/ruff check --fix . && .venv/bin/ruff format .

check: lint test  ## Everything CI runs

up:  ## Start Postgres + API + ingest in Docker
	docker compose up -d --build

down:  ## Stop Docker services (data kept)
	docker compose down

logs:  ## Follow Docker logs
	docker compose logs -f

clean:  ## Remove local data and caches
	rm -rf data .pytest_cache .ruff_cache
