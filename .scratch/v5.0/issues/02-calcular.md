# 02: Ação Calcular

**What to build:** a ação Calcular resolve uma conta montada com botões, números e variáveis e guarda o resultado numa variável numérica de regra fixa. Spec: `.scratch/v5.0/spec.md`, histórias 29 a 42 (a 32 sem as letras).

**Blocked by:** 01

**Status:** ready-for-agent

**Marca:** design

**Toca:** leitor de contas (módulo novo, sem `eval`); validação da ação e usos de variável em `regras.py`; execução e histórico; painel, cartão e menu de ações do editor.
**Não toca:** letras, notação científica e Auto (03 e 04); Transcrever; motor.
**Testes do ticket:** `test_calcular.py` e `test_tela_editor_calcular.py` (novos), `test_variaveis.py`, `test_tela_editor_autocompletar.py`, `test_tela_editor_contrato.py`

- [ ] Uma tabela de casos dá o resultado certo: `(3 + 7) × 2³ − 15` = 65; `-5²` = −25; `2^3^2` = 512; `0,1 + 0,2` = 0,3; `(5**2) + 4` = 29.
- [ ] O leitor aceita as escritas visual e Python e recusa todo o resto (nomes, chamadas, `//`, `%`), com o motivo e a posição do erro.
- [ ] O campo tem botões + − × ÷ potência ( ) e variável; no teclado, `*` vira ×, `/` vira ÷ e `^` abre o expoente.
- [ ] `{` abre a lista que já existe, só com variáveis numéricas que não são arrays.
- [ ] O erro da conta aparece no campo enquanto se escreve; salvar recusa conta inválida ou vazia.
- [ ] Só dá para escolher como destino uma variável numérica de regra fixa; ela pode estar na própria conta.
- [ ] O resultado é arredondado só no fim, com metade para longe do zero, vale entre repetições e não muda o fluxo salvo.
- [ ] A execução para com o motivo em divisão por zero, resultado acima do limite, potência sem resultado real e resultado quebrado em variável inteira; a variável fica como estava.
- [ ] Uma conta como `9^9^9^9` é recusada em menos de 1 s, sem travar o app.
- [ ] Renomear a variável a troca na conta e no destino; apagar uma em uso é recusado como nas outras ações.
- [ ] O cartão mostra a conta como foi escrita e o destino; o histórico mostra a conta com os valores e o resultado.
- [ ] Exportar, importar, duplicar e desfazer funcionam com a ação.
