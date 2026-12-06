"""Собственные фильтры шаблонов CertHub."""
from datetime import date

from django import template

register = template.Library()


@register.filter
def ru_date(value):
    """Преобразовать дату ГГГГ-ММ-ДД из SQLite в формат ДД.ММ.ГГГГ."""
    if not value:
        return ""
    try:
        return date.fromisoformat(str(value)).strftime("%d.%m.%Y")
    except ValueError:
        return value


@register.filter
def available_for(certificate, user):
    """Может ли пользователь открыть карточку сертификата.

    Повторяет правило CertificateQuerySet.available_to(): владелец или
    пользователь с разрешением view_certificate. Используется только для
    отображения ссылок; доступ проверяют сами представления.
    """
    if not user.is_authenticated:
        return False
    return certificate.owner_id == user.pk or user.has_perm("certificates.view_certificate")
