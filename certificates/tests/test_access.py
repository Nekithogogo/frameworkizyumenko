"""Разграничение доступа к сертификатам: аноним, владелец, другой пользователь, менеджер."""
import pytest
from django.urls import reverse

from certificates.models import Certificate


@pytest.mark.parametrize(
    "url_name, needs_pk",
    [
        ("certificates:list", False),
        ("certificates:create", False),
        ("certificates:detail", True),
        ("certificates:edit", True),
    ],
)
def test_anonymous_is_redirected_to_login(client, certificate, url_name, needs_pk):
    url = reverse(url_name, args=[certificate.pk] if needs_pk else [])
    response = client.get(url)
    assert response.status_code == 302
    assert response["Location"] == f"{reverse('users:login')}?next={url}"


def test_anonymous_cannot_revoke(client, certificate):
    url = reverse("certificates:revoke", args=[certificate.pk])
    response = client.post(url)
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("users:login"))
    certificate.refresh_from_db()
    assert certificate.is_revoked is False


def test_list_shows_only_own_certificates(
    authenticated_client, another_client, certificate, another_certificate
):
    own = authenticated_client.get(reverse("certificates:list")).context["certificates"]
    other = another_client.get(reverse("certificates:list")).context["certificates"]
    assert list(own) == [certificate]
    assert list(other) == [another_certificate]


def test_filters_cannot_expose_another_users_certificates(authenticated_client, certificate,
                                                          another_certificate):
    response = authenticated_client.get(reverse("certificates:list"),
                                        {"query": another_certificate.serial_number})
    assert list(response.context["certificates"]) == []


@pytest.mark.parametrize("url_name", ["certificates:detail", "certificates:edit"])
def test_another_users_certificate_returns_404(authenticated_client, another_certificate,
                                               url_name):
    url = reverse(url_name, args=[another_certificate.pk])
    assert authenticated_client.get(url).status_code == 404


def test_cannot_update_another_users_certificate(authenticated_client, another_certificate):
    url = reverse("certificates:edit", args=[another_certificate.pk])
    response = authenticated_client.post(url, {
        "serial_number": "HACKED",
        "cert_type": "EV",
        "domain": another_certificate.domain.pk,
        "valid_from": another_certificate.valid_from.isoformat(),
        "valid_to": another_certificate.valid_to.isoformat(),
    })
    assert response.status_code == 404
    another_certificate.refresh_from_db()
    assert another_certificate.serial_number == "TEST-0004"


def test_cannot_revoke_another_users_certificate(authenticated_client, another_certificate):
    url = reverse("certificates:revoke", args=[another_certificate.pk])
    assert authenticated_client.post(url).status_code == 404
    another_certificate.refresh_from_db()
    assert another_certificate.is_revoked is False


def test_legacy_certificates_without_owner_are_hidden(authenticated_client, user):
    legacy = Certificate.objects.filter(owner__isnull=True).first()
    assert legacy is not None, "миграция 0002 должна перенести исходные сертификаты"
    response = authenticated_client.get(reverse("certificates:detail", args=[legacy.pk]))
    assert response.status_code == 404


def test_manager_sees_and_edits_all_certificates(manager_client, certificate,
                                                 another_certificate):
    response = manager_client.get(reverse("certificates:list"))
    assert response.context["total_certificates"] == Certificate.objects.count()
    assert manager_client.get(reverse("certificates:edit", args=[certificate.pk])
                              ).status_code == 200
    assert "Менеджер</span>" in response.content.decode()


def test_manager_can_revoke_any_certificate(manager_client, another_certificate):
    manager_client.post(reverse("certificates:revoke", args=[another_certificate.pk]))
    another_certificate.refresh_from_db()
    assert another_certificate.is_revoked is True


def test_regular_user_has_no_manager_badge(authenticated_client, certificate):
    response = authenticated_client.get(reverse("certificates:list"))
    assert response.context["is_manager"] is False
    assert "Менеджер</span>" not in response.content.decode()


def test_revoked_certificate_cannot_be_revoked_again(authenticated_client, revoked_certificate):
    url = reverse("certificates:revoke", args=[revoked_certificate.pk])
    assert authenticated_client.post(url).status_code == 404


@pytest.mark.parametrize("url_name", ["homepage:index", "domains:list", "certificates:statistics"])
def test_public_pages_keep_access(client, another_client, db, url_name):
    assert client.get(reverse(url_name)).status_code == 200
    assert another_client.get(reverse(url_name)).status_code == 200
