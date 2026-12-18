"""Host-side unit tests, including independent validator replay with mocked GenVM.

No test here implies a successful deployment or live validator execution.
"""
import importlib.util
import json
import sys
import types
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch


class TreeMap(dict):
    @classmethod
    def __class_getitem__(cls, _):
        return cls


class Contract:
    def __new__(cls, *args, **kwargs):
        instance = super().__new__(cls)
        for k, v in cls.__annotations__.items():
            if v is TreeMap:
                setattr(instance, k, TreeMap())
        return instance


class Return:
    def __init__(self, calldata):
        self.calldata = calldata


def run_nondet(leader, validator):
    result = leader()
    if not validator(Return(result)):
        raise RuntimeError('Consensus rejected')
    return result


gl = types.SimpleNamespace(
    Contract=Contract, public=types.SimpleNamespace(write=lambda f: f, view=lambda f: f),
    message=types.SimpleNamespace(sender_address='registrar'),
    nondet=types.SimpleNamespace(web=types.SimpleNamespace(render=lambda url: ''), exec_prompt=lambda *a, **k: {}),
    vm=types.SimpleNamespace(Return=Return, run_nondet_unsafe=run_nondet),
)
module = types.ModuleType('genlayer')
module.gl = gl
module.TreeMap = TreeMap
module.u32 = int
module.Address = str
sys.modules['genlayer'] = module
spec = importlib.util.spec_from_file_location('credential_trace', Path(__file__).parents[1] / 'contracts/credential_trace.py')
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)
URLS = ['https://issuer.example.org/credential', 'https://issuer.example.org/notice']
NOW = int(datetime(2026, 12, 18, 12, tzinfo=timezone.utc).timestamp())
IDENT = 'DEMO-001'


def fact(status='ACTIVE', expiry='2027-12-31', url=URLS[0], quote=None):
    return {'url': url, 'status': status, 'expiry': expiry, 'quote': quote or f'DEMO-001 {status} {expiry}', 'reason': 'GROUNDED'}


def pair(status='ACTIVE', expiry='2027-12-31'):
    return [fact(status, expiry, url) for url in URLS]


class Rules(unittest.TestCase):
    def test_active_quorum(self):
        self.assertEqual(ct._outcome(pair(), '2026-12-18')[0], 'DOCUMENTED_ACTIVE')

    def test_date_end_inclusive(self):
        self.assertEqual(ct._outcome(pair(expiry='2026-12-18'), '2026-12-18')[0], 'DOCUMENTED_ACTIVE')

    def test_past_date_overrides_active(self):
        self.assertEqual(ct._outcome(pair(expiry='2026-12-17'), '2026-12-18')[0], 'DOCUMENTED_EXPIRED')

    def test_explicit_expired(self):
        self.assertEqual(ct._outcome(pair('EXPIRED', ''), '2026-12-18')[0], 'DOCUMENTED_EXPIRED')

    def test_revoked_overrides_date(self):
        self.assertEqual(ct._outcome(pair('REVOKED', '2025-01-01'), '2026-12-18')[0], 'DOCUMENTED_REVOKED')

    def test_conflict_status(self):
        self.assertEqual(ct._outcome([fact(), fact('REVOKED', url=URLS[1])], '2026-12-18')[0], 'SOURCE_CONFLICT')

    def test_conflict_dates(self):
        self.assertEqual(ct._outcome([fact(), fact(expiry='2027-12-30', url=URLS[1])], '2026-12-18')[0], 'SOURCE_CONFLICT')

    def test_conflict_even_without_quorum(self):
        self.assertEqual(ct._outcome([fact(), fact('REVOKED'), ct._unknown('https://a.org', 'FETCH_FAILED')], '2026-12-18')[0], 'SOURCE_CONFLICT')

    def test_future_explicit_expiry_conflict(self):
        self.assertEqual(ct._outcome(pair('EXPIRED'), '2026-12-18')[0], 'SOURCE_CONFLICT')

    def test_suspended_not_active(self):
        self.assertEqual(ct._outcome(pair('SUSPENDED'), '2026-12-18'), ('INSUFFICIENT_EVIDENCE', 'SUSPENSION_DOCUMENTED_NOT_ACTIVE'))

    def test_one_source_not_enough(self):
        self.assertEqual(ct._outcome([fact(), ct._unknown(URLS[1], 'FETCH_FAILED')], '2026-12-18')[0], 'INSUFFICIENT_EVIDENCE')

    def test_two_unknown(self):
        self.assertEqual(ct._outcome([ct._unknown(u, 'NO_EXPLICIT_STATUS') for u in URLS], '2026-12-18')[0], 'INSUFFICIENT_EVIDENCE')

    def test_date_only_past(self):
        self.assertEqual(ct._outcome(pair('UNKNOWN', '2025-01-01'), '2026-12-18')[0], 'DOCUMENTED_EXPIRED')

    def test_date_only_future_not_active(self):
        self.assertEqual(ct._outcome(pair('UNKNOWN'), '2026-12-18')[0], 'INSUFFICIENT_EVIDENCE')

    def test_identifier_boundaries(self):
        self.assertTrue(ct._contains_id('Certificate (DEMO-001)', IDENT))
        for text in ['DEMO-0010', 'XDEMO-001', 'demo-001', 'DEMO-001/2']:
            self.assertFalse(ct._contains_id(text, IDENT))

    def test_invalid_calendar_date(self):
        self.assertFalse(ct._valid_date('2026-02-29'))
        self.assertTrue(ct._valid_date('2028-02-29'))
        self.assertFalse(ct._valid_date('2026-1-01'))

    def test_quote_fabrication(self):
        raw = {'status': 'ACTIVE', 'expiry': '', 'quote': 'DEMO-001 Active'}
        self.assertEqual(ct._normalize_fact(raw, 'DEMO-001 revoked', IDENT, URLS[0])['reason'], 'UNSUPPORTED_QUOTE')

    def test_quote_other_identifier(self):
        raw = {'status': 'ACTIVE', 'expiry': '', 'quote': 'DEMO-0010 Active'}
        self.assertEqual(ct._normalize_fact(raw, raw['quote'], IDENT, URLS[0])['reason'], 'UNSUPPORTED_QUOTE')

    def test_missing_expiry_quote(self):
        raw = {'status': 'ACTIVE', 'expiry': '2027-01-01', 'quote': 'DEMO-001 Active'}
        self.assertEqual(ct._normalize_fact(raw, raw['quote'], IDENT, URLS[0])['reason'], 'UNSUPPORTED_DATE')

    def test_duplicate_source_normalization(self):
        with self.assertRaises(ValueError):
            ct._sources(['https://EXAMPLE.org/', 'https://example.org'])

    def test_unsafe_urls(self):
        for url in ['http://example.org', 'https://127.0.0.1', 'https://user@example.org', 'https://a.local', 'https://example.org:80', 'https://example.org/#x']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                ct._sources([url, URLS[1]])

    def test_source_limits(self):
        for urls in [[], [URLS[0]], ['https://example.org/' + str(i) for i in range(5)]]:
            with self.assertRaises(ValueError):
                ct._sources(urls)


class State(unittest.TestCase):
    def setUp(self):
        gl.message.sender_address = 'registrar'
        self.contract = ct.CredentialTrace()
        self.key = self.contract.register('Demo Issuer', IDENT, URLS, 86400)

    def observe(self, revision=0, when=NOW, evidence=None, version=1, challenge=None):
        with patch.object(ct, '_now', return_value=when), patch.object(ct, '_observe', return_value=evidence or pair()):
            method = self.contract.verify if challenge is None else self.contract.challenge
            args = [self.key, version, revision] + ([] if challenge is None else [challenge])
            return json.loads(method(*args))

    def test_registrar_and_initial_state(self):
        self.assertEqual(self.contract.get_registrar(), 'registrar')
        self.assertFalse(json.loads(self.contract.get_current(self.key))['fresh'])

    def test_unauthorized_registration_and_update(self):
        gl.message.sender_address = 'visitor'
        with self.assertRaises(ValueError):
            self.contract.register('Demo', 'ID2', URLS, 600)
        with self.assertRaises(ValueError):
            self.contract.update_sources(self.key, 1, URLS, 600)

    def test_duplicate_registration(self):
        with self.assertRaises(ValueError):
            self.contract.register('Demo Issuer', IDENT, URLS, 600)

    def test_bad_ttl(self):
        for ttl in [59, 604801]:
            with self.assertRaises(ValueError):
                self.contract.register('Demo', 'ID2', URLS, ttl)

    def test_public_verify_and_hash(self):
        gl.message.sender_address = 'visitor'
        result = self.observe()
        self.assertEqual(result['status'], 'DOCUMENTED_ACTIVE')
        self.assertEqual(result['requested_by'], 'visitor')
        self.assertEqual(result['facts'][0]['quote_sha256'], ct._digest(result['facts'][0]['quote']))

    def test_history_and_challenge(self):
        first = self.observe()
        second = self.observe(1, NOW + 61, pair('REVOKED'), challenge='Issuer updated registry')
        self.assertEqual(second['previous_revision'], 1)
        self.assertEqual(second['challenge_reason'], 'Issuer updated registry')
        self.assertEqual(second['status'], 'DOCUMENTED_REVOKED')
        self.assertEqual(json.loads(self.contract.get_finding(self.key, 1)), first)

    def test_challenge_missing_revision(self):
        with self.assertRaises(ValueError):
            self.observe(challenge='Challenge')

    def test_blank_challenge(self):
        with self.assertRaises(ValueError):
            self.contract.challenge(self.key, 1, 0, ' ')

    def test_stale_revision(self):
        self.observe()
        with self.assertRaises(ValueError):
            self.observe(0, NOW + 100)

    def test_cooldown(self):
        self.observe()
        with self.assertRaises(ValueError):
            self.observe(1, NOW + 59)

    def test_ttl_freshness_boundary(self):
        record = self.observe()
        for when, expected in [(record['valid_until'] - 1, True), (record['valid_until'], False)]:
            with patch.object(ct, '_now', return_value=when):
                self.assertEqual(json.loads(self.contract.get_current(self.key))['fresh'], expected)

    def test_active_clamped_to_expiry(self):
        record = self.observe(evidence=pair(expiry='2026-12-18'))
        self.assertEqual(record['valid_until'], NOW + 12 * 3600)

    def test_config_change_invalidates_current(self):
        self.observe()
        self.contract.update_sources(self.key, 1, URLS, 600)
        self.assertFalse(json.loads(self.contract.get_current(self.key))['fresh'])
        self.assertEqual(json.loads(self.contract.get_config_version(self.key, 1))['ttl_seconds'], 86400)
        self.assertEqual(self.observe(1, version=2)['config_version'], 2)

    def test_config_compare_and_swap(self):
        self.contract.update_sources(self.key, 1, URLS, 600)
        with self.assertRaises(ValueError):
            self.contract.update_sources(self.key, 1, URLS, 600)
        with self.assertRaises(ValueError):
            self.observe()

    def test_consensus_failure_no_published_result(self):
        with patch.object(ct, '_observe', side_effect=RuntimeError('Rejected')):
            with self.assertRaises(RuntimeError):
                self.contract.verify(self.key, 1, 0)
        self.assertEqual(self.contract.get_finding(self.key, 1), '')


class Consensus(unittest.TestCase):
    def test_independent_fetch_and_quote_audit(self):
        with patch.object(gl.nondet.web, 'render', return_value='DEMO-001 ACTIVE 2027-12-31') as render, patch.object(gl.nondet, 'exec_prompt', side_effect=[fact(), fact(), fact(), fact(), {'supported': True}, {'supported': True}]) as prompt:
            result = ct._observe('Demo Issuer', IDENT, URLS)
        self.assertEqual(result, pair())
        self.assertEqual(render.call_count, 4)
        self.assertEqual(prompt.call_count, 6)

    def test_short_quote_does_not_require_issuer_repeated(self):
        page = 'Demo Issuer | DEMO-001 ACTIVE 2027-12-31'
        def extract_or_audit(prompt, **kwargs):
            if 'Audit only' in prompt:
                self.assertIn('need NOT repeat the issuer name', prompt)
                return {'supported': True}
            return fact(quote='DEMO-001 ACTIVE 2027-12-31')
        with patch.object(gl.nondet.web, 'render', return_value=page), patch.object(gl.nondet, 'exec_prompt', side_effect=extract_or_audit):
            result = ct._observe('Demo Issuer', IDENT, URLS)
        self.assertEqual(result, pair())

    def test_consensus_rejects_status_disagreement(self):
        with patch.object(gl.nondet.web, 'render', return_value='DEMO-001 ACTIVE 2027-12-31 DEMO-001 REVOKED 2027-12-31'), patch.object(gl.nondet, 'exec_prompt', side_effect=[fact(), fact(), fact('REVOKED'), fact()]):
            with self.assertRaises(RuntimeError):
                ct._observe('Demo Issuer', IDENT, URLS)

    def test_consensus_rejects_failed_quote_audit(self):
        with patch.object(gl.nondet.web, 'render', return_value='DEMO-001 ACTIVE 2027-12-31'), patch.object(gl.nondet, 'exec_prompt', side_effect=[fact(), fact(), fact(), fact(), {'supported': False}]):
            with self.assertRaises(RuntimeError):
                ct._observe('Demo Issuer', IDENT, URLS)

    def test_missing_identifier(self):
        with patch.object(gl.nondet.web, 'render', return_value='DEMO-0010 ACTIVE 2027-12-31'), patch.object(gl.nondet, 'exec_prompt') as llm:
            result = ct._observe('Demo Issuer', IDENT, URLS)
        self.assertTrue(all(f['reason'] == 'IDENTIFIER_NOT_FOUND' for f in result))
        llm.assert_not_called()

    def test_fetch_failure(self):
        with patch.object(gl.nondet.web, 'render', side_effect=RuntimeError('down')):
            result = ct._observe('Demo Issuer', IDENT, URLS)
        self.assertTrue(all(f['reason'] == 'FETCH_FAILED' for f in result))


if __name__ == '__main__':
    unittest.main()
