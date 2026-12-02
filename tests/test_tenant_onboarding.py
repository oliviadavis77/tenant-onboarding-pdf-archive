from src.tenant_onboarding import TenantOnboarding, archive_key, form_fields


def test_active_tenant_gets_a_flattened_archive_name_and_admin_fields():
    tenant = TenantOnboarding("t-42", "Northwind", "ops@northwind.example", "active", "growth")

    assert archive_key(tenant) == "tenants/t-42/onboarding-flattened.pdf"
    assert form_fields(tenant)["account_state"] == "active"
    assert form_fields(tenant)["admin_email"] == "ops@northwind.example"
