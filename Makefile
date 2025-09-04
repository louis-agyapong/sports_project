# Local commands
build:
	docker compose -f docker-compose.local.yml up --build -d --remove-orphans

up:
	docker compose -f docker-compose.local.yml up -d

down:
	docker compose -f docker-compose.local.yml down

stop:
	docker compose -f docker-compose.local.yml stop

start:
	docker compose -f docker-compose.local.yml start

prune:
	docker image prune -a

vm-prune:
	docker volume prune

show-logs:
	docker compose -f docker-compose.local.yml logs

show-logs-api:
	docker compose -f docker-compose.local.yml logs django

show-logs-postgres:
	docker compose -f docker-compose.local.yml logs postgres

show-logs-mailpit:
	docker compose -f docker-compose.local.yml logs mailpit

show-logs-nginx:
	docker compose -f docker-compose.local.yml logs nginx

show-logs-redis:
	docker compose -f docker-compose.local.yml logs redis

show-logs-flower:
	docker compose -f docker-compose.local.yml logs flower

show-logs-celery:
	docker compose -f docker-compose.local.yml logs celeryworker

migrations:
	docker compose -f docker-compose.local.yml run --rm django python manage.py makemigrations

migrations-dryrun:
	docker compose -f docker-compose.local.yml run --rm django python manage.py makemigrations --dry-run

check:
	docker compose -f docker-compose.local.yml run --rm django python manage.py check

migrate:
	docker compose -f docker-compose.local.yml run --rm django python manage.py migrate

collectstatic:
	docker compose -f docker-compose.local.yml run --rm django python manage.py collectstatic --no-input \
	--clear

django-version:
	docker compose -f docker-compose.local.yml run --rm django python -m django --version

superuser:
	docker compose -f docker-compose.local.yml run --rm django python manage.py createsuperuser

down-v:
	docker compose -f docker-compose.local.yml down -v

volume:
	docker volume inspect docklabour_local_postgres_data

authors-db:
	docker compose -f docker-compose.local.yml exec postgres psql --username=debug \
	--dbname=docklabour

flake8:
	docker compose -f docker-compose.local.yml exec django flake8 .

black-check:
	docker compose -f docker-compose.local.yml exec django black --check --exclude=migrations .

black-diff:
	docker compose -f docker-compose.local.yml exec django black --diff --exclude=migrations .

black:
	docker compose -f docker-compose.local.yml exec django black --exclude=migrations .

isort-check:
	docker compose -f docker-compose.local.yml exec django isort . --check-only --skip venv
	--skip migrations

isort-diff:
	docker compose -f docker-compose.local.yml exec django isort . --diff --skip venv
	--skip migrations

isort:
	docker compose -f docker-compose.local.yml exec django isort . --skip venv --skip migrations

restart:
	docker compose -f docker-compose.local.yml restart

restart-celery:
	docker compose -f docker-compose.local.yml restart celeryworker

restart-api:
	docker compose -f docker-compose.local.yml restart django

shell:
	docker compose -f docker-compose.local.yml exec django python manage.py shell

shell_plus:
	docker compose -f docker-compose.local.yml exec django python manage.py shell_plus

stop:
	docker compose -f docker-compose.local.yml stop


start:
	docker compose -f docker-compose.local.yml start

check-deploy:
	docker compose -f docker-compose.local.yml exec django python manage.py check --deploy

flush:
	docker compose -f docker-compose.local.yml exec django python manage.py flush

startapp:
	@if [ -z "$(name)" ]; then \
		echo "Error: App name is required. Usage: make startapp name=your_app_name"; \
		exit 1; \
	fi
	@echo "Creating new app: $(name)"
	@docker compose -f docker-compose.local.yml run --rm django python manage.py startapp $(name)
	@echo "App '$(name)' created successfully."
	@echo "Don't forget to add '$(name)' to INSTALLED_APPS in your settings.py file."

pip-freeze:
	docker compose -f docker-compose.local.yml exec django pip freeze

pip-show:
	docker compose -f docker-compose.local.yml exec django pip show $(name)

# load data
loaddata:
	docker compose -f docker-compose.local.yml exec django python manage.py loaddata $(name)

# load initial data
loadinitdata:
	docker compose -f docker-compose.local.yml exec django python manage.py load_initial_data



# Production commands
deploy:
	docker compose -f docker-compose.production.yml up --build -d --remove-orphans

deploy-up:
	docker compose -f docker-compose.production.yml up -d

deploy-down:
	docker compose -f docker-compose.production.yml down

deploy-loadinitdata:
	docker compose -f docker-compose.production.yml exec django python manage.py load_initial_data


deploy-load-denominations:
	docker compose -f docker-compose.production.yml exec django python manage.py load_denominations organization/fixtures/denominations.csv


deploy-show-logs:
	docker compose -f docker-compose.production.yml logs

deploy-show-logs-api:
	docker compose -f docker-compose.production.yml logs django

deploy-show-logs-postgres:
	docker compose -f docker-compose.production.yml logs postgres

deploy-restart:
	docker compose -f docker-compose.production.yml restart

deploy-restart-api:
	docker compose -f docker-compose.production.yml restart django

deploy-stop:
	docker compose -f docker-compose.production.yml stop

deploy-start:
	docker compose -f docker-compose.production.yml start

deploy-show-logs-flower:
	docker compose -f docker-compose.production.yml logs flower

deploy-shell:
	docker compose -f docker-compose.production.yml exec django python manage.py shell

deploy-superuser:
	docker compose -f docker-compose.production.yml exec django python manage.py createsuperuser

deploy-migrate:
	docker compose -f docker-compose.production.yml exec django python manage.py migrate

deploy-db-download:
	@if [ -z "$(file)" ]; then \
		echo "Error: Filename is required. Usage: make deploy-db-download file=filename.sql.gz"; \
		exit 1; \
	fi
	docker compose -f docker-compose.production.yml run --rm awscli download $(file)

# Database management
db-backup:
	docker compose -f docker-compose.local.yml exec postgres backup

db-list-backups:
	docker compose -f docker-compose.local.yml exec postgres backups

db-restore:
	@if [ -z "$(file)" ]; then \
		echo "Error: Backup filename is required. Usage: make db-restore file=backup_filename.sql.gz"; \
		exit 1; \
	fi
	docker compose -f docker-compose.local.yml exec postgres restore $(file)

# Production versions
deploy-db-backup:
	docker compose -f docker-compose.production.yml exec postgres backup

deploy-db-list-backups:
	docker compose -f docker-compose.production.yml exec postgres backups

deploy-db-restore:
	@if [ -z "$(file)" ]; then \
		echo "Error: Backup filename is required. Usage: make deploy-db-restore file=backup_filename.sql.gz"; \
		exit 1; \
	fi
	docker compose -f docker-compose.production.yml exec postgres restore $(file)
