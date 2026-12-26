# 09: Texto em cálculo

**What to build:** a AI transforma um enunciado numa conta, e o Calcular a resolve. Spec: `.scratch/v5.1/spec.md`, histórias 22 a 24, 28 e 29.

**Blocked by:** 06

**Status:** ready-for-agent

**Marca:** design

**Toca:** regras da conta e das abreviações, painel do modo, `contas.py` (só leitura), ação Calcular e o painel dela.
**Não toca:** Múltipla escolha, equações.
**Testes do ticket:** `test_ai_calculo.py` (novo), `test_calcular.py`, `test_tela_editor_calcular.py`, `test_tela_editor_ai.py`

- [ ] A conta só aceita algarismos, ponto, `+ - * / ( )` e espaço, e passa pelo leitor de contas da v5.0; inválida, segue por EM DÚVIDA.
- [ ] As três contas são comparadas pelo resultado: `4+5*5` e `5**2+4` batem.
- [ ] Um enunciado com incógnita segue por EM DÚVIDA.
- [ ] O Calcular aceita "Usar a conta da AI", escolhendo a variável de texto; conta vazia ou inválida ali para a execução com o motivo.
- [ ] Renomear e apagar a variável alcançam o Calcular nesse uso.
- [ ] As abreviações explicam `1.33M` como `1.33M (= 1330000)` no texto que o modelo lê; `5m` fica como está, `2 mil` e `1,5 mi` valem com espaço, e `1.152,00` é 1152. Ligadas neste modo, desligadas nos outros.
- [ ] O texto guardado na variável lida não muda.
- [ ] O raciocínio ligado e o desligado são medidos nas contas do protótipo com o motor de verdade; o padrão do modo segue o resultado, anotado aqui.
