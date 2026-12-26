# 06: Tipos da resposta e "Que tela é esta?"

**What to build:** a AI preenche números, datas, horas e textos limitados a uma lista, e o modo "Que tela é esta?" usa essa lista. Spec: `.scratch/v5.1/spec.md`, histórias 13, 18 (Livre e "Que tela é esta?"), 25, 37 e 38.

**Blocked by:** 05

**Status:** ready-for-agent

**Marca:** design

**Toca:** esquema, conversão e comparação da resposta, validação, painel (tipo, lista de valores e escolha do modo).
**Não toca:** Múltipla escolha, Texto em cálculo.
**Testes do ticket:** `test_ai.py`, `test_tela_editor_ai.py`, `test_formato_do_numero.py`, `test_variaveis_data_hora.py`

- [ ] Variáveis Int, Double, String, data e hora de regra fixa podem receber a resposta, sempre no formato que a variável aceita.
- [ ] Números são comparados pelo valor: `1000` e `1.000,00` batem.
- [ ] Datas e horas são copiadas pelo modelo como estão no texto e convertidas pelo app; a que não está no texto ou não converte segue por EM DÚVIDA. `12/11/2026` vira 12/11/2026.
- [ ] Um número que não cabe na variável segue por EM DÚVIDA.
- [ ] Uma variável de texto pode ter de 2 a 10 valores possíveis, sem repetidos, e só um deles volta como resposta, escrito como na lista.
- [ ] O painel começa pela escolha do modo; trocar de modo num bloco já editado pede confirmação antes de perder o que foi escrito.
- [ ] "Que tela é esta?" já vem com o contexto e a lista `questão`, `pede valor`, `terminou`, `outra`, tudo editável.
- [ ] Do recibo do protótipo saem loja, valor e data numa execução com o motor falso.
