# Design and threat model

## Evidence to consensus to state

1. Registrar registers 2–4 distinct HTTPS URLs and a public credential identifier with 60 seconds–7 days TTL.
2. A verify transaction captures immutable configuration and expected revision in ordinary memory. Storage is not accessed by the nondeterministic closure.
3. The leader reads each page and normalizes whitespace. A bounded JSON extraction identifies the exact record, explicit current status, literal ISO date and a contiguous quote. Missing, huge, inaccessible, malformed and unsupported evidence is represented separately from documented facts.
4. Validators independently repeat source retrieval and extraction. The stable signature is the ordered tuple `(url, status, expiry)` per source, not a vague overall summary. For grounded facts they check the leader's quote against their own source and independently judge whether the specific quote actually supports the facts. The quote need not repeat the issuer name when the independent source extraction already establishes issuer context; the audit checks text, not real-world authenticity. Errors must also agree before acceptance. This conservative rule can reject a transaction during source churn; retry rather than silently publish a different status.
5. Deterministic logic computes conflict, quorum and status against the transaction's UTC day. Original source facts remain visible. Expiry at midnight following the stated date caps an active finding's freshness. A consistent suspension yields insufficient evidence with an explicit suspension reason because the requested enum does not include a separate suspended status.
6. Append-only findings and config histories are keyed by credential key plus revision/version; read methods expose them. Source changes immediately invalidate old freshness. Any caller can challenge an existing current-config finding by specifying the exact version/revision, reason and waiting for cooldown. A challenge is a fresh observation, not an arbitrary override, appeal court or proof of fraud.

## Threats and mitigations

| Threat | Mitigation / residual risk |
|---|---|
| Fake or cherry-picked official URLs | Registrar-only source selection. The registrar remains a trust anchor; the contract cannot independently certify that a domain belongs to an issuer. |
| Duplicate matching records / substring collision | Case-sensitive token boundaries on exact IDs, quote checks on the precise record, and independent LLM extraction. Tokens and sentence punctuation can still be ambiguous; conservative rejection is intentional. |
| Prompt injection or fabricated summary | Pages treated as data; independently checked quotes and per-source facts; separate excerpt audit. LLM error or coordinated injection remains possible, especially if source authors are malicious. |
| Changing pages and validators seeing different data | Stable per-source status/date comparison; exact leader quote grounding in validator data; reject divergent observations. |
| One inaccessible source | A single known status is insufficient; two matching documented sources still required. |
| Conflicting issuer publications | Any incompatible supported status or expiry date prevents a documented result; no majority hides contradictory evidence. |
| Stale frontend or simultaneous writes | Compare-and-swap on expected revision and config version; explicit freshness flag and expiry boundary. |
| Unbounded work | 2–4 URLs, page length/quote/identifier bounds, TTL limits and cooldown; transaction resource/gas controls remain network-level. A web response may already have consumed resources before length is checked. |
| Malicious URLs | HTTPS DNS-only format, no URL credentials, IP literals, ports or fragments; registrar must review URLs/redirect behavior. DNS/redirect resolution is performed by GenLayer web access and not independently validated here. |
| Public personal information | Use public, non-sensitive synthetic or issuer records; never add private IDs or PII to immutable storage. |

## Deterministic test coverage

Run `python -m unittest discover -s tests -v` using Python 3.12. Unit tests use a simulated SDK and deterministic fixture time. They cover all five outcome codes, two-source quorum, expiry-date boundaries, suspension, conflicts, malicious and duplicate URLs, mismatched identifiers, unsupported quotes/dates, role control, stale state, cooldown, config versions, freshness, challenge history and independent-replay rejection for source disagreement or failed quote audit. Live GenVM must be separately deployed and tested in Studio; a successful host-side run is not a deployment receipt.

## Production integration

Check `get_current` freshness; show evidence status and retrieval timestamp alongside outcome. Run periodic re-verification, retain historical records, and use trusted issuer directories and human review for ambiguous or consequential cases. Verification is a source-based observation rather than a claim of authenticity, ownership, competence, legal eligibility or permanent good standing.
