# Store Static QR Check-In (Django)

A mobile-first Django web app for retail stores. Print **one static QR code**, stick it on your store wall, and let customers scan it to submit their **Name**, **Mobile Number** (stored encrypted), and **Address** (optional).

## Features
- **Single Static Wall QR Code**: High-error-correction PNG (`/qr.png`) and vector SVG (`/qr.svg`), plus a printable A4 poster (`/dashboard/qr-poster/`).
- **Encrypted Mobile Numbers**: Customer phone numbers are encrypted at rest with Fernet (`cryptography`) using `PHONE_ENCRYPTION_KEY` from `.env`, paired with an HMAC-SHA256 blind index (`phone_hash`) for exact-number search.
- **Optional Address**: Name and Mobile Number are required; Address is optional.
- **Store Owner Dashboard** (`/dashboard/`): Login-protected view with masked numbers by default, one-click reveal, search by name/address/exact phone, CSV export (`/dashboard/export/`), and editable store name/tagline/thank-you message.

## Setup

1. Create and activate a virtual environment, then install dependencies:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\pip.exe install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` (already created for you) and set `SITE_BASE_URL` when deploying to a domain (e.g. `https://mystore.com`) so the static QR points to your public URL.
3. Run migrations and create a store owner account:
   ```powershell
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py createsuperuser
   ```
4. Start the server:
   ```powershell
   .\.venv\Scripts\python.exe manage.py runserver
   ```
5. Open `http://127.0.0.1:8000/dashboard/qr-poster/` to print your static wall QR code!
