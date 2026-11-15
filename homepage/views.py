from datetime import date, timedelta

from django.shortcuts import render

from certificates.models import Certificate
from domains.models import Domain, Organization


def index(request):
    certificates = Certificate.objects.all()
    today = date.today()
    context = {
        "summary": {
            "organizations_count": Organization.objects.count(),
            "domains_count": Domain.objects.count(),
            "certificates_count": certificates.count(),
        },
        "status_counts": [
            {"status": "valid", "certificates_count": certificates.active(today).exclude(
                valid_to__lte=today + timedelta(days=30)
            ).count()},
            {"status": "expiring", "certificates_count": certificates.expiring(30, today).count()},
            {"status": "expired", "certificates_count": certificates.expired(today).count()},
            {"status": "revoked", "certificates_count": certificates.revoked().count()},
        ],
        "expiring": certificates.expiring(30, today).with_related(),
    }
    return render(request, "homepage/index.html", context)


def page_not_found(request, exception):
    return render(request, "homepage/404.html", status=404)
