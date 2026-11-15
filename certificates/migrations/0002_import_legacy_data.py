import json
from pathlib import Path

from django.db import migrations


def import_legacy_data(apps, schema_editor):
    Organization = apps.get_model("domains", "Organization")
    Domain = apps.get_model("domains", "Domain")
    Certificate = apps.get_model("certificates", "Certificate")
    data_dir = Path(__file__).resolve().parents[2] / "data"

    organizations = json.loads(
        (data_dir / "organizations.json").read_text(encoding="utf-8")
    )
    domains = json.loads((data_dir / "domains.json").read_text(encoding="utf-8"))
    certificates = json.loads(
        (data_dir / "certificates.json").read_text(encoding="utf-8")
    )

    for item in organizations:
        Organization.objects.update_or_create(
            pk=item["id"],
            defaults={
                "name": item["name"],
                "inn": item["inn"],
                "email": item["email"],
            },
        )
    for item in domains:
        Domain.objects.update_or_create(
            pk=item["id"],
            defaults={
                "name": item["name"],
                "organization_id": item["organization_id"],
                "slug": item["name"].replace(".", "-"),
            },
        )
    for item in certificates:
        Certificate.objects.update_or_create(
            pk=item["id"],
            defaults={
                "serial_number": item["serial_number"],
                "cert_type": item["cert_type"],
                "domain_id": item["domain_id"],
                "organization_id": item["organization_id"],
                "valid_from": item["valid_from"],
                "valid_to": item["valid_to"],
                "is_revoked": item["is_revoked"],
            },
        )


def remove_legacy_data(apps, schema_editor):
    apps.get_model("certificates", "Certificate").objects.all().delete()
    apps.get_model("domains", "Domain").objects.all().delete()
    apps.get_model("domains", "Organization").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("certificates", "0001_initial")]

    operations = [
        migrations.RunPython(import_legacy_data, remove_legacy_data),
    ]
