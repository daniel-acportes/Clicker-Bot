# 03: Formato do número nas variáveis

**What to build:** a variável numérica aparece e é escrita em Número, Letras, Notação científica ou Auto, com valores de até 10³⁶ fora do Número. Spec: `.scratch/v5.0/spec.md`, histórias 44 a 52 (o Auto em resultados fica no 04).

**Blocked by:** 01

**Status:** ready-for-agent

**Marca:** design

**Toca:** leitura e escrita de números com sufixo (uma função só); validação e valores de trabalho em `regras.py`; comparação, próximo valor e sorteio em `execucao.py`; formulário da variável, condição de variável, valores próprios e ajuste rápido.
**Não toca:** Calcular; AI; arquivos de fluxos antigos.
**Testes do ticket:** `test_formato_do_numero.py` (novo), `test_variaveis.py`, `test_decisao.py`, `test_arrays.py`, `test_valores_proprios.py`, `test_tela_editor_variaveis.py`, `test_tela_editor_contrato.py`

- [ ] O formulário tem o formato, com Número no começo; uma variável sem o campo `formato` vale Número, com o limite de 1 bilhão.
- [ ] Fora do Número, os valores são guardados como texto, como o usuário escreveu (ADR 0012), e chegam a 10³⁶.
- [ ] `1M`, `1,5B`, `1.5B`, `5Qa`, `10k`, `2 × 10^6` e `2e6` são lidos com o valor exato, também na condição e nos itens de uma lista.
- [ ] `5m` colado é recusado, com a explicação de que milhão é `M`.
- [ ] `1000K = 1M` é verdadeiro; < e > comparam o valor, mesmo entre variáveis de formatos diferentes.
- [ ] Em Letras, 1330000 com 2 casas sai `1,33M`; em Notação científica, `1,33 × 10⁶`; abaixo de 1000, Letras mostra o número comum. 999999 com 2 casas sai `1M`, não `1000K`.
- [ ] Auto mostra o valor no formato em que foi escrito.
- [ ] Progressivo, regressivo e aleatório funcionam com valores acima de 1 bilhão, sem perder dígitos.
- [ ] A página e o Python aceitam e recusam os mesmos textos (teste de contrato).
