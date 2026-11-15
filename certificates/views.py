from datetime import date, timedelta

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Max, Min, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from domains.models import Organization

from .forms import CertificateFilterForm, CertificateForm
from .models import Certificate

MAX_VALIDITY_DAYS = 398


def get_int_param(request, name, default, min_value, max_value):
    """Прочитать целое число из GET-параметра с проверкой диапазона."""
    try:
        value = int(request.GET.get(name, default))
    except ValueError:
        return default
    return min(max(value, min_value), max_value)


def certificates(request):
    form = CertificateFilterForm(request.GET or None)
    queryset = Certificate.objects.with_related()
    if form.is_valid():
        data = form.cleaned_data
        queryset = queryset.search(data["query"])
        if data["cert_type"]:
            queryset = queryset.filter(cert_type=data["cert_type"])
        status = data["status"]
        if status == "active":
            queryset = queryset.active()
        elif status == "expiring":
            queryset = queryset.expiring(30)
        elif status == "expired":
            queryset = queryset.expired()
        elif status == "revoked":
            queryset = queryset.revoked()
        ordering = {
            "valid_to": "valid_to",
            "-valid_to": "-valid_to",
            "serial_number": "serial_number",
            "domain__name": "domain__name",
        }.get(data["sort"], "valid_to")
        queryset = queryset.order_by(ordering)
    page_obj = Paginator(queryset, 5).get_page(request.GET.get("page"))
    query_string = request.GET.copy()
    query_string.pop("page", None)
    context = {
        "form": form,
        "certificates": page_obj,
        "page_obj": page_obj,
        "query_string": query_string.urlencode(),
    }
    return render(request, "certificates/certificate_list.html", context)


def certificate_detail(request, certificate_id):
    try:
        certificate = get_object_or_404(
            Certificate.objects.with_related(), pk=certificate_id
        )
    except Http404:
        return render(
            request,
            "certificates/certificate_detail.html",
            {"certificate": None},
            status=404,
        )
    context = {
        "certificate": certificate,
        "cert_type_title": certificate.get_cert_type_display(),
    }
    return render(request, "certificates/certificate_detail.html", context)


def expiring_certificates(request):
    """Сертификаты, истекающие в ближайшие ?days= дней."""
    days = get_int_param(request, "days", 30, 1, MAX_VALIDITY_DAYS)
    context = {
        "days": days,
        "certificates": Certificate.objects.expiring(days).with_related(),
    }
    return render(request, "certificates/expiring.html", context)


def statistics(request):
    """Статистика по статусам, типам и организациям."""
    today = date.today()
    min_domains = get_int_param(request, "min_domains", 2, 1, 100)
    all_certificates = Certificate.objects.all()
    status_counts = [
        {"status": "valid", "certificates_count": all_certificates.active(today).exclude(
            valid_to__lte=today + timedelta(days=30)
        ).count()},
        {"status": "expiring", "certificates_count": all_certificates.expiring(30, today).count()},
        {"status": "expired", "certificates_count": all_certificates.expired(today).count()},
        {"status": "revoked", "certificates_count": all_certificates.revoked().count()},
    ]
    type_statistics = []
    for item in all_certificates.values("cert_type").annotate(
        certificates_count=Count("id"),
        first_issued=Min("valid_from"),
        last_valid_to=Max("valid_to"),
    ).order_by("cert_type"):
        periods = all_certificates.filter(cert_type=item["cert_type"])
        item["avg_days"] = sum(c.days_total for c in periods) / item["certificates_count"]
        type_statistics.append(item)
    organization_statistics = Organization.objects.annotate(
        domains_count=Count("domains", distinct=True),
        certificates_count=Count("certificates", distinct=True),
        valid_count=Count(
            "certificates",
            filter=Q(
                certificates__is_revoked=False,
                certificates__valid_from__lte=today,
                certificates__valid_to__gte=today,
            ),
            distinct=True,
        ),
    )
    context = {
        "summary": {
            "certificates_count": all_certificates.count(),
            "revoked_count": all_certificates.revoked().count(),
            "avg_days": sum(c.days_total for c in all_certificates) / all_certificates.count()
            if all_certificates.exists() else 0,
        },
        "status_counts": status_counts,
        "type_statistics": type_statistics,
        "organization_statistics": organization_statistics,
        "min_domains": min_domains,
        "large_organizations": Organization.objects.annotate(
            domains_count=Count("domains")
        ).filter(domains_count__gte=min_domains),
    }
    return render(request, "certificates/statistics.html", context)


def certificate_create(request):
    form = CertificateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        certificate = form.save()
        messages.success(request, "Сертификат успешно выпущен.")
        return redirect(certificate)
    return render(
        request,
        "certificates/certificate_form.html",
        {"form": form, "form_title": "Выпуск сертификата"},
    )


def certificate_edit(request, certificate_id):
    certificate = get_object_or_404(Certificate, pk=certificate_id)
    form = CertificateForm(request.POST or None, instance=certificate)
    if request.method == "POST" and form.is_valid():
        certificate = form.save()
        messages.success(request, "Сертификат обновлён.")
        return redirect(certificate)
    return render(
        request,
        "certificates/certificate_form.html",
        {"form": form, "form_title": "Редактирование сертификата", "certificate": certificate},
    )


@require_POST
def certificate_revoke(request, certificate_id):
    certificate = get_object_or_404(Certificate, pk=certificate_id)
    certificate.revoke()
    messages.success(request, "Сертификат отозван.")
    return redirect(certificate)
