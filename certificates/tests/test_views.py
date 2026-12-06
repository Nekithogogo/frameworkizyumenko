"""Классовые представления сертификатов для авторизованного владельца."""
from datetime import date, timedelta

import pytest
from django.contrib.messages import get_messages
from django.urls import reverse

from certificates.models import Certificate

LIST_URL = reverse("certificates:list")


def test_list_uses_template_and_context(authenticated_client, certificate):
    response = authenticated_client.get(LIST_URL)
    assert response.status_code == 200
    assert "certificates/certificate_list.html" in [t.name for t in response.templates]
    assert list(response.context["certificates"]) == [certificate]
    assert response.context["total_certificates"] == 1
    assert response.context["title"] == "Сертификаты"
    assert "<title>Сертификаты – CertHub</title>" in response.content.decode()


def test_list_paginates_by_five_and_keeps_filters(
    authenticated_client, certificate_factory, user, organization
):
    from domains.models import Domain

    for number in range(7):
        domain = Domain.objects.create(name=f"page{number}.test.example",
                                       organization=organization)
        certificate_factory(f"PAGE-{number}", domain, owner=user, cert_type="OV")
    response = authenticated_client.get(LIST_URL, {"cert_type": "OV", "sort": "serial_number"})
    assert response.context["is_paginated"] is True
    assert len(response.context["certificates"]) == 5
    assert response.context["paginator"].num_pages == 2
    # Ссылка на следующую страницу сохраняет фильтр и сортировку ({% querystring %}).
    assert 'href="?cert_type=OV&amp;sort=serial_number&amp;page=2"' in response.content.decode()

    second = authenticated_client.get(LIST_URL, {"cert_type": "OV", "sort": "serial_number",
                                                 "page": 2})
    assert [c.serial_number for c in second.context["certificates"]] == ["PAGE-5", "PAGE-6"]
    assert second.context["total_certificates"] == 7


def test_list_filters_by_status(authenticated_client, certificate, revoked_certificate):
    response = authenticated_client.get(LIST_URL, {"status": "revoked"})
    assert list(response.context["certificates"]) == [revoked_certificate]


def test_list_reports_invalid_filter(authenticated_client, certificate):
    response = authenticated_client.get(LIST_URL, {"status": "wrong"})
    assert response.status_code == 200
    assert response.context["error"] == "Проверьте введённые значения фильтров."


def test_empty_list_shows_message_not_404(authenticated_client, certificate):
    """allow_empty=True: пустая выборка — сообщение, а не ошибка 404."""
    response = authenticated_client.get(LIST_URL, {"query": "nothing-matches"})
    assert response.status_code == 200
    assert "Сертификаты не найдены." in response.content.decode()


def test_missing_page_returns_404(authenticated_client, certificate):
    assert authenticated_client.get(LIST_URL, {"page": 99}).status_code == 404


def test_detail_shows_certificate_and_dynamic_title(authenticated_client, certificate):
    response = authenticated_client.get(certificate.get_absolute_url())
    assert response.status_code == 200
    assert response.context["certificate"] == certificate
    assert response.context["title"] == "Сертификат TEST-0001"
    content = response.content.decode()
    assert "Тестовый пользователь" in content
    assert reverse("certificates:edit", args=[certificate.pk]) in content


def test_detail_of_missing_certificate_returns_404(authenticated_client):
    assert authenticated_client.get(reverse("certificates:detail", args=[999999])
                                    ).status_code == 404


def test_create_assigns_current_user_as_owner(authenticated_client, certificate_data, user):
    response = authenticated_client.post(reverse("certificates:create"), certificate_data)
    created = Certificate.objects.get(serial_number="TEST-NEW-01")
    assert response.status_code == 302
    assert response["Location"] == created.get_absolute_url()
    assert created.owner == user
    messages = [str(m) for m in get_messages(response.wsgi_request)]
    assert messages == ["Сертификат успешно выпущен."]


def test_create_ignores_owner_sent_in_post(authenticated_client, certificate_data, user,
                                           another_user):
    certificate_data["owner"] = another_user.pk
    authenticated_client.post(reverse("certificates:create"), certificate_data)
    assert Certificate.objects.get(serial_number="TEST-NEW-01").owner == user


def test_create_with_errors_rerenders_form(authenticated_client, certificate_data):
    certificate_data["valid_from"] = (date.today() - timedelta(days=2)).isoformat()
    response = authenticated_client.post(reverse("certificates:create"), certificate_data)
    assert response.status_code == 200
    assert response.context["form"].errors["valid_from"]
    assert 'value="TEST-NEW-01"' in response.content.decode()
    assert not Certificate.objects.filter(serial_number="TEST-NEW-01").exists()


def test_update_own_certificate(authenticated_client, certificate):
    url = reverse("certificates:edit", args=[certificate.pk])
    assert authenticated_client.get(url).context["form"].instance == certificate
    response = authenticated_client.post(url, {
        "serial_number": certificate.serial_number,
        "cert_type": "EV",
        "domain": certificate.domain.pk,
        "valid_from": certificate.valid_from.isoformat(),
        "valid_to": certificate.valid_to.isoformat(),
    })
    assert response.status_code == 302
    certificate.refresh_from_db()
    assert certificate.cert_type == "EV"


def test_revoke_own_certificate_by_post(authenticated_client, certificate):
    response = authenticated_client.post(reverse("certificates:revoke", args=[certificate.pk]))
    assert response.status_code == 302
    certificate.refresh_from_db()
    assert certificate.is_revoked is True


def test_revoke_rejects_get(authenticated_client, certificate):
    response = authenticated_client.get(reverse("certificates:revoke", args=[certificate.pk]))
    assert response.status_code == 405
    certificate.refresh_from_db()
    assert certificate.is_revoked is False


@pytest.mark.parametrize("url_name", ["certificates:expiring", "certificates:statistics"])
def test_public_pages_open_without_login(client, db, url_name):
    response = client.get(reverse(url_name))
    assert response.status_code == 200


def test_expiring_page_validates_days(client, db):
    assert client.get(reverse("certificates:expiring"), {"days": "abc"}).context["days"] == 30
    assert client.get(reverse("certificates:expiring"), {"days": 5000}).context["days"] == 398
