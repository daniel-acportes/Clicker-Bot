# 07: Testar o bloco AI no editor

**What to build:** o botão Testar mostra o que a AI responderia, sem clicar em nada nem mudar variáveis. Spec: `.scratch/v5.1/spec.md`, histórias 33.

**Blocked by:** 05

**Status:** ready-for-agent

**Marca:** design

**Toca:** API do editor, painel do bloco, marcar área.
**Não toca:** execução de fluxos, histórico.
**Testes do ticket:** `test_ai.py`, `test_tela_editor_ai.py`, `test_tela_marcar.py`

- [ ] O teste usa um texto colado ou uma área marcada da tela, lida pelo transcritor.
- [ ] Mostra as respostas, os motivos, o ramo e o tempo; com a área, também o texto lido.
- [ ] Usa o bloco como está no painel, mesmo sem salvar o fluxo; um bloco incompleto é recusado com o motivo.
- [ ] Dá para cancelar; fechar o painel ou o editor cancela, e o motor fecha.
- [ ] Testar durante uma execução é recusado, e executar durante um teste também, com o motivo.
- [ ] Sem modelo, ou sem o transcritor ao usar uma área, avisa e leva ao download.
- [ ] Capturas: o teste rodando, com RESPONDEU e com EM DÚVIDA.
