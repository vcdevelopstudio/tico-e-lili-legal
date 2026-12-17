"""Sabores adota os textos comerciais do Espaço (2026-12-17): a versão 0.9.0 integra a compra pelo Google Play.

O jogo não tem "Mais jogos", então a seção do catálogo e as menções a ela saem. O preço segue sem decisão registrada.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = {'pt-BR': '17 de dezembro de 2026', 'en-US': 'December 17, 2026', 'es-ES': '17 de diciembre de 2026'}
COMUM = [('Tico e Lili : Uma Viagem Pelo Espaço', 'Tico e Lili: Sabores do Brasil'), ('ticoeliliespaco', 'ticoelilisabores')]
TROCAS = {
    'pt-BR': [('14 de novembro de 2026', DATA['pt-BR']), ('jogo de exploração espacial', 'jogo sobre comidas do Brasil'),
              ('jogo infantil de exploração espacial', 'jogo infantil sobre comidas do Brasil'),
              ('A compra e a abertura de outros aplicativos ficam atrás', 'A compra fica atrás'),
              (', o registro da compra e o cache do catálogo', ' e o registro da compra'), (' do Google ou do GitHub', ' do Google'),
              ('As páginas do Espaço', 'As páginas de Sabores do Brasil'),
              ('é um fluxo separado dos downloads do catálogo pelo jogo', 'é separado do funcionamento do jogo'),
              (', o catálogo “Mais jogos”', '')],
    'en-US': [('November 14, 2026', DATA['en-US']), ('a space exploration game', 'a game about Brazilian food'),
              ('a children’s space exploration game', 'a children’s game about Brazilian food'),
              ('Purchasing and opening other apps sit behind', 'Purchasing sits behind'),
              (', the purchase record and the catalog cache', ' and the purchase record'), ('Google or GitHub records', 'Google records'),
              ('The Space pages', 'The Sabores do Brasil pages'), ('the game’s catalog downloads', 'playing the game'),
              (', the “More games” catalog', '')],
    'es-ES': [('14 de noviembre de 2026', DATA['es-ES']), ('juego de exploración espacial', 'juego sobre comidas de Brasil'),
              ('juego infantil de exploración espacial', 'juego infantil sobre comidas de Brasil'),
              ('La compra y la apertura de otras aplicaciones están detrás', 'La compra está detrás'),
              (', el registro de la compra y la caché del catálogo', ' y el registro de la compra'), ('registros de Google o GitHub', 'registros de Google'),
              ('Las páginas del Espacio', 'Las páginas de Sabores do Brasil'),
              ('es un flujo separado de las descargas del catálogo por el juego', 'es independiente del funcionamiento del juego'),
              (', el catálogo “Más juegos”', '')],
}
PRECO = {
    'pt-BR': 'O preço localizado fornecido pelo Google Play aparece na oferta do aplicativo antes da confirmação; use esse valor para decidir a compra. Pagamentos e eventuais reembolsos seguem as condições da loja e os direitos obrigatórios previstos na legislação aplicável. Em caso de dúvida ou diferença de preço, consulte a oferta e o suporte antes de confirmar.',
    'en-US': 'The localized price provided by Google Play appears in the in-app offer before confirmation; use that amount to decide on a purchase. Payments and any refunds follow store terms and mandatory rights under applicable law. If a price is unclear or differs, consult the offer and support before confirming.',
    'es-ES': 'El precio localizado proporcionado por Google Play aparece en la oferta de la aplicación antes de confirmar; utilice ese importe para decidir la compra. Los pagos y eventuales reembolsos siguen las condiciones de la tienda y los derechos obligatorios de la legislación aplicable. Ante dudas o diferencias de precio, consulte la oferta y la atención antes de confirmar.',
}

for tipo in ('privacy_policy', 'terms_of_use'):
    dados = json.loads((ROOT / f'data/espaco_{tipo}.json').read_text(encoding='utf-8'))
    for lang in dados:
        texto = json.dumps(dados[lang], ensure_ascii=False)
        for antigo, novo in COMUM + TROCAS[lang]:
            texto = texto.replace(antigo, novo)
        doc = json.loads(texto)
        doc['sections'] = [s for s in doc['sections'] if s['id'] != 'catalog']
        for n, s in enumerate(doc['sections'], 1):
            s['title'] = re.sub(r'^\d+\.', f'{n}.', s['title'])
            if s['id'] == 'price':
                s['body'] = PRECO[lang]
        dados[lang] = doc
    (ROOT / f'data/sabores_{tipo}.json').write_text(json.dumps(dados, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
