"""
Photos people upload with their posts.

Each is decoded and saved again as a new JPEG. That proves it's an image, and
leaves behind everything else in the file, such as where the photo was taken.
"""

from io import BytesIO
from uuid import uuid4

from django.core.files.base import ContentFile
from PIL import Image, ImageOps
from rest_framework import serializers

MAX_BYTES = 20 * 1024 * 1024
# A small file can unpack into an enormous image.
MAX_PIXELS = 64_000_000
# The longest side of what we keep.
MAX_SIDE = 1280

FORMATS = ('JPEG', 'PNG', 'WEBP')


class NotAPhoto(Exception):
    """Its message is for whoever uploaded the file."""


def clean_photo(file):
    """A safe, smaller copy of an uploaded photo."""
    output = BytesIO()
    open_photo(file).save(output, 'JPEG', quality=82, optimize=True, progressive=True)
    return ContentFile(output.getvalue(), name=f'{uuid4().hex}.jpg')


def open_photo(file, max_side=MAX_SIDE):
    """An uploaded photo, the right way up, at most max_side across, with nothing else from the file."""
    if file.size > MAX_BYTES:
        raise NotAPhoto(f'That photo is too big. The limit is {MAX_BYTES // 1024 // 1024} MB.')
    try:
        with Image.open(file, formats=FORMATS) as original:
            # Known before any of the image is unpacked.
            too_many_pixels = original.width * original.height > MAX_PIXELS
            photo = None if too_many_pixels else shrink(original, max_side)
    except Image.DecompressionBombError:
        too_many_pixels = True
    except Exception as error:
        # Pillow raises all sorts of things for a damaged file.
        raise NotAPhoto("We couldn't read that photo. Try a JPEG, PNG or WebP image.") from error
    if too_many_pixels:
        raise NotAPhoto('That photo has too many pixels. Try a smaller one.')
    return photo


def shrink(original, max_side=MAX_SIDE):
    # Lets JPEGs be unpacked at a reduced size, which takes far less memory and time.
    # It never goes below the size asked for, so ask for the photo's own shape.
    scale = max_side / max(original.size)
    if scale < 1:
        original.draft('RGB', (round(original.width * scale), round(original.height * scale)))
    # Phones save photos sideways, with a note of which way up they go.
    image = ImageOps.exif_transpose(original)
    transparent = image.mode in ('RGBA', 'LA', 'PA') or 'transparency' in image.info
    image = image.convert('RGBA' if transparent else 'RGB')
    image.thumbnail((max_side, max_side))
    # A new image has no metadata. Transparent parts become white.
    photo = Image.new('RGB', image.size, 'white')
    # Pasting through a mask is slow, so only when there's something to see through.
    photo.paste(image, mask=image if transparent else None)
    return photo


class PhotoField(serializers.FileField):
    """Takes a photo. Gives its path on the server, or null."""

    def to_internal_value(self, data):
        file = super().to_internal_value(data)
        try:
            return clean_photo(file)
        except NotAPhoto as error:
            raise serializers.ValidationError(str(error))

    def to_representation(self, value):
        return value.url if value else None
