from datetime import date

from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, render

from .forms import DomainFilterForm, UnprotectedDomainForm
from .models import Domain


def domains(request):
    form = DomainFilterForm(request.GET or None)
    queryset = Domain.objects.with_certificate_state().order_by("name")
    if form.is_valid():
        data = form.cleaned_data
        queryset = queryset.search(data["query"])
        if data["organization"]:
            queryset = queryset.filter(organization=data["organization"])
        if data["protection"] == "protected":
            queryset = queryset.filter(protected_until__isnull=False)
        elif data["protection"] == "unprotected":
            queryset = queryset.filter(protected_until__isnull=True)
        ordering = {
            "name": "name",
            "-name": "-name",
            "organization": "organization__name",
        }.get(data["sort"], "name")
        queryset = queryset.order_by(ordering)
    page_obj = Paginator(queryset, 5).get_page(request.GET.get("page"))
    context = {
        "form": form,
        "domains": page_obj,
        "page_obj": page_obj,
        "query_string": request.GET.copy(),
    }
    context["query_string"].pop("page", None)
    context["query_string"] = context["query_string"].urlencode()
    return render(request, "domains/domain_list.html", context)


def domain_detail(request, slug):
    try:
        domain = get_object_or_404(
            Domain.objects.with_certificate_state().prefetch_related("certificates"),
            slug=slug,
        )
    except Http404:
        return render(
            request,
            "domains/domain_detail.html",
            {"domain": None},
            status=404,
        )
    context = {
        "domain": domain,
        "certificates": domain.certificates.select_related(
            "organization"
        ).order_by("-valid_to"),
    }
    return render(request, "domains/domain_detail.html", context)


def legacy_domain_detail(request, domain_id):
    try:
        domain = get_object_or_404(Domain, pk=domain_id)
    except Http404:
        return render(
            request,
            "domains/domain_detail.html",
            {"domain": None},
            status=404,
        )
    return domain_detail(request, domain.slug)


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
