"""What may be uploaded to the archive."""

from pathlib import Path

from rest_framework.serializers import ValidationError

MAX_BYTES = 50 * 1024 * 1024

# Files that browsers open. Everything else is only ever downloaded.
INLINE_TYPES = {
    '.pdf': 'application/pdf',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.png': 'image/png',
    '.webp': 'image/webp',
}

DOWNLOAD_ONLY = {
    '.doc', '.docx', '.odt', '.ppt', '.pptx', '.odp', '.xls', '.xlsx', '.ods',
    '.txt', '.md', '.tex', '.ipynb', '.epub', '.djvu',
}

ALLOWED = set(INLINE_TYPES) | DOWNLOAD_ONLY

# What may be made into a PDF, a photo a page.
PHOTO_TYPES = {'.jpg', '.jpeg', '.png', '.webp'}

# How a file of each kind starts. PDFs may have a little junk first.
SIGNATURES = {
    '.pdf': lambda head: b'%PDF-' in head,
    '.jpg': lambda head: head.startswith(b'\xff\xd8\xff'),
    '.jpeg': lambda head: head.startswith(b'\xff\xd8\xff'),
    '.png': lambda head: head.startswith(b'\x89PNG\r\n\x1a\n'),
    '.webp': lambda head: head[:4] == b'RIFF' and head[8:12] == b'WEBP',
}


def extension(name):
    return Path(name).suffix.lower()


def validate_upload(file):
    ext = extension(file.name)
    if ext not in ALLOWED:
        raise ValidationError("We can't take that kind of file. Try a PDF, an image or a document.")
    if file.size > MAX_BYTES:
        raise ValidationError(f'That file is too big. The limit is {MAX_BYTES // 1024 // 1024} MB.')
    head = file.read(1024)
    file.seek(0)
    if ext in SIGNATURES and not SIGNATURES[ext](head):
        raise ValidationError(f"That file isn't really a {ext[1:].upper()}.")
