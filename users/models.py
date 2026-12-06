"""Пользовательская модель CertHub."""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Учётная запись сотрудника, выпускающего и сопровождающего сертификаты."""

    # Имя для отображения в интерфейсе; логин, пароль, e-mail,
    # признаки is_staff/is_active и права наследуются от AbstractUser.
    name = models.CharField("Имя", max_length=150)

    # Поля, которые запрашивает команда createsuperuser помимо username.
    REQUIRED_FIELDS = ["email", "name"]

    class Meta:
        ordering = ("name", "username")
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    def __str__(self):
        return self.name or self.username
