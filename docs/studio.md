# Studionet deployment and smoke test

1. Open [GenLayer Studio](https://studio.genlayer.com/), use the built-in Studio test account and built-in faucet if needed. No external wallet is necessary. Confirm Studionet chain ID 61999 (not production).
2. Create a contract and paste the entire contents of `contracts/credential_trace.py` including the dependency comment. Deploy with no constructor args; the account that deploys is the registrar.
3. Wait for successful finalized deployment, copy the contract address, and use the Studio explorer ([explorer-studio.genlayer.com](https://explorer-studio.genlayer.com/)) to verify deployment. Record the transaction, contract address, chain ID, source commit and result here only once verified.
4. Read `get_registrar()` and compare to your built-in account.
5. Register the synthetic example: issuer `CredentialTrace Demo Issuer`, identifier `CT-DEMO-001`, TTL `86400`, source list containing the two `examples/registry.txt` and `examples/status.txt` raw public GitHub URLs at the same exact source commit. These are **synthetic fixtures**, not real issuer records. Replace `COMMIT` below with a verified immutable commit SHA:

```json
["https://raw.githubusercontent.com/amzar1st/CredentialTrace-Public-Credential-Status-Verifier/COMMIT/examples/registry.txt","https://raw.githubusercontent.com/amzar1st/CredentialTrace-Public-Credential-Status-Verifier/COMMIT/examples/status.txt"]
```

The expected credential key is computed by `python -c 'import hashlib,json; print(hashlib.sha256(json.dumps(["CredentialTrace Demo Issuer","CT-DEMO-001"],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest())'`.

6. Invoke `verify(key, 1, 0)`. Wait for finalization and read `get_current(key)`. Expected `DOCUMENTED_ACTIVE` and `fresh: true` while dates remain valid and both pages can be fetched. If a source cannot be fetched, the conservative result may be insufficient or the transaction may be rejected by consensus.
7. After 60 seconds, `challenge(key, 1, 1, "Repeat synthetic observation")`; check revision 2 and the immutable revision 1 record. Try stale revision 1 and expect rejection. Update sources/version and verify old result is no longer fresh.

## Deployment evidence

A real Studionet deployment was finalized on December 18, 2026. See [verified deployment evidence](deployment-evidence.md) for the public contract address, immutable source commits, transaction links, initial consensus rejection, successful code upgrade and finalized challenge/read results.
