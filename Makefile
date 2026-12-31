PY ?= python
.PHONY: all data analysis site test lint
all: data analysis site

data:
	$(PY) src/load.py

# policy.py comes first: later steps read the promises it stores
analysis:
	$(PY) src/findings.py
	$(PY) src/policy.py
	$(PY) src/promise_model.py
	$(PY) src/operations.py
	$(PY) src/customers.py
	$(PY) src/quality.py
	$(PY) src/experiments.py
	$(PY) src/cube.py

site:
	$(PY) src/build.py
	$(PY) src/brief.py

lint:
	ruff check .

test:
	$(PY) -m pytest -q
