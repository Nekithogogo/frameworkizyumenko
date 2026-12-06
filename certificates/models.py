"""Модель SSL-сертификата и запросы к ней."""
from datetime import date, timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Avg, Count, F, Max, Min, Q
from django.urls import reverse

from domains.models import Domain, Organization


class CertificateQuerySet(models.QuerySet):
    """Запросы предметной области для повторного использования."""

    def with_related(self):
        return self.select_related("domain", "organization", "owner")

    def active(self, on_date=None):
        on_date = on_date or date.today()
        return self.filter(
            is_revoked=False,
            valid_from__lte=on_date,
            valid_to__gte=on_date,
        )

    def revoked(self):
        return self.filter(is_revoked=True)

    def expired(self, on_date=None):
        on_date = on_date or date.today()
        return self.filter(is_revoked=False, valid_to__lt=on_date)

    def expiring(self, days=30, on_date=None):
        on_date = on_date or date.today()
        return self.active(on_date).filter(
            valid_to__lte=on_date + timedelta(days=days)
        )

    def available_to(self, user, permission="view_certificate"):
        """Сертификаты, доступные пользователю для указанного действия.

        Пользователь с разрешением (менеджер, суперпользователь) получает все
        записи, остальные — только сертификаты, владельцем которых являются.
        """
        if not user.is_authenticated:
            return self.none()
        if user.has_perm(f"certificates.{permission}"):
            return self
        return self.filter(owner=user)

    def search(self, query):
        if not query:
            return self
        return self.filter(
            Q(serial_number__icontains=query)
            | Q(domain__name__icontains=query)
            | Q(organization__name__icontains=query)
            | Q(organization__inn__icontains=query)
        )

    def type_statistics(self):
        return self.values("cert_type").annotate(
            certificates_count=Count("id"),
            avg_days=Avg(F("valid_to") - F("valid_from")),
            first_issued=Min("valid_from"),
            last_valid_to=Max("valid_to"),
        ).order_by("cert_type")


class Certificate(models.Model):
    """SSL-сертификат домена."""

    class Type(models.TextChoices):
        DV = "DV", "DV — проверка домена"
        OV = "OV", "OV — проверка организации"
        EV = "EV", "EV — расширенная проверка"

    serial_number = models.CharField(
        "Серийный номер", max_length=50, unique=True
    )
    cert_type = models.CharField(
        "Тип", max_length=2, choices=Type.choices, default=Type.DV
    )
    domain = models.ForeignKey(
        Domain,
        on_delete=models.PROTECT,
        related_name="certificates",
        verbose_name="Домен",
    )
    organization = models.ForeignKey(
        Organization,
        on_delete=models.PROTECT,
        related_name="certificates",
        verbose_name="Организация",
    )
    valid_from = models.DateField("Действует с")
    valid_to = models.DateField("Действует до")
    is_revoked = models.BooleanField("Отозван", default=False)
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    # Сотрудник, выпустивший сертификат. Назначается на сервере из
    # request.user; у записей, перенесённых из JSON, владельца нет.
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="certificates",
        verbose_name="Ответственный",
        null=True,
        blank=True,
    )

    objects = CertificateQuerySet.as_manager()

    class Meta:
        ordering = ("valid_to", "serial_number")
        verbose_name = "сертификат"
        verbose_name_plural = "сертификаты"
        permissions = [
            ("revoke_any_certificate", "Может отзывать любые сертификаты"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(valid_to__gt=F("valid_from")),
                name="certificate_valid_to_after_valid_from",
            ),
        ]

    def __str__(self):
        return f"{self.serial_number} — {self.domain.name}"

    def clean(self):
        errors = {}
        if self.valid_from and self.valid_to and self.valid_to <= self.valid_from:
            errors["valid_to"] = "Дата окончания должна быть позже даты начала."
        if self.domain_id and self.organization_id:
            if self.domain.organization_id != self.organization_id:
                errors["organization"] = (
                    "Организация должна владеть выбранным доменом."
                )
        if errors:
            raise ValidationError(errors)

    def get_absolute_url(self):
        return reverse(
            "certificates:detail", kwargs={"certificate_id": self.pk}
        )

    def revoke(self):
        if not self.is_revoked:
            self.is_revoked = True
            self.save(update_fields=("is_revoked",))

    @property
    def status(self):
        today = date.today()
        if self.is_revoked:
            return "revoked"
        if self.valid_from > today:
            return "not_started"
        if self.valid_to < today:
            return "expired"
        if self.valid_to <= today + timedelta(days=30):
            return "expiring"
        return "valid"

    @property
    def days_left(self):
        return (self.valid_to - date.today()).days

    @property
    def days_total(self):
        return (self.valid_to - self.valid_from).days

    @property
    def domain_name(self):
        return self.domain.name

    @property
    def organization_name(self):
        return self.organization.name

    @property
    def inn(self):
        return self.organization.inn

    @property
    def email(self):
        return self.organization.email
