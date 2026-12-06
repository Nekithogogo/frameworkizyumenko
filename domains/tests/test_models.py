"""Модели Organization и Domain, методы DomainQuerySet."""
from datetime import date, timedelta

from domains.models import Domain


def test_domain_slug_is_generated(organization):
    first = Domain.objects.create(name="shop.test.example", organization=organization)
    second = Domain.objects.create(name="shop-test.example", organization=organization)
    assert first.slug == "shoptestexample"
    assert second.slug == "shop-testexample"


def test_slug_collision_gets_numeric_suffix(organization):
    Domain.objects.create(name="a.example", organization=organization)
    duplicate = Domain.objects.create(name="aexample", organization=organization)
    assert duplicate.slug == "aexample-2"


def test_absolute_url_and_str(domain, organization):
    assert domain.get_absolute_url() == f"/domains/{domain.slug}/"
    assert str(domain) == "secure.test.example"
    assert str(organization) == "ООО «Тест»"
    assert domain in organization.domains.all()


def test_with_certificate_state(certificate, domain, another_domain, revoked_certificate):
    domains = {d.pk: d for d in Domain.objects.with_certificate_state()}
    assert domains[domain.pk].protected_until == certificate.valid_to
    assert domains[domain.pk].certificates_count == 1
    assert domains[another_domain.pk].protected_until is None


def test_unprotected_lists_domains_without_active_certificate(
    certificate, domain, another_domain
):
    unprotected = Domain.objects.unprotected()
    assert another_domain in unprotected
    assert domain not in unprotected
    assert domain in Domain.objects.unprotected(certificate.valid_to + timedelta(days=1))


def test_unprotected_checks_conditions_on_one_certificate(certificate_factory, domain):
    """Регрессия ПР14: отозванный и будущий сертификаты вместе не дают защиту."""
    certificate_factory("REVOKED", domain, start=-10, days=100, is_revoked=True)
    certificate_factory("FUTURE", domain, start=200, days=100)
    assert domain in Domain.objects.unprotected(date.today())


def test_search(domain, another_domain):
    assert list(Domain.objects.search("secure.test")) == [domain]
    assert set(Domain.objects.search("5000000001")) == {domain, another_domain}
