"""Представления доменов: список, карточка по slug, перенаправление, поиск по дате."""
from django.urls import reverse

from domains.models import Domain


def test_list_context_and_pagination(client, organization):
    for number in range(6):
        Domain.objects.create(name=f"zz{number}.test.example", organization=organization)
    response = client.get(reverse("domains:list"), {"query": "zz", "sort": "-name"})
    assert response.status_code == 200
    assert response.context["title"] == "Домены"
    assert response.context["total_domains"] == 6
    assert [d.name for d in response.context["domains"]][0] == "zz5.test.example"
    assert len(response.context["domains"]) == 5
    assert 'href="?query=zz&amp;sort=-name&amp;page=2"' in response.content.decode()


def test_list_filters_by_protection(client, certificate, domain, another_domain):
    protected = client.get(reverse("domains:list"),
                           {"protection": "protected", "query": "test.example"})
    unprotected = client.get(reverse("domains:list"),
                             {"protection": "unprotected", "query": "test.example"})
    assert list(protected.context["domains"]) == [domain]
    assert list(unprotected.context["domains"]) == [another_domain]


def test_detail_by_slug(client, certificate, domain):
    response = client.get(domain.get_absolute_url())
    assert response.status_code == 200
    assert response.context["domain"] == domain
    assert list(response.context["certificates"]) == [certificate]
    assert response.context["title"] == f"Домен {domain.name}"
    content = response.content.decode()
    assert "ИНН 5000000001" in content
    assert "security@test.example" in content


def test_detail_hides_certificate_links_from_anonymous(client, certificate, domain):
    content = client.get(domain.get_absolute_url()).content.decode()
    assert "TEST-0001" in content
    assert certificate.get_absolute_url() not in content


def test_detail_shows_link_to_owner(authenticated_client, certificate, domain):
    content = authenticated_client.get(domain.get_absolute_url()).content.decode()
    assert certificate.get_absolute_url() in content


def test_unknown_slug_returns_custom_404(client, db):
    response = client.get(reverse("domains:detail", kwargs={"slug": "no-such-domain"}))
    assert response.status_code == 404
    assert "404 – страница не найдена" in response.content.decode()


def test_legacy_url_redirects_permanently(client, domain):
    response = client.get(reverse("domains:legacy_detail", kwargs={"domain_id": domain.pk}))
    assert response.status_code == 301
    assert response["Location"] == domain.get_absolute_url()
    assert client.get(reverse("domains:legacy_detail", kwargs={"domain_id": 999999})
                      ).status_code == 404


def test_unprotected_page_uses_date(client, certificate, domain, another_domain):
    response = client.get(reverse("domains:unprotected"),
                          {"date": certificate.valid_from.isoformat()})
    domains = list(response.context["domains"])
    assert another_domain in domains
    assert domain not in domains


def test_unprotected_page_reports_bad_date(client, db):
    response = client.get(reverse("domains:unprotected"), {"date": "31.12"})
    assert "Укажите дату в формате ГГГГ-ММ-ДД." in response.content.decode()
