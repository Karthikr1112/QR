import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from customers.models import CustomerCheckIn

FIRST_NAMES = [
    "Aarav", "Karthi", "Priya", "Rohan", "Meera", "Vikram", "Ananya", "Suresh",
    "Divya", "Arjun", "Kavya", "Manoj", "Nisha", "Rahul", "Sneha", "Deepak",
]
LAST_NAMES = [
    "Sharma", "Nair", "Verma", "Kumar", "Patel", "Reddy", "Iyer", "Rao",
    "Menon", "Gupta", "Das", "Joshi",
]
STREETS = [
    "MG Road", "Anna Nagar", "Indiranagar", "Padmanagar", "RS Puram",
    "Gandhi Puram", "T Nagar", "Velachery", "Koramangala", "Adyar",
]


class Command(BaseCommand):
    help = "Insert dummy encrypted customer check-in records for testing pagination and charts."

    def add_arguments(self, parser):
        parser.add_argument(
            "--count",
            type=int,
            default=100,
            help="Number of dummy records to create (default: 100).",
        )

    def handle(self, *args, **options):
        count = max(1, options["count"])
        now = timezone.now()
        records = []

        for idx in range(count):
            name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
            phone = f"{random.choice('6789')}{random.randint(100000000, 999999999)}"
            address = (
                f"{random.randint(10, 250)}, {random.choice(STREETS)}"
                if random.random() < 0.7
                else ""
            )
            record = CustomerCheckIn(name=name, address=address)
            record.phone = phone
            records.append(record)

        created = CustomerCheckIn.objects.bulk_create(records)

        # Spread timestamps across the last 7 days so dashboard charts populate naturally
        for idx, obj in enumerate(created):
            days_ago = idx % 7
            hours_ago = random.randint(0, 12)
            CustomerCheckIn.objects.filter(pk=obj.pk).update(
                created_at=now - timedelta(days=days_ago, hours=hours_ago)
            )

        self.stdout.write(
            self.style.SUCCESS(f"Successfully created {len(created)} dummy records.")
        )
