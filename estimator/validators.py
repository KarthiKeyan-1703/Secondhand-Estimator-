from django.core.exceptions import ValidationError
from PIL import Image

MAX_FILE_SIZE_MB = 10
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024


def validate_product_image(file):
    """Ensure uploaded file is a readable image within the size limit."""
    if not file:
        return

    if file.size > MAX_FILE_SIZE_BYTES:
        raise ValidationError(f"File size exceeds maximum limit of {MAX_FILE_SIZE_MB} MB.")

    try:
        file.seek(0)
        img = Image.open(file)
        img.verify()
        file.seek(0)
    except Exception:
        file.seek(0)
        raise ValidationError("Please upload a valid image file.")

