"""Family feed v2: same offers as v1, valid for up to 7 days (apps with max_ttl 604800).

v1 and Mar keep 23 h: installed app versions refuse valid_until beyond now + 86400.
The daily watch fails when 2 days or less remain, so GitHub emails the failure on
days 5 and 6 without renewal, before the feed expires.
"""
import importlib.util
import io
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
V1 = 'catalogo/familia/v1/jogos.json'
V2 = 'catalogo/familia/v2/jogos.json'
MAR = 'catalogo/mar/v1/jogos.json'
PREFIX = 'https://vcdevelopstudio.github.io/tico-e-lili-legal/'
NOW = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f'scripts/{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def expiry(document):
    return datetime.strptime(document['valid_until'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


class FakeResponse(io.BytesIO):
    def __init__(self, content, url):
        super().__init__(content)
        self.url = url

    def geturl(self):
        return self.url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class ValidityPerFeedTest(unittest.TestCase):
    def test_v2_seed_has_the_same_offers_as_v1(self):
        v1 = json.loads((ROOT / V1).read_text(encoding='utf-8'))
        v2 = json.loads((ROOT / V2).read_text(encoding='utf-8'))
        self.assertEqual(v2['schema_version'], v1['schema_version'])
        self.assertEqual(v2['games'], v1['games'])

    def test_each_renewed_feed_has_its_own_validity(self):
        module = load('refresh_catalog')
        self.assertEqual(module.validity_for(MAR), timedelta(hours=23))
        self.assertEqual(module.validity_for(V1), timedelta(hours=23))
        self.assertEqual(module.validity_for(V2), timedelta(days=7) - timedelta(hours=1))
        self.assertEqual(module.public_url(V2), PREFIX + V2)
        with self.assertRaises(ValueError):
            module.validity_for('catalogo/desconhecido/jogos.json')

    def test_old_feeds_never_exceed_what_installed_apps_accept(self):
        module = load('refresh_catalog')
        for path, max_ttl in ((MAR, 86400), (V1, 86400), (V2, 604800)):
            self.assertLess(module.validity_for(path).total_seconds(), max_ttl, path)

    def test_refresh_of_v2_lasts_seven_days_minus_the_clock_margin(self):
        module = load('refresh_catalog')
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / 'jogos.json'
            target.write_bytes((ROOT / V2).read_bytes())
            result = module.refresh(target, now=NOW, previous_revision=2_000_000_000,
                                    validity=module.validity_for(V2))
            self.assertEqual(result['valid_until'], '2026-12-09T11:00:00Z')
            self.assertEqual(result['revision'], 2_000_000_001)
            self.assertEqual(result['games'], json.loads((ROOT / V1).read_bytes())['games'])

    def test_refresh_without_validity_keeps_23_hours(self):
        module = load('refresh_catalog')
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / 'jogos.json'
            target.write_bytes((ROOT / V1).read_bytes())
            result = module.refresh(target, now=NOW)
            self.assertEqual(expiry(result) - NOW, timedelta(hours=23))

    def test_refresh_rejects_validity_outside_one_hour_to_seven_days(self):
        module = load('refresh_catalog')
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / 'jogos.json'
            content = (ROOT / V2).read_bytes()
            target.write_bytes(content)
            for validity in (timedelta(days=7), timedelta(0)):
                with self.assertRaises(ValueError):
                    module.refresh(target, now=NOW, validity=validity)
            self.assertEqual(target.read_bytes(), content)


class DeployWorkflowTest(unittest.TestCase):
    def test_every_run_renews_v2_with_v1_and_keeps_the_cron(self):
        workflow = (ROOT / '.github/workflows/deploy-pages.yml').read_text(encoding='utf-8')
        self.assertIn("- cron: '17 */6 * * *'", workflow)
        self.assertIn('scripts/refresh_catalog.py catalogo/familia/v1/jogos.json', workflow)
        self.assertIn('scripts/refresh_catalog.py catalogo/familia/v2/jogos.json', workflow)
        self.assertIn('bootstrap_familia_v2_catalog', workflow)
        self.assertNotIn("BOOTSTRAP_FAMILIA_V2_CATALOG: 'true'", workflow)
        self.assertLess(workflow.index('catalogo/familia/v2/jogos.json'), workflow.index('Test site'))

    def test_v2_is_in_the_public_package(self):
        self.assertIn(ROOT / V2, load('build_site').public_files())


class CatalogWatchTest(unittest.TestCase):
    def setUp(self):
        self.watch = load('watch_catalog')

    def check(self, remaining):
        document = {'valid_until': (NOW + remaining).strftime('%Y-%m-%dT%H:%M:%SZ')}
        return self.watch.check(document, now=NOW)

    def test_passes_while_more_than_two_days_remain(self):
        self.assertEqual(self.check(timedelta(days=6, hours=23)), timedelta(days=6, hours=23))
        self.assertEqual(self.check(timedelta(days=2, seconds=1)), timedelta(days=2, seconds=1))

    def test_fails_with_two_days_or_less(self):
        for remaining in (timedelta(days=2), timedelta(hours=1), timedelta(hours=-3)):
            with self.assertRaises(self.watch.CatalogExpiring):
                self.check(remaining)

    def test_without_renewal_it_fails_on_days_5_and_6_after_the_last_refresh(self):
        refresh = load('refresh_catalog')
        watch = load('watch_catalog')
        valid_until = NOW + refresh.validity_for(V2)
        document = {'valid_until': valid_until.strftime('%Y-%m-%dT%H:%M:%SZ')}
        outcomes = {}
        for day in range(1, 7):
            try:
                watch.check(document, now=NOW + timedelta(days=day))
                outcomes[day] = 'ok'
            except watch.CatalogExpiring:
                outcomes[day] = 'falha'
        self.assertEqual(outcomes, {1: 'ok', 2: 'ok', 3: 'ok', 4: 'ok', 5: 'falha', 6: 'falha'})

    def test_downloads_the_published_v2(self):
        module = load('watch_catalog')
        self.assertEqual(module.URL, PREFIX + V2)
        body = json.dumps({'valid_until': '2026-12-09T11:00:00Z'}).encode('utf-8')
        with patch.object(module, 'urlopen', return_value=FakeResponse(body, module.URL)) as opened:
            self.assertEqual(module.fetch(), {'valid_until': '2026-12-09T11:00:00Z'})
        self.assertTrue(opened.call_args.args[0].full_url.startswith(module.URL + '?'))

    def test_missing_or_redirected_feed_fails(self):
        module = load('watch_catalog')
        error = HTTPError(module.URL, 404, 'Not Found', {}, None)
        with patch.object(module, 'urlopen', side_effect=error):
            with self.assertRaises(HTTPError):
                module.fetch()
        with patch.object(module, 'urlopen', return_value=FakeResponse(b'{}', PREFIX)):
            with self.assertRaises(ValueError):
                module.fetch()

    def test_workflow_runs_daily_and_on_demand(self):
        workflow = (ROOT / '.github/workflows/catalog-watch.yml').read_text(encoding='utf-8')
        self.assertIn('schedule:', workflow)
        self.assertRegex(workflow, r"- cron: '\d+ \d+ \* \* \*'")
        self.assertIn('workflow_dispatch:', workflow)
        self.assertIn('python3 scripts/watch_catalog.py', workflow)
        self.assertIn('contents: read', workflow)


if __name__ == '__main__':
    unittest.main()
