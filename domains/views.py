from datetime import date

from django.shortcuts import get_object_or_404, render
from django.views.generic import DetailView, ListView, RedirectView

from certhub.utils import DataMixin

from .forms import DomainFilterForm, UnprotectedDomainForm
from .models import Domain

SORT_FIELDS = {
    "name": "name",
    "-name": "-name",
    "organization": "organization__name",
}
PROTECTION_FILTERS = {
    "protected": {"protected_until__isnull": False},
    "unprotected": {"protected_until__isnull": True},
}


class DomainListView(DataMixin, ListView):
    """Каталог доменов с поиском, фильтрами и постраничным выводом."""

    model = Domain
    template_name = "domains/domain_list.html"
    context_object_name = "domains"
    title_page = "Домены"
    extra_context = {
        "page_description": "Домены организаций и состояние их защиты",
    }

    def get_queryset(self):
        self.filter_form = DomainFilterForm(self.request.GET or None)
        queryset = Domain.objects.with_certificate_state()
        if not self.filter_form.is_valid():
            return queryset.order_by("name")
        data = self.filter_form.cleaned_data
        queryset = queryset.search(data["query"])
        if data["organization"]:
            queryset = queryset.filter(organization=data["organization"])
        queryset = queryset.filter(**PROTECTION_FILTERS.get(data["protection"], {}))
        return queryset.order_by(SORT_FIELDS.get(data["sort"], "name"), "id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            form=self.filter_form,
            total_domains=self.object_list.count(),
        )


class DomainDetailView(DataMixin, DetailView):
    """Карточка домена: объект ищется по slug из адреса страницы."""

    model = Domain
    template_name = "domains/domain_detail.html"
    context_object_name = "domain"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        return Domain.objects.with_certificate_state()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"Домен {self.object.name}",
            certificates=self.object.certificates.select_related(
                "organization"
            ).order_by("-valid_to"),
        )


class LegacyDomainRedirectView(RedirectView):
    """Старые адреса /domains/<id>/ перенаправляются на адрес со slug."""

    permanent = True

    def get_redirect_url(self, *args, **kwargs):
        return get_object_or_404(Domain, pk=kwargs["domain_id"]).get_absolute_url()


def unprotected_domains(request):
    """Домены без действующего сертификата на дату из параметра ?date=."""
    initial = {"date": request.GET.get("date", date.today())}
    form = UnprotectedDomainForm(request.GET or None, initial=initial)
    domains_list = Domain.objects.none()
    check_date = ""
    if form.is_valid():
        check_date = form.cleaned_data["date"]
        domains_list = Domain.objects.unprotected(check_date)
    context = {
        "form": form,
        "check_date": check_date,
        "domains": domains_list,
    }
    return render(request, "domains/unprotected.html", context)
