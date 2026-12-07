from io import BytesIO

import qrcode
import qrcode.image.svg
from django.conf import settings
from django.urls import reverse


def get_checkin_url(request) -> str:
    """Return the single static URL encoded into the wall QR code."""
    checkin_path = reverse("customers:checkin")
    base_url = getattr(settings, "SITE_BASE_URL", "")
    if base_url:
        return f"{base_url}{checkin_path}"
    return request.build_absolute_uri(checkin_path)


def generate_qr_png(url: str, box_size: int = 12, border: int = 3) -> bytes:
    """Generate a crisp PNG QR code with medium error correction for fast camera scanning."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="#ffffff")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


def generate_qr_svg(url: str, box_size: int = 12, border: int = 3) -> bytes:
    """Generate a crisp vector SVG QR code with medium error correction for fast scanning."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
        image_factory=qrcode.image.svg.SvgPathImage,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image()
    buffer = BytesIO()
    img.save(buffer)
    return buffer.getvalue()
