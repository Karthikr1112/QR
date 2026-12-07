import re

from django import forms

from .crypto import normalize_phone
from .models import CustomerCheckIn


class CustomerCheckInForm(forms.Form):
    name = forms.CharField(
        max_length=120,
        label="Full Name",
        widget=forms.TextInput(
            attrs={
                "placeholder": "Enter your name",
                "autocomplete": "name",
                "class": "form-input",
            }
        ),
    )
    phone = forms.CharField(
        max_length=16,
        label="Mobile Number",
        widget=forms.TextInput(
            attrs={
                "type": "tel",
                "inputmode": "numeric",
                "maxlength": "16",
                "pattern": r"^(\+?[0-9\s\-]{10,16})$",
                "placeholder": "Enter 10-digit mobile number",
                "autocomplete": "tel",
                "class": "form-input",
            }
        ),
    )
    address = forms.CharField(
        required=False,
        label="Address",
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "placeholder": "Street, area, or city",
                "autocomplete": "street-address",
                "class": "form-input",
            }
        ),
    )

    def clean_name(self) -> str:
        name = (self.cleaned_data.get("name") or "").strip()
        if len(name) < 2:
            raise forms.ValidationError("Please enter your full name (at least 2 characters).")
        return name

    def clean_phone(self) -> str:
        raw = (self.cleaned_data.get("phone") or "").strip()
        if re.search(r"[A-Za-z]", raw):
            raise forms.ValidationError("Mobile number cannot contain letters.")

        normalized = normalize_phone(raw)
        digits_only = re.sub(r"\D", "", normalized)

        if normalized.startswith("+"):
            if len(digits_only) < 10 or len(digits_only) > 15:
                raise forms.ValidationError(
                    "Enter a valid mobile number with country code (10 to 15 digits)."
                )
            if normalized.startswith("+91") and not re.fullmatch(r"91[6-9]\d{9}", digits_only):
                raise forms.ValidationError(
                    "Enter a valid 10-digit Indian mobile number after +91."
                )
        else:
            if not re.fullmatch(r"[6-9]\d{9}", digits_only):
                raise forms.ValidationError(
                    "Enter a valid 10-digit mobile number starting with 6, 7, 8, or 9."
                )

        if len(set(digits_only[-10:])) == 1:
            raise forms.ValidationError("Please enter a real mobile number.")

        return normalized

    def clean_address(self) -> str:
        return (self.cleaned_data.get("address") or "").strip()

    def save(self) -> CustomerCheckIn:
        record = CustomerCheckIn(
            name=self.cleaned_data["name"],
            address=self.cleaned_data["address"],
        )
        record.phone = self.cleaned_data["phone"]
        record.save()
        return record


class CustomerCheckInEditForm(CustomerCheckInForm):
    """Admin edit form that re-encrypts the mobile number when updated."""

    def update(self, record: CustomerCheckIn) -> CustomerCheckIn:
        record.name = self.cleaned_data["name"]
        record.address = self.cleaned_data["address"]
        record.phone = self.cleaned_data["phone"]
        record.save()
        return record
