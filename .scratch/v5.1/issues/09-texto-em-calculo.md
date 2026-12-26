# 09: Texto em cálculo

**What to build:** a AI transforma um enunciado numa conta, e o Calcular a resolve. Spec: `.scratch/v5.1/spec.md`, histórias 22 a 24, 28 e 29.

**Blocked by:** 06

**Status:** done

**Marca:** design

**Toca:** regras da conta e das abreviações, painel do modo, `contas.py` (só leitura), ação Calcular e o painel dela.
**Não toca:** Múltipla escolha, equações.
**Testes do ticket:** `test_ai_calculo.py` (novo), `test_calcular.py`, `test_tela_editor_calcular.py`, `test_tela_editor_ai.py`

- [x] A conta só aceita algarismos, ponto, `+ - * / ( )` e espaço, e passa pelo leitor de contas da v5.0; inválida, segue por EM DÚVIDA.
- [x] As três contas são comparadas pelo resultado: `4+5*5` e `5**2+4` batem.
- [x] Um enunciado com incógnita segue por EM DÚVIDA.
- [x] O Calcular aceita "Usar a conta da AI", escolhendo a variável de texto; conta vazia ou inválida ali para a execução com o motivo.
- [x] Renomear e apagar a variável alcançam o Calcular nesse uso.
- [x] As abreviações explicam `1.33M` como `1.33M (= 1330000)` no texto que o modelo lê; `5m` fica como está, `2 mil` e `1,5 mi` valem com espaço, e `1.152,00` é 1152. Ligadas neste modo, desligadas nos outros.
- [x] O texto guardado na variável lida não muda.
- [x] O raciocínio ligado e o desligado são medidos nas contas do protótipo com o motor de verdade; o padrão do modo segue o resultado, anotado aqui.

## Comments

- Medição de 2026-12-26 na RX 6600, com um jogo aberto dividindo a placa. São 10 textos (as contas do protótipo e mais quatro), dois deles sem conta possível, três respostas por texto e uma rodada. Nenhuma conta errada foi dada como certa.

| | 9B | 4B |
|---|---|---|
| Sem raciocínio | 8 certas de 8; 9 a 13 s | 5 certas de 8, 3 em dúvida; 2 a 7 s |
| Com raciocínio | 2 certas de 2 (só estas foram medidas); 192 e 209 s | 8 certas de 8; 38 a 51 s |

- O padrão fica ligado: ele melhora o 4B e não piora o 9B. Com o 9B, desligar poupa minutos sem perda nesta amostra, que é pequena. Os 5 min de prazo bastaram até com o jogo aberto.
- `1.33M`, que falhava sempre no protótipo, deu certo nos dois modelos com a abreviação explicada.
- A regra fica em `calculo_da_ai.py`. O texto com uma incógnita (`2x + 4`) nem vai ao modelo. Um número só, que não está no texto, é conta feita de cabeça e segue por EM DÚVIDA. Um ponto que pode ser de milhar também.
- No bloco, a resposta deste modo é uma só, `[{"variavel"}]`, e `abreviacoes` existe em todos os modos. O Calcular guarda `da_ai` (a variável) no lugar de `conta`.
- Nos outros modos com as abreviações ligadas, a explicação que o modelo copiar é tirada antes da conferência.
