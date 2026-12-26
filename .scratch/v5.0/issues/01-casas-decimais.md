# 01: Casas decimais da variável

**What to build:** cada variável decimal tem de 0 a 5 casas decimais, escolhidas no formulário dela, começando em 2. Spec: `.scratch/v5.0/spec.md`, histórias 43, 51 (casas) e 52.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Marca:** design

**Toca:** validação, valor e texto das variáveis em `regras.py`; sorteio e próximo valor em `execucao.py`; formulário e resumo da variável no editor; valores próprios e ajuste rápido.
**Não toca:** formato do número, ações, limite de 1 bilhão.
**Testes do ticket:** `test_variaveis.py`, `test_arrays.py`, `test_valores_proprios.py`, `test_ajuste_rapido.py`, `test_tela_editor_variaveis.py`, `test_tela_editor_contrato.py`

- [ ] O formulário da variável decimal tem "Casas decimais", de 0 a 5, com 2 no começo; os outros tipos não têm.
- [ ] Uma variável sem o campo `casas` vale 2 casas, e o fluxo antigo abre, roda e é salvo igual.
- [ ] Salvar recusa um valor, passo, limite ou item com mais casas que a variável, dizendo quantas ela aceita.
- [ ] O próximo valor e o sorteio respeitam as casas: com 5 casas e passo 0,00001, dez passos dão exatamente 0,0001.
- [ ] `{variavel}` num texto sai com as casas escolhidas e vírgula.
- [ ] Valor próprio e ajuste rápido aceitam as casas da variável de dentro; diminuir as casas descarta o valor próprio que não cabe mais, com o aviso que já existe.
