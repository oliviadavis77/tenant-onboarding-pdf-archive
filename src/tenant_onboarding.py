"""Fill and archive a tenant onboarding form."""

from __future__ import annotations

import base64
import os
import time
from dataclasses import dataclass
from typing import Any

import requests


BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    def __init__(self, error: Any, status: int) -> None:
        super().__init__(str(error))
        self.error = error
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str, session: requests.Session | None = None) -> None:
        self.session = session or requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {api_key}"})

    def request(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        for attempt in range(4):
            response = self.session.request(method=method, url=f"{BASE_URL}{path}", json=body)
            envelope = response.json()
            if not envelope.get("ok"):
                if response.status_code == 429 and attempt < 3:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(envelope.get("error", "request rejected"), response.status_code)
            return envelope
        raise InfraiError("request retry budget exhausted", 429)


@dataclass(frozen=True)
class TenantOnboarding:
    tenant_id: str
    company_name: str
    admin_email: str
    account_state: str
    plan_name: str


def form_fields(onboarding: TenantOnboarding) -> dict[str, str]:
    return {
        "tenant_id": onboarding.tenant_id,
        "company_name": onboarding.company_name,
        "admin_email": onboarding.admin_email,
        "account_state": onboarding.account_state,
        "plan_name": onboarding.plan_name,
    }


def archive_key(onboarding: TenantOnboarding) -> str:
    return f"tenants/{onboarding.tenant_id}/onboarding-flattened.pdf"


def fill_and_archive(
    client: InfraiClient,
    onboarding: TenantOnboarding,
    source_pdf: bytes,
    bucket: str,
) -> str:
    filled = client.request(
        "POST",
        "/v1/pdf/form/fill",
        {"pdf": base64.b64encode(source_pdf).decode("ascii"), "fields": form_fields(onboarding), "flatten": True},
    )
    pdf_data = filled["data"]
    if isinstance(pdf_data, dict):
        pdf_data = pdf_data["pdf"]
    key = archive_key(onboarding)
    client.request(
        "PUT",
        f"/v1/storage/object/put/{bucket}/{key}",
        {"data_base64": pdf_data, "content_type": "application/pdf"},
    )
    return key


def main() -> None:
    api_key = os.environ["INFRAI_API_KEY"]
    bucket = os.environ.get("INFRAI_BUCKET", "tenant-onboarding")
    tenant = TenantOnboarding("tenant-acme", "Acme Cloud", "admin@acme.example", "active", "business")
    with open("sample-onboarding.pdf", "rb") as source:
        client = InfraiClient(api_key)
        print(fill_and_archive(client, tenant, source.read(), bucket))


if __name__ == "__main__":
    main()
