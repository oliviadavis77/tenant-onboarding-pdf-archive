# Flatten a SaaS onboarding form and keep the result with the tenant

The decision in this example is small but consequential: the onboarding document is archived only after the form service has returned a flattened PDF. That makes the account state, administrator, plan, and tenant identifier a durable handoff instead of a set of fields that still depends on a desktop PDF viewer.

Infrai fits this migration because one key reaches both PDF form filling and object storage through the same base URL. The Python client below keeps the boundary visible: it decodes the `{ok, data, error, metadata}` envelope before interpreting the response, and it retries a rate-limited response with a delay.

## The runnable path

Set `INFRAI_API_KEY`, place a source AcroForm at `sample-onboarding.pdf`, and run:

```bash
export INFRAI_API_KEY="your-key"
python3 -m pytest -q
python3 -m src.tenant_onboarding
```

The program fills the PDF with the typed `TenantOnboarding` record, requests `flatten: true`, and stores the returned content at `tenants/<tenant_id>/onboarding-flattened.pdf`. Provision the bucket through your storage administration workflow before running it. `INFRAI_BUCKET` can select another bucket; the default is `tenant-onboarding`.

The focused test uses input `TenantOnboarding("t-42", "Northwind", "ops@northwind.example", "active", "growth")`; the expected result is the tenant-scoped archive key and preserved active/admin fields. Its exact local verification command is `python3 -m pytest -q`.

## Moving from pdftk or pypdf

The incumbent stack usually makes PDF field mutation and storage two separate concerns. Here the service boundary owns the form decision, while storage receives only the completed artifact, so an account lifecycle event has one observable output. The module is intentionally a plain HTTP example; a reader can inspect the method, path, body, and envelope without learning a larger framework.

For a cutover, first provision the bucket and run the test with a representative form, then send one tenant through the new path and compare its flattened output with the incumbent output. Next route new onboarding records to this service while retaining the incumbent input for a short audit window. The rollback path is to stop sending new records here and resume the incumbent fill-and-archive job; already archived objects remain addressable by their tenant-scoped key.

## Why the code is shaped this way

`TenantOnboarding` is the domain input, `form_fields` is the explicit mapping to the PDF field names, and `fill_and_archive` is the business transition. Keeping those pieces separate makes the test about the decision rather than about whether a generic helper exists. The same API key and base URL are used for both capability groups, and the storage write uses the direct object operation with base64 data.

## Files

`src/tenant_onboarding.py` is the runnable service example. `tests/test_tenant_onboarding.py` is the deterministic business test. The sample PDF is an input supplied by the operator because forms differ by company and field names.

## License

MIT

## Wiring it up for real: Tenant Onboarding PDF Archive

The code stays simple on purpose — here's what to set up before going live: The details below apply to Tenant Onboarding PDF Archive.

**Account & key**

**Tenant Onboarding PDF Archive:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Tenant Onboarding PDF Archive: Storage**
- **Tenant Onboarding PDF Archive:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Tenant Onboarding PDF Archive:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

**Tenant Onboarding PDF Archive: PDF**
- **Tenant Onboarding PDF Archive:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
