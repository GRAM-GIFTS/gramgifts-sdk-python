from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TypeAlias
from urllib.parse import unquote

_LINK = re.compile(
    r"(?:https?://)?(?:t\.me|telegram\.me)/nft/([^/?#]+)/*(?:[?#].*)?", re.IGNORECASE | re.ASCII
)
_NUMBER = re.compile(r"([0-9]+)$")
_SEPARATOR = re.compile(r"(?: *[-_#] *| +)$")
_COLLECTION = re.compile(r"[A-Za-z](?:[A-Za-z0-9 _'’-]*[A-Za-z0-9])?")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_NON_SLUG = re.compile(r"[^a-z0-9]")


@dataclass(frozen=True, slots=True)
class GiftReference:
    collection: str
    number: int


GiftInput: TypeAlias = str | GiftReference


def _invalid_gift() -> ValueError:
    return ValueError("Expected a Telegram gift link, gift slug, or collection and number.")


def _from_parts(collection: str, number: int) -> str:
    if (
        not isinstance(collection, str)
        or len(collection) > 256
        or type(number) is not int
        or not 1 <= number <= 999_999_999
    ):
        raise _invalid_gift()

    name = collection.strip()
    if not _COLLECTION.fullmatch(name):
        raise _invalid_gift()
    key = _NON_SLUG.sub("", name.lower())
    if len(key) > 64:
        raise _invalid_gift()

    return f"{key}-{number}"


def normalize_gift_slug(reference: GiftInput) -> str:
    """Return a canonical API slug without making a network request."""
    if isinstance(reference, GiftReference):
        return _from_parts(reference.collection, reference.number)
    if not isinstance(reference, str):
        raise _invalid_gift()

    value = reference.strip()
    if len(value) > 2_048 or _CONTROL.search(value):
        raise _invalid_gift()

    link = _LINK.fullmatch(value)
    if link:
        try:
            value = unquote(link[1], errors="strict")
        except UnicodeDecodeError:
            raise _invalid_gift() from None

    serial = _NUMBER.search(value)
    if not serial or len(serial[0]) > 9:
        raise _invalid_gift()
    collection = _SEPARATOR.sub("", value[: serial.start()])
    if _CONTROL.search(collection):
        raise _invalid_gift()

    return _from_parts(collection, int(serial[0]))
