# 02: Condições editáveis no ajuste rápido

**What to build:** o popup mostra cada condição editável com a imagem e a área de agora, e deixa marcar outra área na tela (escondendo a janela principal) e tirar o print dela; salvar troca a área e a imagem no próprio fluxo. Spec: histórias 10 a 12, 16 e 18; ADR 0009.

**Blocked by:** 01.

**Status:** ready-for-agent

**Marca:** design

**Toca:** `clicker_bot/app.py` (marcação e salvar o ajuste), `clicker_bot/__main__.py` (esconder e mostrar a janela principal), `clicker_bot/ui/`, `tests/`.
**Não toca:** `marcar.js` (a janela de marcar não muda), `editor.js`.
**Testes:** `tests/test_ajuste_rapido.py`, `tests/test_tela_ajuste_rapido.py`, `tests/test_marcar.py`.

- [ ] Marcar pelo popup esconde a janela principal e a mostra ao fim; recusa com o editor aberto.
- [ ] A área é marcada na resolução do fluxo e a imagem vai para o rascunho.
- [ ] Salvar troca área e imagem da condição no fluxo, move a imagem para a pasta dele e apaga a antiga sem uso.
- [ ] A seção mostra a miniatura e a área de agora, e a nova depois de marcar.
