"""Формы приложения доменов."""
from django import forms

from .models import Organization


class DomainFilterForm(forms.Form):
    PROTECTION_CHOICES = (
        ("", "Все домены"),
        ("protected", "Защищённые"),
        ("unprotected", "Незащищённые"),
    )
    SORT_CHOICES = (
        ("name", "По имени А–Я"),
        ("-name", "По имени Я–А"),
        ("organization", "По организации"),
    )

    query = forms.CharField(
        label="Поиск",
        required=False,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Домен, организация, ИНН"}
        ),
    )
    organization = forms.ModelChoiceField(
        label="Организация",
        queryset=Organization.objects.all(),
        required=False,
        empty_label="Все организации",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    protection = forms.ChoiceField(
        label="Защита",
        choices=PROTECTION_CHOICES,
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    sort = forms.ChoiceField(
        label="Сортировка",
        choices=SORT_CHOICES,
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )


class UnprotectedDomainForm(forms.Form):
    date = forms.DateField(
        label="Дата проверки",
        error_messages={
            "required": "Укажите дату.",
            "invalid": "Укажите дату в формате ГГГГ-ММ-ДД.",
        },
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
