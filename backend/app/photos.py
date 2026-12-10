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
    if file.size > MAX_BYTES:
        raise NotAPhoto(f'That photo is too big. The limit is {MAX_BYTES // 1024 // 1024} MB.')
    try:
        with Image.open(file, formats=FORMATS) as original:
            # Known before any of the image is unpacked.
            too_many_pixels = original.width * original.height > MAX_PIXELS
            photo = None if too_many_pixels else shrink(original)
    except Image.DecompressionBombError:
        too_many_pixels = True
    except Exception as error:
        # Pillow raises all sorts of things for a damaged file.
        raise NotAPhoto("We couldn't read that photo. Try a JPEG, PNG or WebP image.") from error
    if too_many_pixels:
        raise NotAPhoto('That photo has too many pixels. Try a smaller one.')

    output = BytesIO()
    photo.save(output, 'JPEG', quality=82, optimize=True, progressive=True)
    return ContentFile(output.getvalue(), name=f'{uuid4().hex}.jpg')


def shrink(original):
    # Lets JPEGs be unpacked at a reduced size, which takes far less memory.
    original.draft('RGB', (MAX_SIDE, MAX_SIDE))
    # Phones save photos sideways, with a note of which way up they go.
    image = ImageOps.exif_transpose(original).convert('RGBA')
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    # A new image has no metadata. Transparent parts become white.
    photo = Image.new('RGB', image.size, 'white')
    photo.paste(image, mask=image)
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
