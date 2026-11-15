"""Общий контекст для навигации и базового шаблона."""
from domains.models import Domain


def certhub_summary(request):
    return {
        "site_title": "CertHub",
        "navigation_domains_count": Domain.objects.count(),
    }
