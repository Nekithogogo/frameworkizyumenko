from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, Max, Min, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from certhub.utils import DataMixin
from domains.models import Organization

from .forms import CertificateFilterForm, CertificateForm
from .models import Certificate

MAX_VALIDITY_DAYS = 398
STATUS_FILTERS = {
    "active": lambda queryset: queryset.active(),
    "expiring": lambda queryset: queryset.expiring(30),
    "expired": lambda queryset: queryset.expired(),
    "revoked": lambda queryset: queryset.revoked(),
}
SORT_FIELDS = {
    "valid_to": "valid_to",
    "-valid_to": "-valid_to",
    "serial_number": "serial_number",
    "domain__name": "domain__name",
}


def get_int_param(request, name, default, min_value, max_value):
    """Прочитать целое число из GET-параметра с проверкой диапазона."""
    try:
        value = int(request.GET.get(name, default))
    except ValueError:
        return default
    return min(max(value, min_value), max_value)


class CertificateListView(LoginRequiredMixin, DataMixin, ListView):
    """Список доступных пользователю сертификатов с фильтрами и пагинацией."""

    model = Certificate
    template_name = "certificates/certificate_list.html"
    context_object_name = "certificates"
    title_page = "Сертификаты"
    extra_context = {
        "page_description": "Поиск, фильтрация и сортировка SSL-сертификатов",
    }

    def get_queryset(self):
        # Форма проверяется один раз, результат используется и в контексте.
        self.filter_form = CertificateFilterForm(self.request.GET or None)
        self.filter_valid = self.filter_form.is_bound and self.filter_form.is_valid()
        # Ограничение по владельцу применяется к исходному набору записей,
        # поэтому никакие параметры фильтра не расширят его чужими сертификатами.
        queryset = Certificate.objects.available_to(self.request.user).with_related()
        if not self.filter_valid:
            return queryset
        data = self.filter_form.cleaned_data
        queryset = queryset.search(data["query"])
        if data["cert_type"]:
            queryset = queryset.filter(cert_type=data["cert_type"])
        if data["status"] in STATUS_FILTERS:
            queryset = STATUS_FILTERS[data["status"]](queryset)
        # Дополнительная сортировка по id обеспечивает стабильный порядок страниц.
        return queryset.order_by(SORT_FIELDS.get(data["sort"], "valid_to"), "id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            form=self.filter_form,
            total_certificates=self.object_list.count(),
            error=(
                "Проверьте введённые значения фильтров."
                if self.filter_form.is_bound and not self.filter_valid else None
            ),
        )


class CertificateDetailView(LoginRequiredMixin, DataMixin, DetailView):
    """Карточка сертификата; чужой сертификат не найдётся и вернёт 404."""

    model = Certificate
    template_name = "certificates/certificate_detail.html"
    context_object_name = "certificate"
    pk_url_kwarg = "certificate_id"

    def get_queryset(self):
        return Certificate.objects.available_to(self.request.user).with_related()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"Сертификат {self.object.serial_number}",
            cert_type_title=self.object.get_cert_type_display(),
        )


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


class CertificateCreateView(LoginRequiredMixin, DataMixin, SuccessMessageMixin, CreateView):
    """Выпуск сертификата. Бизнес-проверки выполняет CertificateForm (ПР11)."""

    model = Certificate
    form_class = CertificateForm
    template_name = "certificates/certificate_form.html"
    title_page = "Выпуск сертификата"
    success_message = "Сертификат успешно выпущен."
    # success_url не задан: после сохранения CreateView переходит
    # по адресу Certificate.get_absolute_url() созданного объекта.

    def form_valid(self, form):
        # Владелец назначается на сервере и не приходит из формы.
        form.instance.owner = self.request.user
        return super().form_valid(form)


class CertificateUpdateView(LoginRequiredMixin, DataMixin, SuccessMessageMixin, UpdateView):
    """Редактирование собственного сертификата (менеджер — любого)."""

    model = Certificate
    form_class = CertificateForm
    template_name = "certificates/certificate_form.html"
    context_object_name = "certificate"
    pk_url_kwarg = "certificate_id"
    title_page = "Редактирование сертификата"
    success_message = "Сертификат обновлён."

    def get_queryset(self):
        return Certificate.objects.available_to(self.request.user, "change_certificate")


# login_required — внешний декоратор: анонимный пользователь сначала
# перенаправляется на страницу входа, а GET-запрос к отзыву не выполняется.
@login_required
@require_POST
def certificate_revoke(request, certificate_id):
    certificate = get_object_or_404(
        Certificate.objects.available_to(request.user, "revoke_any_certificate"),
        pk=certificate_id,
        is_revoked=False,
    )
    certificate.revoke()
    messages.success(request, "Сертификат отозван.")
    return redirect(certificate)
