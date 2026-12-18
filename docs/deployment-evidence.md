# Verified Studionet deployment and smoke test

**Observed on December 18, 2026 (Asia/Colombo).** Stable Studionet, chain ID 61999, Studio UI v0.123.9, built-in Studio test account `0xd410A16A05022918E5F8FBC0f4aCBA41AD86F00C`. No external wallet connected. All successful listed writes reached finalized status in normal/full-consensus mode (the code upgrade is a Studio upgrade transaction). Test GEN only.

## Submission evidence

- **GenLayer Explorer contract:** [0xD8B98E9Baefc7A4bA5f0FD2e2c84f03A1f0429Eb](https://explorer-studio.genlayer.com/address/0xD8B98E9Baefc7A4bA5f0FD2e2c84f03A1f0429Eb)
- **Initial deployed source:** [9e7d9349fe186351680a2e7af1ee2957f53e0619](https://github.com/amzar1st/CredentialTrace-Public-Credential-Status-Verifier/blob/9e7d9349fe186351680a2e7af1ee2957f53e0619/contracts/credential_trace.py)
- **Current upgraded source:** [790a84a98da73f06579950202db6307ff06858e5](https://github.com/amzar1st/CredentialTrace-Public-Credential-Status-Verifier/blob/790a84a98da73f06579950202db6307ff06858e5/contracts/credential_trace.py)
- **SHA-256 of upgraded repository source file:** `a6bd257284f244e8e4472b9095bfb7b6b477d6c0325d38838f5732abacf560a3`
- **Source comparison:** [initial deployment → audit fix](https://github.com/amzar1st/CredentialTrace-Public-Credential-Status-Verifier/compare/9e7d9349fe186351680a2e7af1ee2957f53e0619...790a84a98da73f06579950202db6307ff06858e5)

The Explorer contract Code tab displayed the original creation source after upgrade; inspect the finalized upgrade transaction's **Data** tab (`new_code`) for the updated audit prompt, and the linked immutable source commit above. Both source versions are published; the contract address and existing credential state were retained through the upgrade.

## Transaction trail

| Action | Explorer receipt | Observed result |
|---|---|---|
| Deploy | [0x6d903547…](https://explorer-studio.genlayer.com/tx/0x6d903547f8dec51f57e0c7b37a4677e1aa3daabfbee3c3f180508a35e1a020f0) | FINALIZED, SUCCESS, Accepted |
| Register synthetic credential | [0x924fe8f4…](https://explorer-studio.genlayer.com/tx/0x924fe8f406cc81a1b86af80c94c322d075418cb04845b6667b52f964a6e6c1dc) | FINALIZED, SUCCESS, Accepted |
| First verification | [0xee09bc23…](https://explorer-studio.genlayer.com/tx/0xee09bc23fd22a4d34ed22c2506d033b509b3a0207c5173a1f02ed94060df61e5) | FINALIZED, SUCCESS, Accepted; revision 1 DOCUMENTED_ACTIVE |
| Initial challenge | [0x92bc6030…](https://explorer-studio.genlayer.com/tx/0x92bc6030cf4a338f91e3834926d6da15981bb4fd0036d75111d21af374100af7) | FINALIZED, leader SUCCESS but consensus Undetermined; no revision published |
| Quote-audit correction | [0xdb7e9860…](https://explorer-studio.genlayer.com/tx/0xdb7e986070eb7c195b68acd98f48beafba3cca240cd2182e9e6c67cde2248c73) | FINALIZED code upgrade; inspect Data/new_code for revised logic |
| Challenge after correction | [0x3d06ec0f…](https://explorer-studio.genlayer.com/tx/0x3d06ec0f50ea6c04eab5116734ff4cf441c4f75bb460d5dcae391950738e8f31) | FINALIZED, Accepted; revision 2 DOCUMENTED_ACTIVE |

## Reproduction and final read

Public synthetic credential key: `64f0d09e29da7bf568c0c82cb488bc54053708cafc810893eaa8875515c45168` (issuer `CredentialTrace Demo Issuer`, identifier `CT-DEMO-001`). The source configuration pins [registry.txt](https://raw.githubusercontent.com/amzar1st/CredentialTrace-Public-Credential-Status-Verifier/9e7d9349fe186351680a2e7af1ee2957f53e0619/examples/registry.txt) and [status.txt](https://raw.githubusercontent.com/amzar1st/CredentialTrace-Public-Credential-Status-Verifier/9e7d9349fe186351680a2e7af1ee2957f53e0619/examples/status.txt) at the original source commit. This is public synthetic content, expressly not a real credential.

Finalized Studio calls after the successful challenge:

- `get_current(key)` returned `config_version: 1`, `revision: 2`, `fresh: true`, `status: DOCUMENTED_ACTIVE`, `reason: TWO_OR_MORE_CONCORDANT_SOURCES`, `previous_revision: 1`, `challenge_reason: Repeat synthetic observation after quote audit fix`, `observed_at: 1797566089`, `valid_until: 1797652489`. Both facts had status ACTIVE, expiry 2030-12-31, grounded quotations and SHA-256 hashes. Freshness naturally expires after the configured 24 hours.
- `get_finding(key, 1)` returned the original revision 1 with `observed_at: 1797565807`, `valid_until: 1797652207`, `previous_revision: 0`, original quotes and no challenge reason, confirming preservation after the successful upgrade/challenge.
- The first challenge's leader selected shorter exact excerpts and consensus was undetermined. Review suggested the audit could incorrectly require an issuer name in each quote. The updated prompt limits the audit to documented facts in the excerpt, since independent full-page extraction already establishes the registrar-approved source's issuer context. A regression test is included. The second challenge succeeded; the initial failure is retained here for transparency rather than hidden.

## Tests and limits

43 automated host-side tests passed (`python -m unittest discover -s tests -q`) and Python compilation passed. These tests simulate the SDK and cover all five result paths. The live smoke test above demonstrates real web retrieval, consensus, expiration/freshness metadata, versioned record persistence and successful challenge, using synthetic public fixtures. Other status outcomes are exercised locally, not separately claimed as live network demonstrations. Results are source observations and not independent proof of issuer or credential authenticity.
