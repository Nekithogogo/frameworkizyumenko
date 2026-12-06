"""Модели организаций и доменов CertHub."""
from datetime import date

from django.db import models
from django.db.models import Count, Max, Q
from django.urls import reverse
from django.utils.text import slugify


class Organization(models.Model):
    """Владелец доменов и заказчик сертификатов."""

    name = models.CharField("Название", max_length=200, unique=True)
    inn = models.CharField("ИНН", max_length=12, unique=True)
    email = models.EmailField("Контактный e-mail")

    class Meta:
        ordering = ("name",)
        verbose_name = "организация"
        verbose_name_plural = "организации"

    def __str__(self):
        return self.name


class DomainQuerySet(models.QuerySet):
    """Повторно используемые запросы к доменам."""

    def with_certificate_state(self, on_date=None):
        on_date = on_date or date.today()
        active = Q(
            certificates__is_revoked=False,
            certificates__valid_from__lte=on_date,
            certificates__valid_to__gte=on_date,
        )
        return self.select_related("organization").annotate(
            certificates_count=Count("certificates", distinct=True),
            protected_until=Max("certificates__valid_to", filter=active),
        )

    def unprotected(self, on_date=None):
        on_date = on_date or date.today()
        # Условия внутри одного filter() относятся к одному сертификату;
        # exclude() с теми же условиями проверял бы их по разным записям.
        protected = Domain.objects.filter(
            certificates__is_revoked=False,
            certificates__valid_from__lte=on_date,
            certificates__valid_to__gte=on_date,
        ).values("pk")
        return self.exclude(pk__in=protected).select_related("organization")

    def search(self, query):
        if not query:
            return self
        return self.filter(
            Q(name__icontains=query)
            | Q(organization__name__icontains=query)
            | Q(organization__inn__icontains=query)
        )


class Domain(models.Model):
    """Доменное имя, принадлежащее организации."""

    name = models.CharField(
        "Доменное имя",
        max_length=253,
        unique=True,
        help_text="Например, example.ru",
    )
    organization = models.ForeignKey(
        Organization,
        on_delete=models.PROTECT,
        related_name="domains",
        verbose_name="Организация",
    )
    slug = models.SlugField(
        "Адрес страницы", max_length=270, unique=True, blank=True
    )
    created_at = models.DateTimeField("Добавлен", auto_now_add=True)

    objects = DomainQuerySet.as_manager()

    class Meta:
        ordering = ("name",)
        verbose_name = "домен"
        verbose_name_plural = "домены"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "domain"
            slug = base_slug
            number = 2
            while Domain.objects.exclude(pk=self.pk).filter(slug=slug).exists():
                slug = f"{base_slug}-{number}"
                number += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("domains:detail", kwargs={"slug": self.slug})

    @property
    def organization_name(self):
        return self.organization.name
