"""Формы поиска и управления сертификатами."""
from datetime import date

from django import forms
from django.core.exceptions import ValidationError

from .models import Certificate


class CertificateFilterForm(forms.Form):
    STATUS_CHOICES = (
        ("", "Все статусы"),
        ("active", "Действующие"),
        ("expiring", "Истекают в течение 30 дней"),
        ("expired", "Истёкшие"),
        ("revoked", "Отозванные"),
    )
    SORT_CHOICES = (
        ("valid_to", "Сначала ближайшее окончание"),
        ("-valid_to", "Сначала позднее окончание"),
        ("serial_number", "По серийному номеру"),
        ("domain__name", "По домену"),
    )

    query = forms.CharField(
        label="Поиск",
        required=False,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Номер, домен, организация"}
        ),
    )
    cert_type = forms.ChoiceField(
        label="Тип",
        choices=(("", "Все типы"), *Certificate.Type.choices),
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    status = forms.ChoiceField(
        label="Статус",
        choices=STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    sort = forms.ChoiceField(
        label="Сортировка",
        choices=SORT_CHOICES,
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )


class CertificateForm(forms.ModelForm):
    """Выпуск и редактирование сертификата с бизнес-валидацией."""

    class Meta:
        model = Certificate
        fields = ("serial_number", "cert_type", "domain", "valid_from", "valid_to")
        labels = {
            "serial_number": "Серийный номер",
            "cert_type": "Тип сертификата",
            "domain": "Домен",
            "valid_from": "Действует с",
            "valid_to": "Действует до",
        }
        help_texts = {
            "serial_number": "Уникальный номер, например CH-000007.",
            "valid_to": "Дата окончания должна быть позже даты начала.",
        }
        widgets = {
            "serial_number": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "CH-000007"}
            ),
            "cert_type": forms.Select(attrs={"class": "form-select"}),
            "domain": forms.Select(attrs={"class": "form-select"}),
            "valid_from": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "valid_to": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
        }

    def clean_valid_from(self):
        valid_from = self.cleaned_data["valid_from"]
        if not self.instance.pk and valid_from < date.today():
            raise ValidationError("Новый сертификат нельзя выпустить задним числом.")
        return valid_from

    def clean(self):
        cleaned_data = super().clean()
        domain = cleaned_data.get("domain")
        valid_from = cleaned_data.get("valid_from")
        valid_to = cleaned_data.get("valid_to")
        if not all((domain, valid_from, valid_to)):
            return cleaned_data
        if valid_to <= valid_from:
            self.add_error("valid_to", "Дата окончания должна быть позже даты начала.")
            return cleaned_data
        overlaps = Certificate.objects.filter(
            domain=domain,
            is_revoked=False,
            valid_from__lte=valid_to,
            valid_to__gte=valid_from,
        ).exclude(pk=self.instance.pk)
        if overlaps.exists():
            raise ValidationError(
                "У домена уже есть неотозванный сертификат на часть выбранного периода."
            )
        return cleaned_data

    def save(self, commit=True):
        certificate = super().save(commit=False)
        certificate.organization = certificate.domain.organization
        if commit:
            certificate.full_clean()
            certificate.save()
        return certificate
