"""
Photos of a paper's pages, made into one PDF, so a paper is one file in the
archive however it was taken.
"""

from io import BytesIO

from django.core.files.base import ContentFile

from app.photos import NotAPhoto, open_photo

MAX_PAGES = 30
# Long enough to read small print once a page is zoomed in.
PAGE_SIDE = 2000
# A4's long side, so that the pages print at a sensible size.
PAGE_INCHES = 11.69


def combine_photos(files):
    """One PDF of the photos, a page each, in order. Raises app.photos.NotAPhoto."""
    output = BytesIO()
    # A page at a time, so that only one photo is ever unpacked.
    for number, file in enumerate(files, 1):
        try:
            page = open_photo(file, PAGE_SIDE)
        except NotAPhoto as error:
            raise NotAPhoto(f'Page {number}: {error}') from error
        page.save(output, 'PDF', append=number > 1, quality=80,
                  resolution=max(page.size) / PAGE_INCHES)
    return ContentFile(output.getvalue(), name='pages.pdf')
