import base64
import hashlib
import hmac
import re
from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


def normalize_phone(raw_phone: str) -> str:
    """Strip formatting characters while preserving a leading '+' and digits."""
    cleaned = (raw_phone or "").strip()
    has_plus = cleaned.startswith("+")
    digits = re.sub(r"\D", "", cleaned)
    return f"+{digits}" if has_plus and digits else digits


def _get_fernet_key() -> bytes:
    configured = getattr(settings, "PHONE_ENCRYPTION_KEY", "") or ""
    if configured:
        return configured.encode("utf-8")
    digest = hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


@lru_cache(maxsize=4)
def _fernet_for_key(key_bytes: bytes) -> Fernet:
    return Fernet(key_bytes)


def encrypt_phone(plain_phone: str) -> str:
    """Encrypt a normalized phone number using Fernet (AES-128-CBC + HMAC-SHA256)."""
    normalized = normalize_phone(plain_phone)
    if not normalized:
        raise ValueError("Cannot encrypt an empty phone number.")
    fernet = _fernet_for_key(_get_fernet_key())
    return fernet.encrypt(normalized.encode("utf-8")).decode("utf-8")


def decrypt_phone(token: str) -> str:
    """Decrypt a stored Fernet phone token back to the phone string."""
    if not token:
        return ""
    fernet = _fernet_for_key(_get_fernet_key())
    try:
        return fernet.decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return "[decryption error]"


def hash_phone(plain_phone: str) -> str:
    """Create a keyed HMAC-SHA256 blind index for exact-match lookups without exposing plaintext."""
    normalized = normalize_phone(plain_phone)
    if not normalized:
        return ""
    raw_key = getattr(settings, "PHONE_HASH_KEY", "") or settings.SECRET_KEY
    return hmac.new(
        raw_key.encode("utf-8"),
        normalized.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def mask_phone(plain_phone: str) -> str:
    """Mask middle digits while keeping only the first 1 and last 1 characters visible."""
    if not plain_phone or plain_phone == "[decryption error]":
        return plain_phone
    if len(plain_phone) <= 2:
        return "*" * len(plain_phone)
    return f"{plain_phone[0]}{'*' * (len(plain_phone) - 2)}{plain_phone[-1]}"
