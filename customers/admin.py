from django.contrib import admin

from .models import CustomerCheckIn


@admin.register(CustomerCheckIn)
class CustomerCheckInAdmin(admin.ModelAdmin):
    list_display = ("name", "decrypted_phone_display", "has_address", "created_at")
    search_fields = ("name", "address")
    list_filter = ("created_at",)
    readonly_fields = ("decrypted_phone_display", "phone_hash", "created_at")
    exclude = ("phone_encrypted",)

    @admin.display(description="Mobile Number")
    def decrypted_phone_display(self, obj: CustomerCheckIn) -> str:
        return obj.phone

    @admin.display(boolean=True, description="Address Provided")
    def has_address(self, obj: CustomerCheckIn) -> bool:
        return bool(obj.address)
