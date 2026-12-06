# 01: Fluxo em blocos

**What to build:** o fluxo passa a ser guardado e executado como uma árvore de blocos (ADR 0004). Os fluxos antigos são lidos como uma fila de blocos de gravação, e tudo o que já funcionava com fluxos continua igual. Ainda sem nenhuma mudança visível.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Classificação:** Opus inline (arquitetura: formato do arquivo e motor de execução)

**Toca:** leitura, conferência, gravação e execução de fluxos, ponto de parada, avançar, agendamentos, exportação e importação em `clicker_bot/app.py`; `tests/`.
**Não toca:** a tela (o popup antigo continua salvando uma lista de gravações, convertida para blocos ao salvar), o dispositivo, o histórico.

- [ ] Um fluxo salvo no formato antigo (sem versão) é listado, executado e editado como uma fila de blocos de gravação com a mesma velocidade e os mesmos ciclos; o arquivo só muda quando o fluxo é salvo de novo.
- [ ] Salvar um fluxo grava o formato novo, com número de versão e a árvore de blocos; um arquivo com versão desconhecida é tratado como danificado.
- [ ] Executar um fluxo no formato novo envia ao dispositivo as mesmas etapas, na mesma ordem e velocidade, que o mesmo fluxo no formato antigo.
- [ ] Repetição, tempo de execução, ponto de parada, avançar e agendamento (incluindo a recusa de "até avançar") passam nos testes que já existem, rodados contra fluxos no formato novo.
- [ ] Renomear ou excluir uma gravação atualiza os blocos dela em qualquer profundidade da árvore.
- [ ] Exportar leva o formato novo; importar aceita o antigo e o novo.
- [ ] O ponto de parada guarda o bloco da fila e a repetição; um ponto de parada antigo continua sendo aceito.
