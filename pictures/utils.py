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

    image = Image.open(file)
    return str(imagehash.phash(image))
