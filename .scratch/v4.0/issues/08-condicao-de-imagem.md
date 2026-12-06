# 08: Condição de imagem

**What to build:** a condição de imagem compara uma área marcada da tela com um print de referência dessa área tirado no editor. As imagens de referência vivem com o fluxo.

**Blocked by:** 05, 06

**Status:** done

**Classificação:** Delegável (Sonnet, com Ponytail e `tdd`)

**Toca:** avaliação de condições, salvar/renomear/excluir fluxo, exportação e importação em `clicker_bot/app.py`; `clicker_bot/dispositivo.py` (recorte de área); dispositivo falso; painel de condição na página do editor; `tests/`.
**Não toca:** outras condições, histórico.

- [x] Marcar a área tira o print de referência dela; o painel mostra a miniatura e um botão para tirar outro, que substitui o anterior sem deixar arquivo velho.
- [x] A condição é verdadeira quando pelo menos X% dos pixels (padrão 95%) estão dentro de uma pequena tolerância por canal; falsa abaixo disso.
- [x] As imagens de referência ficam junto do fluxo; renomear o fluxo as leva, excluí-lo as apaga, e descartar alterações no editor não deixa imagens órfãs.
- [x] Exportar um fluxo leva as imagens; importar as traz e o fluxo importado funciona.
- [x] "Testar agora" funciona com a condição de imagem.
- [x] Salvar recusa a condição sem área ou sem referência.

## Comments

- Fechado no commit 19e1d56 (subagente Sonnet). Formato: `{"tipo":"imagem","x","y","largura","altura","referencia":"<16 hex>.png","semelhanca":1..100,"negar"}`, tolerância por canal fixa em 10. Imagens em `<dados>/fluxos/<fluxo>/`; não salvas em `<dados>/editor_imagens/` (apagada ao fechar o editor e ao abrir o app). Exportação leva `imagens/<fluxo>/`. Recorte e semelhança com System.Drawing (pythonnet, já instalado). "Tirar outro print" remarca a área. Suíte 1615 passed; `v2.py` sem falhas (rodado pelo orquestrador).
