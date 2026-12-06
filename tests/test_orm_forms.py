"""Проверки моделей ORM, админки и форм ПР9–ПР11."""
import os
from datetime import date, timedelta

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "certhub.settings")
django.setup()

from django.contrib import admin  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.test import Client, TestCase  # noqa: E402

from certificates.forms import CertificateForm  # noqa: E402
from certificates.models import Certificate  # noqa: E402
from domains.models import Domain, Organization  # noqa: E402


class CertHubOrmTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.organization = Organization.objects.create(
            name="Тестовая организация",
            inn="1234567890",
            email="test@example.com",
        )
        cls.domain = Domain.objects.create(
            name="test.example.com",
            organization=cls.organization,
        )
        cls.certificate = Certificate.objects.create(
            serial_number="TEST-0001",
            cert_type=Certificate.Type.DV,
            domain=cls.domain,
            organization=cls.organization,
            valid_from=date.today(),
            valid_to=date.today() + timedelta(days=90),
        )
        cls.user = get_user_model().objects.create_user(
            username="owner", password="secret-pass-123", name="Владелец"
        )
        cls.certificate.owner = cls.user
        cls.certificate.save()

    def test_models_are_registered_in_admin(self):
        self.assertIn(Organization, admin.site._registry)
        self.assertIn(Domain, admin.site._registry)
        self.assertIn(Certificate, admin.site._registry)

    def test_domain_relations_and_absolute_url(self):
        self.assertEqual(self.domain.certificates.count(), 1)
        self.assertEqual(self.organization.domains.count(), 1)
        self.assertEqual(self.domain.get_absolute_url(), "/domains/testexamplecom/")

    def test_custom_querysets(self):
        self.assertIn(self.certificate, Certificate.objects.active())
        self.assertNotIn(self.domain, Domain.objects.unprotected())
        self.certificate.revoke()
        self.assertIn(self.certificate, Certificate.objects.revoked())
        self.assertIn(self.domain, Domain.objects.unprotected())

    def test_unprotected_checks_conditions_on_one_certificate(self):
        # Отозванный сертификат покрывает дату, а неотозванный начнётся позже:
        # условия выполняются для разных записей, действующего сертификата нет.
        check_date = date.today() + timedelta(days=10)
        Certificate.objects.create(
            serial_number="TEST-FUTURE",
            domain=self.domain,
            organization=self.organization,
            valid_from=date.today() + timedelta(days=200),
            valid_to=date.today() + timedelta(days=300),
        )
        self.certificate.revoke()
        self.assertIn(self.domain, Domain.objects.unprotected(check_date))

    def test_certificate_form_rejects_past_date(self):
        form = CertificateForm(data={
            "serial_number": "TEST-0002",
            "cert_type": Certificate.Type.OV,
            "domain": self.domain.pk,
            "valid_from": date.today() - timedelta(days=1),
            "valid_to": date.today() + timedelta(days=30),
        })
        self.assertFalse(form.is_valid())
        self.assertIn("valid_from", form.errors)

    def test_certificate_form_rejects_overlapping_period(self):
        form = CertificateForm(data={
            "serial_number": "TEST-0002",
            "cert_type": Certificate.Type.OV,
            "domain": self.domain.pk,
            "valid_from": date.today() + timedelta(days=1),
            "valid_to": date.today() + timedelta(days=30),
        })
        self.assertFalse(form.is_valid())
        self.assertIn("У домена уже есть", str(form.non_field_errors()))

    def test_create_edit_and_revoke_scenarios(self):
        free_domain = Domain.objects.create(
            name="free.example.com",
            organization=self.organization,
        )
        client = Client(HTTP_HOST="localhost")
        client.force_login(self.user)
        response = client.post("/certificates/create/", data={
            "serial_number": "TEST-0003",
            "cert_type": Certificate.Type.EV,
            "domain": free_domain.pk,
            "valid_from": date.today(),
            "valid_to": date.today() + timedelta(days=60),
        })
        created = Certificate.objects.get(serial_number="TEST-0003")
        self.assertRedirects(response, created.get_absolute_url())
        self.assertEqual(created.organization, self.organization)
        self.assertEqual(created.owner, self.user)

        response = client.post(
            f"/certificates/{created.pk}/edit/",
            data={
                "serial_number": "TEST-0003",
                "cert_type": Certificate.Type.OV,
                "domain": free_domain.pk,
                "valid_from": date.today(),
                "valid_to": date.today() + timedelta(days=70),
            },
        )
        self.assertRedirects(response, created.get_absolute_url())
        created.refresh_from_db()
        self.assertEqual(created.cert_type, Certificate.Type.OV)

        self.assertEqual(
            client.get(f"/certificates/{created.pk}/revoke/").status_code,
            405,
        )
        client.post(f"/certificates/{created.pk}/revoke/")
        created.refresh_from_db()
        self.assertTrue(created.is_revoked)

    def test_filtering_and_pagination_pages(self):
        client = Client(HTTP_HOST="localhost")
        client.force_login(self.user)
        response = client.get("/certificates/?query=TEST&status=active")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "TEST-0001")
        response = client.get("/domains/?query=test&protection=protected")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "test.example.com")
