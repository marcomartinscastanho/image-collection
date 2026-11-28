from django.core.validators import RegexValidator

HashtagValidator = RegexValidator(regex=r"^[\w]+$", message="Tags may only contain letters, numbers, and underscores.")
