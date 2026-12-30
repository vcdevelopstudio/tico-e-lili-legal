"""Family feed (FAM-28): one stable list read by every app that trusts the publisher prefix.

Launching a family game means adding it here once its Play page is public; no app update.
Mar still reads its own strict feed (closed package list) until it adopts FAM-28.
"""
import hashlib
import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
FEED = ROOT / 'catalogo/familia/v1/jogos.json'
PREFIX = 'https://vcdevelopstudio.github.io/tico-e-lili-legal/'
BRASIL = 'com.engvcdevelop.ticoelilibrasil'
CRISTAL = 'com.engvcdevelop.ticoelili.cristalarcoiris'
MAR = 'com.engvcdevelop.ticoelilimar'
FOLCLORE = 'com.engvcdevelop.ticoelili.folclore'


def refresh_module():
    spec = importlib.util.spec_from_file_location('refresh_catalog', ROOT / 'scripts/refresh_catalog.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FamiliaCatalogTest(unittest.TestCase):
    def feed(self):
        raw = FEED.read_bytes()
        self.assertLessEqual(len(raw), 65536)
        return json.loads(raw)

    def test_offers_cristal_brasil_mar_and_folclore_in_production_with_purchase_disclosure(self):
        feed = self.feed()
        self.assertEqual(feed['schema_version'], 1)
        self.assertIs(type(feed['revision']), int)
        self.assertEqual([g['package_id'] for g in feed['games']], [CRISTAL, BRASIL, MAR, FOLCLORE])
        for game in feed['games']:
            self.assertIs(game['enabled'], True)
            self.assertEqual(game['release_state'], 'production')
            self.assertIs(game['has_in_app_purchases'], True)
            self.assertEqual(set(game['listing']), {'pt-BR', 'en-US', 'es-ES'})
            for copy in game['listing'].values():
                self.assertTrue(0 < len(copy['title']) <= 80)
                self.assertTrue(0 < len(copy['description']) <= 180)
            self.assertTrue(game['icon_url'].startswith(PREFIX + 'catalogo/v1/icons/'))
            icon = (ROOT / game['icon_url'].removeprefix(PREFIX)).read_bytes()
            self.assertLessEqual(len(icon), 524288)
            self.assertEqual(hashlib.sha256(icon).hexdigest(), game['icon_sha256'])

    def test_cards_are_short_do_not_repeat_the_title_and_keep_the_purchase_rule(self):
        # Pedido do responsável (12/11): a frase do cartão estava grande e repetia o nome.
        # Pedido de 30/12: um molde único, uma frase do que a criança faz e sempre a mesma frase de preço.
        price = {'pt-BR': 'Fases 1 a 3 grátis. Compra única libera as fases 4 a 10.', 'en-US': 'Stages 1–3 free. One-time purchase unlocks stages 4–10.', 'es-ES': 'Fases 1 a 3 gratis. Una compra única desbloquea las fases 4 a 10.'}
        for language, sentence in price.items():
            actions = []
            for game in self.feed()['games']:
                copy = game['listing'][language]
                self.assertNotIn(copy['title'], copy['description'])
                self.assertNotRegex(copy['description'], 'Tico (e|and|y) Lili')
                self.assertLessEqual(len(copy['description']), 110)
                self.assertTrue(copy['description'].endswith('. ' + sentence))
                action = copy['description'].removesuffix(' ' + sentence)
                self.assertEqual(action.count('.'), 1, action)
                self.assertLessEqual(len(action), 60)
                actions.append(len(action))
            self.assertLessEqual(max(actions) - min(actions), 10, language)

    def test_offers_match_mar_identity_and_brasil_legal_page(self):
        feed = self.feed()
        mar = json.loads((ROOT / 'catalogo/mar/v1/jogos.json').read_bytes())
        same = lambda game: {k: v for k, v in game.items() if k != 'listing'}
        self.assertEqual(same(feed['games'][0]), same(mar['games'][0]))
        names = [{k: v['title'] for k, v in game['listing'].items()} for game in feed['games']]
        self.assertEqual(names, [
            {'pt-BR': 'Tico e Lili: Cristal Arco-Íris', 'en-US': 'Tico and Lili: Rainbow Crystal', 'es-ES': 'Tico y Lili: Cristal Arcoíris'},
            {'pt-BR': 'Tico e Lili: Animais do Brasil', 'en-US': 'Tico and Lili: Brazil Animals', 'es-ES': 'Tico y Lili: Fauna de Brasil'},
            {'pt-BR': 'Tico e Lili: Animais do Mar', 'en-US': 'Tico and Lili: Ocean Animals', 'es-ES': 'Tico y Lili: Animales del Mar'},
            {'pt-BR': 'Tico e Lili: Folclore', 'en-US': 'Tico and Lili: Folklore', 'es-ES': 'Tico y Lili: Folclore'}])
        policy = (ROOT / 'fauna-flora-brasil/privacy-policy.html').read_text(encoding='utf-8')
        self.assertIn('As fases 1 a 3 são gratuitas', policy)
        self.assertIn('fases 4 a 10', policy)

    def test_strict_clients_accept_every_item(self):
        # Brasil and Mar drop the whole list when one item is invalid.
        for version in ('v1', 'v2'):
            feed = json.loads((ROOT / f'catalogo/familia/{version}/jogos.json').read_bytes())
            self.assertEqual(set(feed), {'schema_version', 'revision', 'valid_until', 'games'})
            for key in ('id', 'package_id'):
                values = [game[key] for game in feed['games']]
                self.assertEqual(len(values), len(set(values)))
            for game in feed['games']:
                self.assertEqual(set(game), {'id', 'package_id', 'enabled', 'release_state', 'listing',
                                             'icon_url', 'icon_sha256', 'has_in_app_purchases'})
                self.assertRegex(game['id'], r'^[a-zA-Z0-9_-]{1,40}$')
                self.assertRegex(game['icon_sha256'], r'^[a-f0-9]{64}$')
                for copy in game['listing'].values():
                    self.assertEqual(set(copy), {'title', 'description'})
                    self.assertNotRegex(copy['title'] + copy['description'], r'[\[\]<>\x00-\x1f]')

    def test_every_offer_is_a_public_family_package(self):
        for game in self.feed()['games']:
            self.assertTrue(game['package_id'].startswith('com.engvcdevelop.'))
            self.assertFalse(game['package_id'].endswith(('.hml', '.prototype')))
        self.assertFalse((ROOT / 'catalogo/folclore').exists(), 'one family list, never one per game')

    def test_mar_feed_still_offers_only_cristal(self):
        mar = json.loads((ROOT / 'catalogo/mar/v1/jogos.json').read_bytes())
        self.assertEqual([g['package_id'] for g in mar['games']], [CRISTAL])

    def test_refresh_uses_the_family_public_url_and_keeps_offers(self):
        module = refresh_module()
        self.assertEqual(module.public_url('catalogo/familia/v1/jogos.json'),
                         PREFIX + 'catalogo/familia/v1/jogos.json')
        self.assertEqual(module.public_url('catalogo/mar/v1/jogos.json'), PREFIX + 'catalogo/mar/v1/jogos.json')
        with self.assertRaises(ValueError):
            module.public_url('catalogo/desconhecido/jogos.json')
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / 'jogos.json'
            target.write_bytes(FEED.read_bytes())
            now = datetime(2026, 11, 12, 12, tzinfo=timezone.utc)
            result = module.refresh(target, now=now, previous_revision=2_000_000_000)
            self.assertEqual(result['revision'], 2_000_000_001)
            self.assertEqual(result['valid_until'], '2026-11-13T11:00:00Z')
            self.assertEqual(result['games'], self.feed()['games'])

    def test_workflow_renews_both_feeds_with_separate_bootstrap(self):
        workflow = (ROOT / '.github/workflows/deploy-pages.yml').read_text(encoding='utf-8')
        self.assertIn('scripts/refresh_catalog.py catalogo/familia/v1/jogos.json', workflow)
        self.assertIn('bootstrap_familia_catalog', workflow)
        self.assertIn('bootstrap_mar_catalog', workflow)

    def test_family_bootstrap_only_accepts_404_when_explicit(self):
        module = refresh_module()
        from urllib.error import HTTPError
        error = HTTPError(PREFIX + 'catalogo/familia/v1/jogos.json', 404, 'Not Found', {}, None)
        with patch.object(module, 'urlopen', side_effect=error):
            self.assertEqual(module.published_revision(PREFIX + 'catalogo/familia/v1/jogos.json', allow_bootstrap=True), 0)
            with self.assertRaises(HTTPError):
                module.published_revision(PREFIX + 'catalogo/familia/v1/jogos.json')


if __name__ == '__main__':
    unittest.main()
