import pytest
from django.core.exceptions import ValidationError

from pictures.validators import HashtagValidator


@pytest.mark.parametrize("value", ["nature", "black_and_white", "123", "café", "東京"])
def test_hashtag_validator_accepts_valid_tags(value: str) -> None:
    HashtagValidator(value)


@pytest.mark.parametrize("value", ["", "two words", "with-hyphen", "#hashtag", "with.dot", "with/slash"])
def test_hashtag_validator_rejects_invalid_tags(value: str) -> None:
    with pytest.raises(ValidationError):
        HashtagValidator(value)
