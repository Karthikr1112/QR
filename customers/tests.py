from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .crypto import hash_phone
from .models import CustomerCheckIn


class CustomerCheckInTests(TestCase):
    def test_phone_is_encrypted_at_rest_and_decrypted_via_property(self):
        record = CustomerCheckIn(name="Aarav Sharma", address="")
        record.phone = "+91 98765 43210"
        record.save()

        raw_row = CustomerCheckIn.objects.get(pk=record.pk)
        self.assertNotIn("9876543210", raw_row.phone_encrypted)
        self.assertTrue(raw_row.phone_encrypted.startswith("gAAAA"))
        self.assertEqual(raw_row.phone, "+919876543210")
        self.assertEqual(raw_row.masked_phone, "+***********0")
        self.assertEqual(raw_row.phone_hash, hash_phone("+919876543210"))

    def test_public_checkin_without_optional_address(self):
        response = self.client.post(
            reverse("customers:checkin"),
            {"name": "Priya Nair", "phone": "9876543210", "address": ""},
        )
        self.assertRedirects(response, reverse("customers:thank_you"))
        saved = CustomerCheckIn.objects.get()
        self.assertEqual(saved.name, "Priya Nair")
        self.assertEqual(saved.phone, "9876543210")
        self.assertEqual(saved.address, "")

    def test_public_checkin_rejects_invalid_phone(self):
        invalid_numbers = [
            "123",
            "12346546549879841165464",
            "9999999999",
            "1234567890",
            "98765abcde",
        ]
        for bad_phone in invalid_numbers:
            response = self.client.post(
                reverse("customers:checkin"),
                {"name": "Test User", "phone": bad_phone, "address": "MG Road"},
            )
            self.assertEqual(response.status_code, 200)
        self.assertEqual(CustomerCheckIn.objects.count(), 0)

    def test_static_qr_endpoints_return_images(self):
        png_resp = self.client.get(reverse("customers:qr_png"))
        self.assertEqual(png_resp.status_code, 200)
        self.assertEqual(png_resp["Content-Type"], "image/png")
        self.assertTrue(png_resp.content.startswith(b"\x89PNG"))

        svg_resp = self.client.get(reverse("customers:qr_svg"))
        self.assertEqual(svg_resp.status_code, 200)
        self.assertEqual(svg_resp["Content-Type"], "image/svg+xml")
        self.assertIn(b"<svg", svg_resp.content)

    def test_root_shows_login_and_checkin_is_separate(self):
        root_resp = self.client.get("/")
        self.assertEqual(root_resp.status_code, 200)
        self.assertContains(root_resp, "Sign In")

        checkin_resp = self.client.get(reverse("customers:checkin"))
        self.assertEqual(checkin_resp.status_code, 200)
        self.assertContains(checkin_resp, "Customer Details Form")

    def test_dashboard_requires_login_and_supports_phone_search_and_csv(self):
        record = CustomerCheckIn(name="Rohan Verma", address="Indiranagar")
        record.phone = "9123456789"
        record.save()

        anon_resp = self.client.get(reverse("customers:dashboard"))
        self.assertEqual(anon_resp.status_code, 302)

        User.objects.create_user(username="owner", password="strong-password-123", is_staff=True)
        self.client.login(username="owner", password="strong-password-123")

        dash_resp = self.client.get(reverse("customers:dashboard"))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, "Rohan Verma")
        self.assertContains(dash_resp, "9********9")
        self.assertNotContains(dash_resp, "9123456789")

        records_default = self.client.get(reverse("customers:records"))
        self.assertEqual(records_default.status_code, 200)
        self.assertContains(records_default, "9********9")
        self.assertContains(records_default, 'data-phone="9123456789"')

        records_revealed = self.client.get(reverse("customers:records"), {"reveal": "1"})
        self.assertEqual(records_revealed.status_code, 200)
        self.assertContains(records_revealed, "9123456789")

        records_search = self.client.get(reverse("customers:records"), {"q": "9123456789"})
        self.assertEqual(records_search.status_code, 200)
        self.assertContains(records_search, "Rohan Verma")
        self.assertContains(records_search, "9********9")

        poster_resp = self.client.get(reverse("customers:qr_poster"))
        self.assertEqual(poster_resp.status_code, 200)
        self.assertContains(poster_resp, "Scan to Check In")

        csv_resp = self.client.get(reverse("customers:export_csv"))
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn(b"9123456789", csv_resp.content)

    def test_edit_and_delete_record(self):
        record = CustomerCheckIn(name="Old Name", address="Old Addr")
        record.phone = "9876543210"
        record.save()

        User.objects.create_user(username="owner2", password="strong-password-123", is_staff=True)
        self.client.login(username="owner2", password="strong-password-123")

        edit_resp = self.client.post(
            reverse("customers:record_edit", args=[record.pk]),
            {"name": "New Name", "phone": "9888877777", "address": "New Addr"},
        )
        self.assertRedirects(edit_resp, reverse("customers:records"))
        record.refresh_from_db()
        self.assertEqual(record.name, "New Name")
        self.assertEqual(record.phone, "9888877777")
        self.assertNotIn("9888877777", record.phone_encrypted)

        del_resp = self.client.post(reverse("customers:record_delete", args=[record.pk]))
        self.assertRedirects(del_resp, reverse("customers:records"))
        self.assertEqual(CustomerCheckIn.objects.count(), 0)

    def test_standard_user_role_only_sees_masked_dashboard_and_records(self):
        record = CustomerCheckIn(name="Meera", address="Anna Nagar")
        record.phone = "9876543210"
        record.save()

        User.objects.create_user(username="viewer", password="strong-password-123", is_staff=False)
        self.client.login(username="viewer", password="strong-password-123")

        dash_resp = self.client.get(reverse("customers:dashboard"))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, "9********0")
        self.assertNotContains(dash_resp, "9876543210")
        self.assertNotContains(dash_resp, "Export CSV")
        self.assertNotContains(dash_resp, "Print A4 QR Poster")

        records_resp = self.client.get(reverse("customers:records"), {"reveal": "1"})
        self.assertEqual(records_resp.status_code, 200)
        self.assertContains(records_resp, "9********0")
        self.assertNotContains(records_resp, "9876543210")
        self.assertNotContains(records_resp, "Export CSV")
        self.assertNotContains(records_resp, "Reveal Mobile Numbers")
        self.assertNotContains(records_resp, "View Details")

        self.assertEqual(self.client.get(reverse("customers:export_csv")).status_code, 403)
        self.assertEqual(self.client.get(reverse("customers:qr_poster")).status_code, 403)
        self.assertEqual(
            self.client.get(reverse("customers:record_edit", args=[record.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse("customers:record_delete", args=[record.pk])).status_code,
            403,
        )
