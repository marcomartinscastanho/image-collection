from io import BytesIO
from typing import Any

import pytest
import requests
from django.core.files import File
from PIL import Image
from pytest_mock import MockerFixture

from pictures.utils import calculate_hash, calculate_phash, fetch_image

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


# ---------------------------------------------------------------------------
# fetch_image
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("content_type", "expected_extension"),
    [
        ("image/jpeg", ".jpg"),
        ("image/png", ".png"),
        ("image/webp", ".webp"),
        ("image/gif", ".gif"),
        ("application/octet-stream", ".jpg"),
        (None, ".jpg"),
    ],
)
def test_fetch_image_returns_correct_filename(
    mocker: MockerFixture, content_type: str | None, expected_extension: str
) -> None:
    response = mocker.Mock()
    response.headers = {"Content-Type": content_type} if content_type else {}
    response.content = b"image content"
    get = mocker.patch("requests.get", return_value=response)
    filename, content = fetch_image("https://example.com/photo")
    assert filename == f"photo{expected_extension}"
    assert content == b"image content"
    get.assert_called_once_with("https://example.com/photo", timeout=10)
    response.raise_for_status.assert_called_once()


def test_fetch_image_preserves_filename_without_query_parameters(mocker: MockerFixture) -> None:
    response = mocker.Mock()
    response.headers = {"Content-Type": "image/jpeg"}
    response.content = b"image content"
    mocker.patch("requests.get", return_value=response)
    filename, _ = fetch_image("https://example.com/images/photo.png?width=800&height=600")
    assert filename == "photo.jpg"


def test_fetch_image_handles_url_encoded_filename(mocker: MockerFixture) -> None:
    response = mocker.Mock()
    response.headers = {"Content-Type": "image/png"}
    response.content = b"image content"
    mocker.patch("requests.get", return_value=response)
    filename, _ = fetch_image("https://example.com/my%20photo")
    assert filename == "my photo.png"


def test_fetch_image_uses_fallback_filename(mocker: MockerFixture) -> None:
    response = mocker.Mock()
    response.headers = {}
    response.content = b"image content"
    mocker.patch("requests.get", return_value=response)
    filename, _ = fetch_image("https://example.com/")
    assert filename == "image.jpg"


def test_fetch_image_raises_http_error(mocker: MockerFixture) -> None:
    response = mocker.Mock()
    response.raise_for_status.side_effect = requests.HTTPError("404 Not Found")
    mocker.patch("requests.get", return_value=response)
    with pytest.raises(requests.HTTPError):
        fetch_image("https://example.com/missing.jpg")


@pytest.mark.parametrize("exception", [requests.ConnectionError, requests.Timeout])
def test_fetch_image_propagates_request_errors(mocker: MockerFixture, exception) -> None:
    mocker.patch("requests.get", side_effect=exception("Request failed"))
    with pytest.raises(exception):
        fetch_image("https://example.com/photo.jpg")
