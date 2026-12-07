# 02: Fluxos de dentro: renomear, apagar, exportar e importar

**What to build:** renomear e apagar um fluxo atualizam os blocos Fluxo dos outros fluxos, e exportar um fluxo leva os fluxos de dentro dele. Spec: histórias 31 a 34.

**Blocked by:** 01

**Status:** done

**Classificação:** Delegável (Sonnet, com Ponytail e tdd)

**Toca:** `clicker_bot/app.py` (renomear, apagar, exportar, importar), página principal só se o aviso de apagar precisar, `tests/`.
**Não toca:** editor, execução, `clicker_bot/dispositivo.py`, janela de exportar (ticket 06).

- [x] Renomear um fluxo troca o nome nos blocos Fluxo de todos os outros fluxos, em qualquer profundidade.
- [x] Apagar um fluxo usado em outros avisa quais são, como hoje com gravações, e tira os blocos Fluxo dele desses fluxos.
- [x] Exportar um fluxo leva, em qualquer profundidade, os fluxos de dentro, mais as gravações e as imagens de referência de todos.
- [x] Importar traz esses fluxos com as regras de nome repetido de hoje, e os blocos Fluxo dos importados apontam para os nomes com que eles entraram.

## Comments

- Fechado no commit "Fecha o ticket 02" (Sonnet na branch 02-fluxos-de-dentro, 7db8e24, junta na v4.1 por squash; conferido pelo Opus). `trocar_gravacao` e `_atualizar_fluxos` ganharam `tipo` ("gravacao" ou "fluxo") e comparam o nome sem maiúsculas. Salvar com `original` (renomear) troca o nome nos blocos Fluxo dos outros fluxos; `excluir_fluxo` tira os blocos Fluxo dele dos outros e apaga o ponto de parada deles. `listar_fluxos` devolve em cada fluxo o campo novo `"fluxos"` (nomes dos fluxos que ele usa, com repetição), usado pelo aviso de excluir fluxo na página principal ("também sai de: …", como o das gravações). `exportar` fecha o conjunto: fluxos de dentro em qualquer profundidade, com as gravações e imagens de todos; o formato do `.clicker` não mudou. A importação recusa um fluxo que usa outro fluxo que nem veio no pacote nem existe; o "sim" que substitui um fluxo com outras maiúsculas atualiza os blocos Fluxo dos que ficaram. Repetidos seguem a regra de hoje (pergunta e o "sim" substitui).
- Testes: `tests/test_fluxo_dentro_arquivos.py` (13), 1 em `tests/test_tela_fluxos.py`; `test_fluxos.py` passou a esperar o campo `"fluxos"` na lista. Suíte 2071 passed; `v2.py` sem falhas.
- Limitação: importar com "sim" não confere se o fluxo substituído forma ciclo com os que já existiam; a execução detecta e para com o motivo.
