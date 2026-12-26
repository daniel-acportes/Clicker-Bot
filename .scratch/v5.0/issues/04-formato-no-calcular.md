# 04: Formato do número no Calcular

**What to build:** contas aceitam números com letras e notação científica, e o resultado sai no formato da variável que recebe. Spec: `.scratch/v5.0/spec.md`, histórias 32 (letras), 36, 39 e 49.

**Blocked by:** 02, 03

**Status:** done

**Toca:** leitor de contas, execução do Calcular, campo da conta no editor.
**Não toca:** formulário da variável; formatos em si.
**Testes do ticket:** `test_calcular.py`, `test_formato_do_numero.py`, `test_tela_editor_calcular.py`

- [x] `1,5M × 2` = 3000000; `{ouro} + 500K` usa o valor exato de `ouro`, seja qual for o formato dela.
- [x] `2 × 10^6` numa conta dá o mesmo resultado lido como conta ou como notação científica.
- [x] O limite é o da variável que recebe: 1 bilhão em Número, 10³⁶ nos outros.
- [x] No Auto: algum operando em notação científica, sai nela; senão, algum em letras, sai em letras; senão, número, e acima de 1 bilhão, letras.
- [x] O histórico mostra os valores no formato de cada variável.
