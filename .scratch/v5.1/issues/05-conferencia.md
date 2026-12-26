# 05: Conferência das respostas

**What to build:** o bloco AI pergunta três vezes, compara e decide o ramo. Spec: `.scratch/v5.1/spec.md`, histórias 30, 31, 34 a 36 e 41.

**Blocked by:** 04

**Status:** ready-for-agent

**Marca:** opus (regras da dúvida), design

**Toca:** pergunta tripla no `motor.py`, comparação e ramo na execução, painel do bloco, histórico.
**Não toca:** tipos novos (06), regras da Múltipla escolha e da conta.
**Testes do ticket:** `test_ai.py`, `test_tela_editor_ai.py`, `test_motor.py`, `test_historico.py`

- [ ] As três perguntas vão juntas ao motor; só segue por RESPONDEU se todas as variáveis baterem nas três e nenhuma marcar dados faltando.
- [ ] Textos são comparados sem diferenciar maiúsculas nem espaços extras; vale a escrita da primeira.
- [ ] Com a conferência desligada, o bloco faz uma pergunta só.
- [ ] Com "usar a mais votada", vale a resposta igual em pelo menos duas das três, mesmo marcada com dados faltando; três diferentes ou prazo esgotado seguem por EM DÚVIDA. Seguir por EM DÚVIDA é o padrão.
- [ ] O bloco diz se usa raciocínio, desligado no Livre; ligado, usa o nível do modelo em uso, com teto de tokens. Desligado, o gpt-oss-20b usa o Baixo.
- [ ] O histórico mostra a resposta, o motivo e o ramo de cada bloco AI, e por que foi para EM DÚVIDA.
- [ ] O painel diz que RESPONDEU não garante acerto.
- [ ] O tempo das três perguntas, com e sem raciocínio, é medido no motor de verdade e anotado aqui.
