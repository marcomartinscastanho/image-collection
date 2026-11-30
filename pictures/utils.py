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
    from mimetypes import guess_extension
    from pathlib import PurePosixPath
    from urllib.parse import unquote, urlparse

    import requests

    response = requests.get(url, timeout=10)
    response.raise_for_status()
    content_type = response.headers.get("Content-Type", "").split(";")[0].strip()
    extension = guess_extension(content_type) if content_type.startswith("image/") else None
    extension = extension or ".jpg"
    filename = unquote(PurePosixPath(urlparse(url).path).name)
    stem = PurePosixPath(filename).stem or "image"
    return f"{stem}{extension}", response.content
