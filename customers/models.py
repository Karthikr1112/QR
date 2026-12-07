from django.db import models

from .crypto import decrypt_phone, encrypt_phone, hash_phone, mask_phone, normalize_phone


class CustomerCheckIn(models.Model):
    """Customer record submitted via the static store QR code."""

    name = models.CharField(max_length=120)
    phone_encrypted = models.TextField(
        editable=False,
        help_text="Fernet-encrypted customer phone number.",
    )
    phone_hash = models.CharField(
        max_length=64,
        db_index=True,
        editable=False,
        help_text="HMAC-SHA256 blind index for searching by exact phone number.",
    )
    address = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Customer Check-In"
        verbose_name_plural = "Customer Check-Ins"

    def __str__(self) -> str:
        return f"{self.name} ({self.masked_phone})"

    @property
    def phone(self) -> str:
        return decrypt_phone(self.phone_encrypted)

    @phone.setter
    def phone(self, value: str) -> None:
        normalized = normalize_phone(value)
        self.phone_encrypted = encrypt_phone(normalized)
        self.phone_hash = hash_phone(normalized)

    @property
    def masked_phone(self) -> str:
        return mask_phone(self.phone)
