# Folclore no Mais jogos: passo a passo de 1º de janeiro de 2027

Branch local `feat/folclore-mais-jogos`. **Não entra na main antes da hora:** todo deploy,
inclusive o agendado, publica o que está na main.

## Antes de publicar
1. A página pública abre sem login (hoje, 30/12, responde 404):
   `curl -s -o /dev/null -w "%{http_code}" "https://play.google.com/store/apps/details?id=com.engvcdevelop.ticoelili.folclore&hl=pt_BR"`
   Precisa responder `200` e mostrar o botão de instalar também no celular.
2. Nome e ícone da página iguais aos da lista: "Tico e Lili: Folclore", "Tico and Lili: Folklore",
   "Tico y Lili: Folclore". Se a loja mostrar outro nome, ajustar a lista primeiro.
3. Atualizar a branch sobre a `origin/main` e rodar `python3 -m unittest discover -s tests`.
4. OK do responsável no chat, nesse dia. O OK de 30/12 foi só para preparar.

## Publicar
5. Push da branch, PR e merge na `main` (conta vcdevelopstudio). O deploy roda sozinho.

## Conferir
6. v1 e v2 no ar com 4 jogos, `valid_until` no futuro, e o ícone abrindo:
   `catalogo/v1/icons/encantos-do-folclore-v1.png`, com o mesmo SHA-256 da lista.
7. No celular, com internet: abrir o Mais jogos do Cristal, do Brasil e do Mar e tocar em Atualizar.
   O Folclore é o último cartão; é preciso rolar. O botão abre a página certa depois do bloqueio parental.
8. No Folclore instalado: aparecem Cristal, Brasil e Mar, e ele mesmo não.

## Desfazer
9. Reverter o merge por PR (`git revert <commit>`) e deixar o deploy rodar. A revisão da lista usa a
   hora do deploy e sempre sobe, então os apps aceitam a volta. Quem abriu a lista antes continua
   vendo o Folclore até abrir o Mais jogos de novo com internet.
   Mais rápido: `"enabled": false` na entrada do Folclore em v1 e v2, também por PR.
   Se a lista inteira sumir em um app, desfazer logo: no Brasil e no Mar, um item inválido derruba a lista toda.
