from datetime import date, timedelta

from django.shortcuts import render
from django.views.generic import TemplateView

from certhub.utils import DataMixin
from certificates.models import Certificate
from domains.models import Domain, Organization


class HomePageView(DataMixin, TemplateView):
    """Главная страница: сводка по организациям, доменам и сертификатам."""

    template_name = "homepage/index.html"
    title_page = "Главная"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        certificates = Certificate.objects.all()
        today = date.today()
        return self.get_mixin_context(
            context,
            summary={
                "organizations_count": Organization.objects.count(),
                "domains_count": Domain.objects.count(),
                "certificates_count": certificates.count(),
            },
            status_counts=[
                {"status": "valid", "certificates_count": certificates.active(today).exclude(
                    valid_to__lte=today + timedelta(days=30)
                ).count()},
                {"status": "expiring", "certificates_count": certificates.expiring(
                    30, today
                ).count()},
                {"status": "expired", "certificates_count": certificates.expired(today).count()},
                {"status": "revoked", "certificates_count": certificates.revoked().count()},
            ],
            expiring=certificates.expiring(30, today).with_related(),
        )


def page_not_found(request, exception):
    return render(request, "homepage/404.html", status=404)
