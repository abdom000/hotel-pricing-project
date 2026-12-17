# Every command of this project. "make" alone prints the list.
# All tools are inside this folder: .venv (server), node_modules (screens), .browsers (tests).

export PYTHONPATH := server
export PLAYWRIGHT_BROWSERS_PATH := .browsers

PYTHON := .venv/bin/python
NPX := npx --no-install

# Show every problem in one run, not only the first one.
MAKEFLAGS += --keep-going

.PHONY: help install versions migrate setup sample serve container format check style types build \
	test-server test-screens

help:
	@echo "make install         install all tools inside this folder"
	@echo "make migrate         create the database, or bring its tables up to date"
	@echo "make setup           load the hotels, accounts, holidays and seasons in data/"
	@echo "make sample          add invented room types and events (SIZE=large: many of them)"
	@echo "make serve           build the screens and start the server"
	@echo "make container       start the website in Docker, with the limits of the server on Amvera"
	@echo "make check           build the project and run every check and every test"
	@echo "make check PHASE=1   the same, with only the tests of phase 1 and of earlier phases"
	@echo "make format          rewrite the code in the agreed style"

install:
	python3 -m venv .venv
	$(PYTHON) -m pip install --quiet --upgrade pip
	$(PYTHON) -m pip install --quiet -r requirements-dev.txt -c constraints.txt
	npm ci --no-fund --no-audit
	$(NPX) playwright install --only-shell chromium firefox webkit

# After changing a version in requirements.txt or requirements-dev.txt.
versions:
	$(PYTHON) -m pip install --quiet -r requirements-dev.txt
	@echo '# Exact versions of everything that requirements-dev.txt needs. Written by "make versions".' > constraints.txt
	$(PYTHON) -m pip freeze --exclude pip --exclude setuptools >> constraints.txt

# The settings come from the file .env (README.md, "Start").
SERVER := $(if $(wildcard .env),.venv/bin/dotenv run --) $(PYTHON) -m hotel_pricing
SIZE := small

migrate setup serve:
	$(SERVER) $@

# The server delivers the built screens (docs/09, "Two applications").
serve test-server test-screens: build

sample:
	$(SERVER) sample $(SIZE)

# The same container as on Amvera, with the limits of its plan (ADR-012). Its database stays in
# Docker, in the volume "hotel-pricing-data".
container:
	docker build --tag hotel-pricing .
	docker run --rm --cpus 0.25 --memory 500m --memory-swap 500m --publish 127.0.0.1:8000:8000 \
		--env-file .env --env DATABASE_PATH=/data/hotel.db --env SAMPLE_DATA=$(SIZE) \
		--volume hotel-pricing-data:/data hotel-pricing

check: style types build test-server test-screens
	@echo "make check: everything passed."

format:
	$(PYTHON) -m ruff check --quiet --fix --exit-zero server tests
	$(PYTHON) -m ruff format --quiet server tests
	$(NPX) biome check --write

style:
	$(PYTHON) -m ruff check --quiet server tests
	$(PYTHON) -m ruff format --quiet --check server tests
	$(NPX) biome check

# The types of the server's answers are always made from the server itself (ADR-010).
types:
	$(PYTHON) -m mypy
	mkdir -p generated
	$(PYTHON) -m hotel_pricing.description > generated/server.json
	$(NPX) openapi-typescript generated/server.json --output generated/server.ts
	$(NPX) tsc

build:
	$(NPX) vite build --logLevel warn

test-server:
	$(PYTHON) -m pytest $(if $(PHASE),--phase=$(PHASE))

test-screens:
	$(NPX) playwright test --pass-with-no-tests
