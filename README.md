# image-collection

Image collection and organization application built with Django and Django REST Framework. The application provides a structured way to store pictures, organize them into collections, and apply descriptive tags and contextual metadata.

## Useful commands

### Build image

```sh
docker compose build
```

### Start application

```sh
docker compose up -d
```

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
