"""CertificateForm и CertificateFilterForm: проверка бизнес-правил выпуска."""
from datetime import date, timedelta

import pytest

from certificates.forms import CertificateFilterForm, CertificateForm


def shifted(days):
    return (date.today() + timedelta(days=days)).isoformat()


def test_valid_form_saves_certificate_with_domain_organization(certificate_data, domain):
    form = CertificateForm(data=certificate_data)
    assert form.is_valid(), form.errors
    certificate = form.save()
    assert certificate.organization == domain.organization
    assert certificate.serial_number == "TEST-NEW-01"


def test_owner_is_not_a_form_field():
    """Владельца назначает представление, а не пользователь через форму."""
    assert "owner" not in CertificateForm().fields
    assert "organization" not in CertificateForm().fields


def test_rejects_start_date_in_the_past(certificate_data):
    certificate_data["valid_from"] = shifted(-1)
    form = CertificateForm(data=certificate_data)
    assert not form.is_valid()
    assert form.errors["valid_from"] == ["Новый сертификат нельзя выпустить задним числом."]


@pytest.mark.parametrize("valid_to_shift", [0, -1])
def test_rejects_end_not_after_start(certificate_data, valid_to_shift):
    certificate_data["valid_to"] = shifted(valid_to_shift)
    form = CertificateForm(data=certificate_data)
    assert not form.is_valid()
    assert "valid_to" in form.errors


def test_rejects_overlapping_period_of_active_certificate(certificate, certificate_data):
    """Повторный сертификат на занятый период домена отклоняется."""
    form = CertificateForm(data=certificate_data)
    assert not form.is_valid()
    assert "У домена уже есть неотозванный сертификат" in form.non_field_errors()[0]


def test_allows_period_after_revocation(certificate, certificate_data):
    """Отозванный сертификат не блокирует выпуск нового на тот же период."""
    certificate.revoke()
    form = CertificateForm(data=certificate_data)
    assert form.is_valid(), form.errors


def test_allows_period_after_expiration(certificate_factory, domain, certificate_data):
    certificate_factory("OLD-1", domain, start=-400, days=365)
    assert CertificateForm(data=certificate_data).is_valid()


def test_rejects_duplicate_serial_number(certificate, certificate_data, another_domain):
    certificate_data.update(serial_number=certificate.serial_number, domain=another_domain.pk)
    form = CertificateForm(data=certificate_data)
    assert not form.is_valid()
    assert "serial_number" in form.errors


def test_edit_does_not_conflict_with_itself(certificate):
    """При редактировании текущий сертификат исключается из проверки пересечения."""
    data = {
        "serial_number": certificate.serial_number,
        "cert_type": "EV",
        "domain": certificate.domain.pk,
        "valid_from": certificate.valid_from.isoformat(),
        "valid_to": certificate.valid_to.isoformat(),
    }
    form = CertificateForm(data=data, instance=certificate)
    assert form.is_valid(), form.errors


def test_edit_allows_past_start_date_of_existing_certificate(certificate_factory, domain):
    old = certificate_factory("OLD-2", domain, start=-30, days=200)
    data = {
        "serial_number": old.serial_number,
        "cert_type": "DV",
        "domain": domain.pk,
        "valid_from": old.valid_from.isoformat(),
        "valid_to": (old.valid_to + timedelta(days=10)).isoformat(),
    }
    assert CertificateForm(data=data, instance=old).is_valid()


@pytest.mark.parametrize(
    "data, is_valid",
    [
        ({}, True),
        ({"status": "active", "sort": "-valid_to", "cert_type": "OV"}, True),
        ({"status": "unknown"}, False),
        ({"cert_type": "XX"}, False),
        ({"sort": "owner"}, False),
    ],
)
def test_filter_form_validates_choices(data, is_valid):
    assert CertificateFilterForm(data=data).is_valid() is is_valid
