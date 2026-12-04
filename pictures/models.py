from django.core.validators import MaxValueValidator
from django.db import models
from django.db.models.functions import Lower

from pictures.validators import HashtagValidator


class Tag(models.Model):
    name = models.CharField(max_length=100, primary_key=True, validators=[HashtagValidator])

    class Meta:
        constraints = (models.UniqueConstraint(Lower("name"), name="tag_name_ci_unique"),)
        ordering = ("name",)

    def __str__(self):
        return self.name


class Author(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        DORMANT = "dormant", "Dormant"
        STALE = "stale", "Stale"
        RESTRICTED = "restricted", "Restricted"
        DISCONTINUED = "discontinued", "Discontinued"

    class SourceType(models.TextChoices):
        PUBLICATION = "publication", "Publication"
        PHOTOGRAPHER = "photographer", "Photographer"
        MODEL = "model", "Model"
        UNAUTHORIZED = "unauthorized", "Unauthorized"

    handle = models.CharField(max_length=100, primary_key=True)
    name = models.CharField(max_length=1000, blank=True, default="")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    source_type = models.CharField(max_length=20, choices=SourceType.choices, default=SourceType.MODEL)
    page = models.URLField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("handle",)
        constraints = (models.UniqueConstraint(Lower("handle"), name="author_handle_ci_unique"),)

    def __str__(self):
        return self.handle

    def save(self, *args, **kwargs):
        if not self.page:
            self.page = f"https://example.com/{self.handle}"
        self.full_clean()
        super().save(*args, **kwargs)


class Collection(models.Model):
    id = models.CharField(primary_key=True, max_length=50)
    author = models.ForeignKey(Author, on_delete=models.CASCADE, related_name="collections")
    source = models.URLField()
    detail = models.TextField(max_length=1000, blank=True)
    published_at = models.DateTimeField()

    class Meta:
        ordering = ("-published_at",)

    def __str__(self):
        return f"Collection #{self.pk}"


def thumbnail_path(instance: "Picture", filename: str):
    return f"pictures/thumbnails/{instance.collection.author}/{filename}"


def original_image_path(instance: "Picture", filename: str):
    return f"pictures/originals/{instance.collection.author}/{filename}"


class Picture(models.Model):
    collection = models.ForeignKey(Collection, on_delete=models.CASCADE, related_name="pictures")
    position = models.PositiveSmallIntegerField(default=1)
    thumbnail = models.ImageField(upload_to=thumbnail_path, null=True)
    original = models.ImageField(upload_to=original_image_path, null=True)
    tags = models.ManyToManyField(Tag, related_name="pictures", blank=True)
    # Image hashes
    sha256 = models.CharField(max_length=64, db_index=True, unique=True, null=True)
    phash = models.CharField(max_length=16, db_index=True, null=True)
    # Image dimensions
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    megapixels = models.FloatField(null=True, blank=True)
    # Resolution
    resolution_score = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MaxValueValidator(100)])
    # Sharpness
    sharpness = models.FloatField(null=True, blank=True)
    sharpness_score = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MaxValueValidator(100)])
    # Clipping (percentages from 0 to 100)
    shadow_percentage = models.FloatField(null=True, blank=True)
    highlight_percentage = models.FloatField(null=True, blank=True)
    clipping_score = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MaxValueValidator(100)])
    # Noise
    noise = models.FloatField(null=True, blank=True)
    noise_score = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MaxValueValidator(100)])
    # Exposure and contrast
    median_luminance = models.FloatField(null=True, blank=True)
    luminance_contrast = models.FloatField(null=True, blank=True)
    # Analysis metadata
    analysis_version = models.CharField(max_length=20, null=True, blank=True)  # FIXME: not sure
    analyzed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-collection__published_at", "position", "pk")
        constraints = (
            models.UniqueConstraint(fields=("collection", "position"), name="picture_collection_position_unique"),
        )

    def __str__(self):
        return f"Picture #{self.pk}"

    def populate_hashes(self):
        from pictures.utils import calculate_hash, calculate_phash

        if not self.original:
            return
        try:
            self.sha256 = calculate_hash(self.original)
            self.phash = calculate_phash(self.original)
        except Exception:  # noqa: BLE001
            print(f"Failed to calculate sha256/phash for {self.original.name}")

    def save(self, *args, **kwargs):
        if not self.sha256 or not self.phash:
            self.populate_hashes()
        return super().save(*args, **kwargs)
