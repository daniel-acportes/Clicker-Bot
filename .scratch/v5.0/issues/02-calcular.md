# 02: Ação Calcular

**What to build:** a ação Calcular resolve uma conta montada com botões, números e variáveis e guarda o resultado numa variável numérica de regra fixa. Spec: `.scratch/v5.0/spec.md`, histórias 29 a 42 (a 32 sem as letras).

**Blocked by:** 01

**Status:** done

**Marca:** design

**Toca:** leitor de contas (módulo novo, sem `eval`); validação da ação e usos de variável em `regras.py`; execução e histórico; painel, cartão e menu de ações do editor.
**Não toca:** letras, notação científica e Auto (03 e 04); Transcrever; motor.
**Testes do ticket:** `test_calcular.py` e `test_tela_editor_calcular.py` (novos), `test_variaveis.py`, `test_tela_editor_autocompletar.py`, `test_tela_editor_contrato.py`

- [x] Uma tabela de casos dá o resultado certo: `(3 + 7) × 2³ − 15` = 65; `-5²` = −25; `2^3^2` = 512; `0,1 + 0,2` = 0,3; `(5**2) + 4` = 29.
- [x] O leitor aceita as escritas visual e Python e recusa todo o resto (nomes, chamadas, `//`, `%`), com o motivo e a posição do erro.
- [x] O campo tem botões + − × ÷ potência ( ) e variável; no teclado, `*` vira ×, `/` vira ÷ e `^` abre o expoente.
- [x] `{` abre a lista que já existe, só com variáveis numéricas que não são arrays.
- [x] O erro da conta aparece no campo enquanto se escreve; salvar recusa conta inválida ou vazia.
- [x] Só dá para escolher como destino uma variável numérica de regra fixa; ela pode estar na própria conta.
- [x] O resultado é arredondado só no fim, com metade para longe do zero, vale entre repetições e não muda o fluxo salvo.
- [x] A execução para com o motivo em divisão por zero, resultado acima do limite, potência sem resultado real e resultado quebrado em variável inteira; a variável fica como estava.
- [x] Uma conta como `9^9^9^9` é recusada em menos de 1 s, sem travar o app.
- [x] Renomear a variável a troca na conta e no destino; apagar uma em uso é recusado como nas outras ações.
- [x] O cartão mostra a conta como foi escrita e o destino; o histórico mostra a conta com os valores e o resultado.
- [x] Exportar, importar, duplicar e desfazer funcionam com a ação.
