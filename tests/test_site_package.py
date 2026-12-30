import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('build_site', ROOT / 'scripts/build_site.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PackageTest(unittest.TestCase):
    def test_package_contains_only_public_files_and_preserves_brasil(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / 'site'
            module.build(output)
            files = {p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}
            self.assertEqual(len(files), 75)  # +7 por jogo: seis páginas e o CSS (Profissões, Dinossauros); +1 ícone do Mar; +1 lista v2; +1 ícone do Folclore
            self.assertFalse(any(p.startswith(('tasks/', 'docs/', 'tests/', 'scripts/', '.github/')) for p in files))
            self.assertEqual({p for p in files if p.endswith(('.png', '.py', '.jpg'))},
                             {'catalogo/v1/icons/cristal-arco-iris-v2.png', 'catalogo/v1/icons/fauna-flora-brasil-v1.png',
                              'catalogo/v1/icons/misterios-do-mar-v1.png', 'catalogo/v1/icons/encantos-do-folclore-v1.png'})
            self.assertIn('catalogo/familia/v1/jogos.json', files)
            self.assertIn('catalogo/familia/v2/jogos.json', files)
            self.assertIn('catalogo/v1/jogos.json', files)
            for relative in files:
                self.assertEqual((output / relative).read_bytes(), (ROOT / relative).read_bytes())
            self.assertIn('fauna-flora-brasil/es/privacy-policy.html', files)
            self.assertIn('cristal-arco-iris/en/terms-of-use.html', files)
            for folder in ['', 'en/', 'es/']:
                for document in ['privacy-policy.html', 'terms-of-use.html']:
                    self.assertIn(f'misterios-fundo-do-mar/{folder}{document}', files)
            self.assertIn('misterios-fundo-do-mar/assets/legal.css', files)
            for folder in ['', 'en/', 'es/']:
                for document in ['privacy-policy.html', 'terms-of-use.html']:
                    self.assertIn(f'viagem-pelo-espaco/{folder}{document}', files)
            self.assertIn('viagem-pelo-espaco/assets/legal.css', files)

            for folder in ['', 'en/', 'es/']:
                for document in ['privacy-policy.html', 'terms-of-use.html']:
                    self.assertIn(f'encantos-do-folclore/{folder}{document}', files)
            self.assertIn('encantos-do-folclore/assets/legal.css', files)
            for folder in ['', 'en/', 'es/']:
                for document in ['privacy-policy.html', 'terms-of-use.html']:
                    self.assertIn(f'sabores-do-brasil/{folder}{document}', files)
            self.assertIn('sabores-do-brasil/assets/legal.css', files)
            for folder in ['', 'en/', 'es/']:
                for document in ['privacy-policy.html', 'terms-of-use.html']:
                    self.assertIn(f'profissoes/{folder}{document}', files)
            self.assertIn('profissoes/assets/legal.css', files)
            for folder in ['', 'en/', 'es/']:
                for document in ['privacy-policy.html', 'terms-of-use.html']:
                    self.assertIn(f'dinossauros/{folder}{document}', files)
            self.assertIn('dinossauros/assets/legal.css', files)
