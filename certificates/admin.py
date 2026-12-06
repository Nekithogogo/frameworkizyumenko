from django.contrib import admin

from .models import Certificate


@admin.action(description="Отозвать выбранные сертификаты")
def revoke_certificates(modeladmin, request, queryset):
    queryset.update(is_revoked=True)


@admin.action(description="Вернуть выбранные сертификаты в работу")
def restore_certificates(modeladmin, request, queryset):
    queryset.update(is_revoked=False)


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = (
        "serial_number",
        "cert_type",
        "domain",
        "organization",
        "valid_from",
        "valid_to",
        "is_revoked",
        "owner",
    )
    list_display_links = ("serial_number", "domain")
    list_filter = ("cert_type", "is_revoked", "owner", "valid_from", "valid_to")
    search_fields = (
        "serial_number",
        "domain__name",
        "organization__name",
        "organization__inn",
        "owner__username",
        "owner__name",
    )
    ordering = ("valid_to", "serial_number")
    list_per_page = 25
    list_select_related = ("domain", "organization", "owner")
    autocomplete_fields = ("owner",)
    readonly_fields = ("organization", "created_at")
    actions = (revoke_certificates, restore_certificates)

    def save_model(self, request, obj, form, change):
        obj.organization = obj.domain.organization
        super().save_model(request, obj, form, change)
