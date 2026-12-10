from io import BytesIO
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from PIL import Image

from .photos import NotAPhoto, clean_photo

ORIENTATION, GPS = 0x0112, 0x8825


def make_photo(size=(60, 40), color='red', format='JPEG', mode='RGB', **options):
    output = BytesIO()
    Image.new(mode, size, color).save(output, format, **options)
    return output.getvalue()


def clean(content, name='photo.jpg'):
    return Image.open(clean_photo(SimpleUploadedFile(name, content)))


class PhotoTests(SimpleTestCase):
    def test_every_format_becomes_a_jpeg(self):
        for format in ('JPEG', 'PNG', 'WEBP'):
            with self.subTest(format):
                photo = clean(make_photo(format=format))
                self.assertEqual((photo.format, photo.size), ('JPEG', (60, 40)))

    def test_big_photos_shrink(self):
        for format in ('JPEG', 'PNG'):
            with self.subTest(format):
                self.assertEqual(clean(make_photo((4000, 3000), format=format)).size, (1280, 960))

    def test_metadata_is_removed(self):
        exif = Image.Exif()
        exif.get_ifd(GPS).update({1: 'N', 2: (20.0, 10.0, 30.0)})
        exif[0x010F] = 'SecretPhone'
        original = make_photo(exif=exif, comment=b'SecretComment', xmp=b'SecretXmp')
        self.assertTrue(Image.open(BytesIO(original)).getexif().get_ifd(GPS))

        cleaned = clean_photo(SimpleUploadedFile('photo.jpg', original))
        self.assertNotIn(b'Secret', cleaned.read())
        photo = Image.open(cleaned)
        self.assertFalse(photo.getexif())
        self.assertEqual(set(photo.info) - {'jfif', 'jfif_version', 'jfif_unit', 'jfif_density', 'progressive', 'progression'}, set())

    def test_sideways_photos_are_turned_upright(self):
        exif = Image.Exif()
        exif[ORIENTATION] = 6
        self.assertEqual(clean(make_photo((60, 40), exif=exif)).size, (40, 60))

    def test_transparent_parts_become_white(self):
        photo = clean(make_photo(format='PNG', mode='RGBA', color=(255, 0, 0, 0)))
        self.assertGreater(min(photo.getpixel((30, 20))), 250)

    def test_unusual_colours(self):
        for format, mode, color in (('PNG', 'P', 1), ('PNG', 'L', 9), ('PNG', 'I;16', 9), ('JPEG', 'CMYK', (9, 9, 9, 9))):
            with self.subTest(mode):
                self.assertEqual(clean(make_photo(format=format, mode=mode, color=color)).mode, 'RGB')

    def test_the_uploaded_name_is_not_used(self):
        name = clean_photo(SimpleUploadedFile('../me.html', make_photo())).name
        self.assertRegex(name, r'^[0-9a-f]{32}\.jpg$')

    def test_rejects_things_that_are_not_photos(self):
        photo = make_photo((400, 400))
        for content in (b'<script>', b'<svg xmlns="http://www.w3.org/2000/svg"/>', photo[:len(photo) // 2],
                        b'\xff\xd8\xff<script>', make_photo(format='GIF'), make_photo(format='BMP')):
            with self.subTest(content[:20]), self.assertRaises(NotAPhoto):
                clean(content)

    def test_anything_hidden_after_the_image_is_lost(self):
        self.assertNotIn(b'<script>', clean_photo(SimpleUploadedFile('a.jpg', make_photo() + b'<script>')).read())

    def test_rejects_huge_files(self):
        with patch('app.photos.MAX_BYTES', 10), self.assertRaisesMessage(NotAPhoto, 'too big'):
            clean(make_photo())

    def test_rejects_huge_images_without_unpacking_them(self):
        bomb = make_photo((9000, 9000), format='PNG', mode='1', color=0)
        self.assertLess(len(bomb), 100_000)
        with patch('app.photos.shrink') as shrink, self.assertRaisesMessage(NotAPhoto, 'too many pixels'):
            clean(bomb)
        shrink.assert_not_called()
