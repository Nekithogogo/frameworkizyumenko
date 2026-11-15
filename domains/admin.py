from django.contrib import admin

from certificates.models import Certificate

from .models import Domain, Organization


class DomainInline(admin.TabularInline):
    model = Domain
    extra = 0
    fields = ("name", "slug")
    readonly_fields = ("slug",)


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "inn", "email", "domains_count")
    search_fields = ("name", "inn", "email")
    ordering = ("name",)
    inlines = (DomainInline,)

    @admin.display(description="Доменов")
    def domains_count(self, obj):
        return obj.domains.count()


class CertificateInline(admin.TabularInline):
    model = Certificate
    extra = 0
    fields = ("serial_number", "cert_type", "valid_from", "valid_to", "is_revoked")
    readonly_fields = ("serial_number",)
    show_change_link = True


@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    list_display = ("name", "organization", "certificates_count", "created_at")
    list_display_links = ("name",)
    list_filter = ("organization",)
    search_fields = ("name", "organization__name", "organization__inn")
    ordering = ("name",)
    list_per_page = 25
    readonly_fields = ("slug", "created_at")
    inlines = (CertificateInline,)

    @admin.display(description="Сертификатов")
    def certificates_count(self, obj):
        return obj.certificates.count()
