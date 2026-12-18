# CredentialTrace — Public Credential Status Verifier

A standalone GenLayer Intelligent Contract for versioned, evidence-grounded observations of public professional credentials, accreditation records and other issuer-published statuses. It is an integration primitive, not a credential issuer, identity proof or a full application.

## Why GenLayer?

Credentials advertised as valid may have been revoked or expired. The contract reads two to four registrar-approved public issuer URLs inside a nondeterministic operation. Every validator independently retrieves the same sources and extracts status, exact identifier and literal ISO expiration date. A custom `gl.vm.run_nondet_unsafe` validator compares per-source facts, checks that the leader's quotations occur on independently fetched pages and separately audits whether the specific quotation supports the claimed status and date. A formatting-only answer cannot pass validation. Only the consensus result enters persistent state.

The deterministic layer applies calendar rules, requires two concordant documented sources, detects incompatible facts, stores evidence and timestamps, and expires stale observations. Sources on the same issuer domain can corroborate different published records; this is source corroboration, not proof of multiple independent issuers.

## Result policy

| Outcome | Interpretation |
|---|---|
| `DOCUMENTED_ACTIVE` | At least two consistent sources explicitly report active status; any stated expiry is not past. |
| `DOCUMENTED_EXPIRED` | At least two consistent sources explicitly report expiration or state a date that has passed. |
| `DOCUMENTED_REVOKED` | At least two consistent sources explicitly report current revocation. |
| `SOURCE_CONFLICT` | Grounded status or expiry facts conflict, including explicit expiration before the stated end date. |
| `INSUFFICIENT_EVIDENCE` | Too few concordant facts, no explicit status, inaccessible/unsupported sources, or documented suspension (never treated as active). |

A future expiry alone does not prove active status. Absence from a revocation list is not proof of validity. UTC dates are inclusive through the expiration day. A fresh result is an observation, not a guarantee that nothing changed since observation.

## Contract API

The deploying account is the registrar; no external wallet connection is required in Studio. The registrar curates official sources, while anyone can request verification and challenge existing evidence. Credential keys are SHA-256 of the canonical JSON `[issuer, identifier]` pair; names and identifiers are case-sensitive.

| Write method | Purpose |
|---|---|
| `register(issuer, identifier, source_urls, ttl_seconds)` | Create version 1; returns credential key. |
| `update_sources(key, expected_version, source_urls, ttl_seconds)` | Registrar-only source/TTL update; invalidates current freshness. |
| `verify(key, expected_version, expected_revision)` | Resolve sources and append a finding. Initial revision is 0. |
| `challenge(key, expected_version, expected_revision, reason)` | Reverify current-config finding and append a linked revision with reason. |

| View method | Purpose |
|---|---|
| `get_registrar()` | Registrar address. |
| `get_config(key)` | Current config JSON. |
| `get_config_version(key, version)` | Immutable original config JSON. |
| `get_finding(key, revision)` | Historical record JSON. |
| `get_current(key)` | Current revision/config, freshness flag, and latest finding (or null). |

Returned records are canonical JSON strings for simple Studio integration. Findings include exact config version, timestamp, TTL bound, requesting address, adjudication reason, source URLs, status/date/quote plus quote SHA-256, predecessor and challenge reason. Callers must check `fresh` as well as `status`. Verify/challenge use optimistic config/revision guards and a 60-second same-config cooldown. They never overwrite history.

## Live Studionet demo

**Deployed and verified** on December 18, 2026, using the built-in Studio test account. [Open CredentialTrace in GenLayer Explorer](https://explorer-studio.genlayer.com/address/0xD8B98E9Baefc7A4bA5f0FD2e2c84f03A1f0429Eb). The registration, initial verification, code correction and successful challenge finalized, and finalized reads confirmed the initial and latest revisions. The observations use two commit-pinned synthetic public sources. [Review deployment evidence, immutable source versions, transaction receipts and limitations](docs/deployment-evidence.md).

## Run locally

```sh
python -m unittest discover -s tests -v
python -m py_compile contracts/credential_trace.py
```

The 43 unit tests exercise the actual contract's deterministic rules and state workflow, plus simulated leader/validator replay. A minimal mocked GenVM SDK is used; these are not live network integration tests. See [design and security boundaries](docs/design.md) and [Studio deployment walkthrough](docs/studio.md).

## Repository layout

- `contracts/credential_trace.py` — self-contained contract; paste directly in Studio.
- `tests/test_credential_trace.py` — host-side tests with explicit mocked consensus.
- `examples/` — synthetic credential pages for reproducible public fetch demonstrations.
- `docs/` — architecture, limitations and deployment instructions.

## Scope

The MVP supports publicly accessible text pages with exact credential IDs, explicit current statuses and optionally literal ISO expiry dates. It is not legal/professional certification advice, does not authenticate the identity of a credential holder, does not bypass access controls and cannot prove that a registrar or issuer publication is trustworthy. Do not submit private identifiers or personal data; source URLs, evidence quotations and request metadata become public persistent records. Detecting trusted issuer domains, cryptographic credential signatures, non-ISO date formats, ambiguous status history, redirects and privacy-sensitive redaction are outside this MVP. Do not use the result as the sole basis of hiring or other high-impact decisions.

License: MIT.
