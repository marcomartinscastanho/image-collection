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

- make slideshow the site of "view site"
- show tags on slideshow
- dashboard for image quality
- other necessary endpoints
  - endpoint to add a Tag to a picture
  - logic to determine suggestions for tags for a given picture
    1. top tag that other pictures in the same collection have
    2. top tag that other pictures by the same author have
    3. top tag that other pictures with the same tags have (if this one already has tags)
    4. top tag that other pictures with some collection detail resemblance to this one (if this collection has detail)
- show tags suggestions on slideshow
- input to add tags (click on suggestions adds it)
- migrate to PostgreSQL DB
