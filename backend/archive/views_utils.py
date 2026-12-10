from pathlib import Path
from random import choice

WORDLISTS = Path(__file__).resolve().parent / 'wordlists'

# wordlists/README.md describes the other lists.
ADJECTIVES = (WORDLISTS / 'simple-adj').read_text().split()
NOUNS = (WORDLISTS / 'wiki-animals-34').read_text().split()


def genURL():
    """A random name for an uploaded file, such as BigRedFox."""
    return ''.join(
        word.title() for word in (choice(ADJECTIVES), choice(ADJECTIVES), choice(NOUNS))
    )
