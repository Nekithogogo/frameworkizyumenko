from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from certificates.models import Certificate

from .models import User


class CertificateInline(admin.TabularInline):
    """Сертификаты, за которые отвечает пользователь."""

    model = Certificate
    extra = 0
    fields = ("serial_number", "domain", "valid_to", "is_revoked")
    readonly_fields = fields
    show_change_link = True
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("id", "username", "name", "email", "is_staff", "is_active")
    list_display_links = ("id", "username")
    list_filter = UserAdmin.list_filter + ("groups",)
    search_fields = ("username", "name", "email")
    ordering = ("name",)
    list_per_page = 20
    inlines = (CertificateInline,)
    fieldsets = UserAdmin.fieldsets + (
        ("Дополнительная информация", {"fields": ("name",)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Дополнительная информация", {"fields": ("name", "email")}),
    )
