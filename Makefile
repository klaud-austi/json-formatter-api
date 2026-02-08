.PHONY: install test run build deploy fly-deploy railway-deploy render-deploy docker-build docker-run

install:
	pip install -r requirements.txt

test:
	python -m pytest tests/ -v

run:
	uvicorn app:app --reload --host 0.0.0.0 --port 8000

build:
	docker build -t json-formatter .

docker-run:
	docker run -p 8080:8080 --env-file .env json-formatter

fly-deploy:
	flyctl deploy

fly-secrets:
	@echo "Set Stripe secrets with:"
	@echo "flyctl secrets set STRIPE_SECRET_KEY=... STRIPE_WEBHOOK_SECRET=..."

railway-deploy:
	railway up

render-deploy:
	@echo "Connect GitHub repo to Render.com"
