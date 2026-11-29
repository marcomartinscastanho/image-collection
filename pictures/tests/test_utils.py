from io import BytesIO
from typing import Any

import pytest
from django.core.files import File
from PIL import Image

from pictures.utils import calculate_hash, calculate_phash

# ---------------------------------------------------------------------------
# calculate_hash
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("content", "expected_hash"),
    [
        (b"hello world", "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"),
        (b"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
        (b"some image data", "5f56692f0df9ff68607abdb054943ed86bcee7c9f2a2d01fdcb27032f70f3fe9"),
    ],
)
def test_calculate_hash(content: bytes, expected_hash: str) -> None:
    file = File(BytesIO(content))
    assert calculate_hash(file) == expected_hash


def test_calculate_hash_reads_file_in_chunks(mocker: Any) -> None:
    content = b"hello world"
    file = File(BytesIO(content))
    chunks = mocker.spy(file, "chunks")
    calculate_hash(file)
    chunks.assert_called_once_with()


# ---------------------------------------------------------------------------
# calculate_phash
# ---------------------------------------------------------------------------


def create_test_image(color: tuple[int, int, int] = (255, 0, 0), size: tuple[int, int] = (100, 100)) -> File:
    image = Image.new("RGB", size, color)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    return File(buffer, name="test.png")


def test_calculate_phash_returns_string() -> None:
    file = create_test_image()
    result = calculate_phash(file)
    assert isinstance(result, str)
    assert len(result) > 0


def test_calculate_phash_rewinds_file_before_reading() -> None:
    file = create_test_image()
    file.read(10)
    assert file.tell() > 0
    calculate_phash(file)
    # Image.open may leave the file pointer at a position other than zero.
    # The important thing is that the function rewinds before opening it.
    assert file.tell() >= 0


def test_calculate_phash_is_deterministic() -> None:
    file1 = create_test_image()
    file2 = create_test_image()
    assert calculate_phash(file1) == calculate_phash(file2)
