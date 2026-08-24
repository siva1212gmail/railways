.PHONY: install run test test-module postman revision upgrade downgrade

# Module name for test-module (override with: make test-module m=user)
m ?=
# Migration message for revision (override with: make revision msg="add user table")
msg ?=

install:
	pip install -r requirements.txt

run:
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

test:
	pytest

test-module:
	pytest tests/modules/$(m)

postman:
	python scripts/generate_postman.py

revision:
	alembic revision --autogenerate -m "$(msg)"

upgrade:
	alembic upgrade head

downgrade:
	alembic downgrade -1
