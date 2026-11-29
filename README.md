# image-collection

Image collection and organization application built with Django and Django REST Framework. The application provides a structured way to store pictures, organize them into collections, and apply descriptive tags and contextual metadata.

## Install

```sh
docker compose build
```

## Start

```sh
docker compose up -d
```

## Other useful commands

### Stop application

```sh
docker compose down
```

### View logs

```sh
docker compose logs -f
```

### Access Django shell

```sh
docker compose exec web python manage.py shell
```

### Run migrations

```sh
docker compose exec web python manage.py migrate
```

### Create superuser

```sh
docker compose exec web python manage.py createsuperuser
```

## TODOs

- tests
- CI/CD
- on image save -> celery task to evaluate its quality
- other necessary endpoints
- migrate to PostgreSQL DB
