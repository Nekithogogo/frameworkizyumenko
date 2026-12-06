"""Методы CertificateQuerySet, используемые представлениями."""
from datetime import date, timedelta

from django.contrib.auth.models import AnonymousUser

from certificates.models import Certificate


def test_active_returns_valid_certificates(certificate):
    assert certificate in Certificate.objects.active()


def test_active_excludes_revoked_and_expired(revoked_certificate, expired_certificate):
    active = Certificate.objects.active()
    assert revoked_certificate not in active
    assert expired_certificate not in active


def test_revoked_and_expired(revoked_certificate, expired_certificate, certificate):
    assert list(Certificate.objects.revoked().filter(serial_number__startswith="TEST")) == [
        revoked_certificate
    ]
    assert expired_certificate in Certificate.objects.expired()
    assert certificate not in Certificate.objects.expired()


def test_active_on_selected_date(certificate):
    """Сертификат, начинающийся сегодня, не действует вчера."""
    assert certificate not in Certificate.objects.active(date.today() - timedelta(days=1))
    assert certificate in Certificate.objects.active(certificate.valid_to)
    assert certificate not in Certificate.objects.active(certificate.valid_to + timedelta(days=1))


def test_expiring_uses_days_window(certificate_factory, domain):
    soon = certificate_factory("SOON-1", domain, start=-60, days=70)
    assert soon in Certificate.objects.expiring(30)
    assert soon not in Certificate.objects.expiring(5)


def test_search_by_serial_domain_and_organization(certificate, another_certificate):
    assert list(Certificate.objects.search("TEST-0001")) == [certificate]
    assert another_certificate in Certificate.objects.search("other.test")
    assert certificate in Certificate.objects.search("5000000001")
    assert Certificate.objects.search("").count() == Certificate.objects.count()


def test_available_to_owner_only(certificate, another_certificate, user):
    """Обычный пользователь получает только собственные сертификаты."""
    available = Certificate.objects.available_to(user)
    assert certificate in available
    assert another_certificate not in available
    assert set(available.values_list("owner", flat=True)) == {user.pk}


def test_available_to_manager_returns_all(certificate, another_certificate, manager):
    assert Certificate.objects.available_to(manager).count() == Certificate.objects.count()


def test_available_to_checks_requested_permission(certificate, another_user):
    """Отдельное разрешение на просмотр не даёт права отзывать чужие записи."""
    from django.contrib.auth.models import Permission

    another_user.user_permissions.add(Permission.objects.get(codename="view_certificate"))
    another_user = type(another_user).objects.get(pk=another_user.pk)
    assert certificate in Certificate.objects.available_to(another_user)
    assert certificate not in Certificate.objects.available_to(
        another_user, "revoke_any_certificate"
    )


def test_available_to_anonymous_is_empty(certificate):
    assert not Certificate.objects.available_to(AnonymousUser()).exists()


def test_type_statistics_groups_by_type(certificate_factory, domain, another_domain):
    certificate_factory("TYPE-1", domain, days=100, cert_type="EV")
    certificate_factory("TYPE-2", another_domain, days=200, cert_type="EV")
    row = next(item for item in Certificate.objects.filter(
        serial_number__startswith="TYPE").type_statistics())
    assert row["cert_type"] == "EV"
    assert row["certificates_count"] == 2
