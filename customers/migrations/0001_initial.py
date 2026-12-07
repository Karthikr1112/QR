from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="CustomerCheckIn",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=120)),
                (
                    "phone_encrypted",
                    models.TextField(
                        editable=False,
                        help_text="Fernet-encrypted customer phone number.",
                    ),
                ),
                (
                    "phone_hash",
                    models.CharField(
                        db_index=True,
                        editable=False,
                        help_text="HMAC-SHA256 blind index for searching by exact phone number.",
                        max_length=64,
                    ),
                ),
                ("address", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
            options={
                "verbose_name": "Customer Check-In",
                "verbose_name_plural": "Customer Check-Ins",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="StoreSettings",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("store_name", models.CharField(default="My Store", max_length=120)),
                (
                    "tagline",
                    models.CharField(
                        default="Scan & Check In — Quick Customer Registration",
                        max_length=200,
                    ),
                ),
                (
                    "thank_you_message",
                    models.TextField(
                        default="Thank you for visiting! Your details have been safely recorded."
                    ),
                ),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "Store Settings",
                "verbose_name_plural": "Store Settings",
            },
        ),
    ]
