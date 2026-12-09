# 01: Um jeito só de percorrer, de transformar e de salvar a fila de blocos

**What to build:** o gargalo 1 da spec (`.scratch/gargalos/spec.md`).

**Blocked by:** None (can start immediately).

**Status:** done

**Toca:** `clicker_bot/app.py` (as funções soltas antes da `App` e as três chamadas que montam o fluxo salvo).
**Não toca:** `clicker_bot/ui/`, o resto da `App`.
**Testes:** a suíte inteira.

- [x] `mapear(blocos, mudar)` devolve a fila com `mudar` aplicado a cada bloco, em qualquer profundidade, com as filas de dentro já mudadas. Um `mudar` que devolve None tira o bloco. `arredondar`, `trocar_gravacao`, `trocar_variavel`, `com_lacos_proprios`, `com_condicoes_proprias`, `atualizar_valores` e `com_dados` passam a usá-lo, e nenhuma delas desce mais nas `FILAS` por conta própria.
- [x] `com_caminhos` é o único que desce nas filas para ler. `blocos_de`, `usos_de_variaveis` e `recusa_dos_temporarios` passam a usá-lo.
- [x] `dados_do_fluxo(repeticao, blocos, tempo, resolucao, variaveis)` monta o fluxo como ele é gravado. `conferir_fluxo`, `salvar_repeticao` e `_salvar_fluxo` o usam.
- [x] As mensagens de limite do "Repetir" e do "Repetir até" saem das constantes (`LIMITES_DO_LACO` e o máximo de vezes), sem números repetidos no texto.

## Comments
