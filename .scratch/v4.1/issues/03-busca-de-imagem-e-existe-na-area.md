# 03: Busca de imagem (numpy) e condição "existe na área"

**What to build:** o app sabe procurar uma imagem de referência em qualquer lugar de uma área (ADR 0006), e a condição de imagem ganha o modo "existe na área". Spec: histórias 18 a 22.

**Blocked by:** None (can start immediately)

**Status:** done

**Classificação:** Opus inline (dependência nova e instalador)

**Toca:** `requirements.txt`, `empacotar.py` se precisar, `clicker_bot/dispositivo.py` (procurar imagem), dispositivo falso, condição de imagem em `clicker_bot/app.py`, painel de condição do editor, `tests/`.
**Não toca:** ações, bloco Fluxo, exportação.

- [x] O dispositivo procura um PNG numa área [x, y, largura, altura] da tela e devolve a posição e a semelhança da melhor ocorrência (fração dos pixels dentro da tolerância por canal), ou nada se nenhuma passa da semelhança pedida. Com várias iguais, a primeira em ordem de leitura.
- [x] A busca leva menos de 1 s numa área de 1920x1080 com referência de 100x100 (medido em teste da busca, sem a tela).
- [x] A condição de imagem tem o modo "igual" (o de hoje) ou "existe"; um arquivo sem o campo vale "igual".
- [x] "Existe na área" é verdadeira quando a referência aparece em qualquer lugar da área com a semelhança mínima; o "não" e o "Testar agora" funcionam nos dois modos.
- [x] O painel da condição deixa escolher o modo, e o cartão e o histórico dizem qual é.
- [x] O instalador gerado pelo `empacotar.py` roda a busca.

## Comments

- Fechado no commit "Fecha o ticket 03" (Opus inline). `numpy==2.5.5` no `requirements.txt` (instalado no `.venv`). `clicker_bot/dispositivo.py`: `procurar(tela, referencia, tolerancia, minimo)` em numpy devolve `(x, y, semelhança)` do canto de cima à esquerda, ou None; no empate, a primeira em ordem de leitura. `Dispositivo.procurar_imagem(arquivo, area, tolerancia, minimo)` devolve em coordenadas da tela; `_pixels` passou a ser compartilhado com `semelhanca`. A busca filtra as posições por uma amostra de 32 pixels da referência (metade das cores mais raras na tela), confere exatamente as 64 melhores, sobe o mínimo para a melhor achada e confere o resto; para no primeiro 100 %. Fica entre 0,26 e 0,33 s numa tela de 1920x1080 com referência de 100x100, com qualquer mínimo. Atalho registrado no código: uma ocorrência com as diferenças quase todas na amostra pode escapar.
- Condição de imagem: campo opcional `"modo": "igual" | "existe"` (sem o campo vale "igual"). O histórico diz "imagem [não] existe na área (≥N%) em x, y" e o cartão do editor, o mesmo. O painel tem os chips "A área é igual" e "Existe na área".
- Testes: `tests/test_procurar_imagem.py` (10, com o tempo), 8 novos em `tests/test_imagem.py`, 1 em `tests/test_tela_editor_imagem.py`; o dispositivo falso ganhou `achados`/`procurar_imagem`. Suíte 2057 passed; `v2.py` sem falhas.
- Instalador: `empacotar.py` gerou `dist/Clicker-Bot-4.0.0.exe`, e o PyInstaller aplicou o hook do numpy. Uma sonda `--windowed` do PyInstaller, com os mesmos `--paths`, rodou `Dispositivo().procurar_imagem` na tela real: achou o recorte em (300, 200) com 100 %, em 1,2 s numa tela de 2560x1080, contando a captura.
