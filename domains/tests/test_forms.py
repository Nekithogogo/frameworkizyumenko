"""Формы фильтрации доменов и выбора даты проверки."""
import pytest

from domains.forms import DomainFilterForm, UnprotectedDomainForm


def test_filter_form_accepts_known_values(organization):
    form = DomainFilterForm(data={"organization": organization.pk, "protection": "protected",
                                  "sort": "-name", "query": "test"})
    assert form.is_valid()
    assert form.cleaned_data["organization"] == organization


@pytest.mark.parametrize("field, value", [("protection", "maybe"), ("sort", "id"),
                                          ("organization", "999999")])
def test_filter_form_rejects_unknown_values(db, field, value):
    form = DomainFilterForm(data={field: value})
    assert not form.is_valid()
    assert field in form.errors


@pytest.mark.parametrize("value, error", [("", "Укажите дату."),
                                          ("31.12", "Укажите дату в формате ГГГГ-ММ-ДД.")])
def test_unprotected_form_messages(value, error):
    form = UnprotectedDomainForm(data={"date": value})
    assert not form.is_valid()
    assert form.errors["date"] == [error]
