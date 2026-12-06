"""Модель Certificate: создание, связи, статусы и правила предметной области."""
from datetime import date, timedelta

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from certificates.models import Certificate


def test_certificate_creation(certificate, user, domain):
    """Сертификат сохраняется со связями, владельцем и типом по умолчанию."""
    assert certificate.pk is not None
    assert certificate.cert_type == Certificate.Type.DV
    assert certificate.domain == domain
    assert certificate.organization == domain.organization
    assert certificate.owner == user
    assert certificate.is_revoked is False


def test_reverse_relations(certificate, user, domain):
    """Через related_name доступны сертификаты домена, организации и владельца."""
    assert certificate in domain.certificates.all()
    assert certificate in domain.organization.certificates.all()
    assert certificate in user.certificates.all()


def test_string_representation(certificate):
    assert str(certificate) == "TEST-0001 — secure.test.example"


def test_absolute_url(certificate):
    assert certificate.get_absolute_url() == f"/certificates/{certificate.pk}/"


@pytest.mark.parametrize(
    "start, days, revoked, expected",
    [
        (-10, 100, False, "valid"),
        (-10, 20, False, "expiring"),
        (-100, 50, False, "expired"),
        (5, 100, False, "not_started"),
        (-10, 100, True, "revoked"),
    ],
)
def test_status(certificate_factory, domain, start, days, revoked, expected):
    """Статус вычисляется по датам и признаку отзыва на сегодняшний день."""
    certificate = certificate_factory(
        "STATUS-1", domain, start=start, days=days, is_revoked=revoked
    )
    assert certificate.status == expected


def test_days_left_and_total(certificate):
    assert certificate.days_total == 90
    assert certificate.days_left == 90


def test_revoke_changes_state_and_keeps_record(certificate):
    """Отзыв меняет признак, но запись остаётся в базе данных."""
    certificate.revoke()
    certificate.refresh_from_db()
    assert certificate.is_revoked is True
    assert Certificate.objects.filter(pk=certificate.pk).exists()


def test_clean_rejects_wrong_period_and_foreign_organization(domain, another_user):
    from domains.models import Organization

    stranger = Organization.objects.create(name="Чужая", inn="5000000009", email="x@y.ru")
    certificate = Certificate(
        serial_number="BAD-1",
        domain=domain,
        organization=stranger,
        valid_from=date.today(),
        valid_to=date.today(),
    )
    with pytest.raises(ValidationError) as error:
        certificate.clean()
    assert set(error.value.message_dict) == {"valid_to", "organization"}


def test_database_constraint_rejects_end_before_start(domain):
    """Ограничение CheckConstraint работает и в обход формы."""
    with pytest.raises(IntegrityError):
        Certificate.objects.create(
            serial_number="BAD-2",
            domain=domain,
            organization=domain.organization,
            valid_from=date.today(),
            valid_to=date.today() - timedelta(days=1),
        )
