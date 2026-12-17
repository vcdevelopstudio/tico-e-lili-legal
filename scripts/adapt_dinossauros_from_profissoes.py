"""One-off adaptation (2026-12-16): Dinossauros adopts the family commercial texts.

The guardian asked for pages very similar to the other games, with a one-time purchase of
R$2.99 in Brazil and about US$1 elsewhere. The price section comes from Espaço, which has the
same policy. The game will read the family catalog v2 (7 days).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPDATED = {'pt-BR': ('Atualizada em 16 de dezembro de 2026', 'Atualizados em 16 de dezembro de 2026'),
           'en-US': ('Updated on December 16, 2026', 'Updated on December 16, 2026'),
           'es-ES': ('Actualizada el 16 de diciembre de 2026', 'Actualizados el 16 de diciembre de 2026')}
SWAPS = [('com.engvcdevelop.ticoelili.profissoes', 'com.vcdevelopstudio.ticoelilidinossauros'),
         ('Tico e Lili: Profissões', 'Tico e Lili: Dinossauros'),
         ('sobre as profissões da cidade', 'sobre dinossauros'),
         ('about the jobs people do in town', 'about dinosaurs'),
         ('sobre las profesiones de la ciudad', 'sobre dinosaurios'),
         ('As páginas de Profissões', 'As páginas de Dinossauros'),
         ('The Profissões pages', 'The Dinossauros pages'),
         ('Las páginas de Profissões', 'Las páginas de Dinossauros'),
         ('catalogo/familia/v1/jogos.json', 'catalogo/familia/v2/jogos.json'),
         ('por no máximo 24 horas', 'por no máximo 7 dias'),
         ('for at most 24 hours', 'for at most 7 days'),
         ('como máximo 24 horas', 'como máximo 7 días')]


def build(kind):
    docs = json.loads((ROOT / f'data/profissoes_{kind}.json').read_text(encoding='utf-8'))
    espaco = json.loads((ROOT / f'data/espaco_{kind}.json').read_text(encoding='utf-8'))
    for lang, doc in docs.items():
        doc['updated'] = UPDATED[lang][0 if kind == 'privacy_policy' else 1]
        for section in doc['sections']:
            if section['id'] == 'price':
                section.update(next(s for s in espaco[lang]['sections'] if s['id'] == 'price'))
            for old, new in SWAPS:
                section['body'] = section['body'].replace(old, new)
    (ROOT / f'data/dinossauros_{kind}.json').write_text(
        json.dumps(docs, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    build('privacy_policy')
    build('terms_of_use')
