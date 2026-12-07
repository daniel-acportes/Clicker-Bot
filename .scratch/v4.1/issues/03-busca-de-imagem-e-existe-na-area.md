# 03: Busca de imagem (numpy) e condição "existe na área"

**What to build:** o app sabe procurar uma imagem de referência em qualquer lugar de uma área (ADR 0006), e a condição de imagem ganha o modo "existe na área". Spec: histórias 18 a 22.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Classificação:** Opus inline (dependência nova e instalador)

**Toca:** `requirements.txt`, `empacotar.py` se precisar, `clicker_bot/dispositivo.py` (procurar imagem), dispositivo falso, condição de imagem em `clicker_bot/app.py`, painel de condição do editor, `tests/`.
**Não toca:** ações, bloco Fluxo, exportação.

- [ ] O dispositivo procura um PNG numa área [x, y, largura, altura] da tela e devolve a posição e a semelhança da melhor ocorrência (fração dos pixels dentro da tolerância por canal), ou nada se nenhuma passa da semelhança pedida. Com várias iguais, a primeira em ordem de leitura.
- [ ] A busca leva menos de 1 s numa área de 1920x1080 com referência de 100x100 (medido em teste da busca, sem a tela).
- [ ] A condição de imagem tem o modo "igual" (o de hoje) ou "existe"; um arquivo sem o campo vale "igual".
- [ ] "Existe na área" é verdadeira quando a referência aparece em qualquer lugar da área com a semelhança mínima; o "não" e o "Testar agora" funcionam nos dois modos.
- [ ] O painel da condição deixa escolher o modo, e o cartão e o histórico dizem qual é.
- [ ] O instalador gerado pelo `empacotar.py` roda a busca.
