from django.core.files import File


def calculate_hash(file: File):
    import hashlib

    hasher = hashlib.sha256()
    for chunk in file.chunks():
        hasher.update(chunk)
    return hasher.hexdigest()


def calculate_phash(file: File):
    import imagehash
    from PIL import Image

    file.seek(0)
    image = Image.open(file)
    return str(imagehash.phash(image))


def fetch_image(url: str):
    import mimetypes
    import os

    import requests

    response = requests.get(url, timeout=10)
    response.raise_for_status()
    content_type = response.headers.get("Content-Type")
    extension = mimetypes.guess_extension(content_type) or ".jpg"  # Default to .jpg if unknown
    file_name = os.path.splitext(os.path.basename(url))[0] + extension
    return file_name, response.content
