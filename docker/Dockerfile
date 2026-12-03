# ----------------------------------
# Frontend build
# ----------------------------------
FROM node:22-alpine AS frontend-build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY tsconfig.json ./
COPY pictures/frontend ./pictures/frontend

RUN npm run build


# ----------------------------------
# Django application
# ----------------------------------
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
COPY --from=frontend-build \
    /app/pictures/static/pictures/dist/ \
    /app/pictures/static/pictures/dist/

RUN mkdir -p /app/data/media

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]