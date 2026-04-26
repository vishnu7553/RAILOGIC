.PHONY: help setup install run index clean

# Variables
VENV = env
PYTHON = $(VENV)/bin/python
PIP = $(VENV)/bin/pip

help:
	@echo "========================================"
	@echo "      RAILOGIC Project Automation       "
	@echo "========================================"
	@echo "Available commands:"
	@echo "  make setup    - Creates virtualenv and installs dependencies"
	@echo "  make install  - Installs/updates dependencies from requirements.txt"
	@echo "  make run      - Runs the Flask application (app.py)"
	@echo "  make index    - Runs the knowledge indexer to build the knowledge tree"
	@echo "  make clean    - Removes cache files and database (use with caution)"
	@echo "========================================"

$(PYTHON):
	@echo "Creating virtual environment..."
	python3 -m venv $(VENV)

setup: $(PYTHON) install
	@echo "Setup complete. You can now run 'make run' to start the application."

install: $(PYTHON)
	@echo "Installing dependencies..."
	$(PIP) install -r requirements.txt

run: $(PYTHON)
	@echo "Starting RAILOGIC..."
	$(PYTHON) app.py

index: $(PYTHON)
	@echo "Running Knowledge Indexer..."
	$(PYTHON) src/indexer.py

clean:
	@echo "Cleaning cache files..."
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	@echo "Note: If you want to delete the database and virtualenv, do it manually:"
	@echo "  rm -rf env/ users.db"
