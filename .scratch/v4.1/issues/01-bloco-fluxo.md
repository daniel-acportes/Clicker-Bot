# 01: Bloco Fluxo (fluxo dentro de fluxo)

**What to build:** o editor ganha o bloco Fluxo, que roda outro fluxo salvo uma vez e segue. Nenhum fluxo pode conter a si mesmo, direta ou indiretamente. Spec: `.scratch/v4.1/spec.md`, histórias 23 a 30 e 35 a 38.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e tdd)

**Toca:** `clicker_bot/app.py` (validação do bloco, ciclos, execução, histórico, ponto de parada, agendamento), página do editor (`clicker_bot/ui/editor.*`), dispositivo falso se precisar, `tests/`.
**Não toca:** `clicker_bot/dispositivo.py`, exportar/importar, renomear/apagar fluxo (ticket 02), janela de exportar.

- [ ] O arquivo do fluxo aceita o bloco `{"tipo": "fluxo", "nome": <nome do fluxo>}`, em qualquer fila (ramos e laços). Sem velocidade nem ciclos.
- [ ] A torre do editor oferece o bloco Fluxo, com a lista dos fluxos salvos, sem o próprio fluxo e sem os fluxos que já o contêm, direta ou indiretamente.
- [ ] Salvar recusa um fluxo que forma ciclo, com o caminho no motivo (ex.: "A › B › A"), e recusa um bloco Fluxo cujo fluxo não existe mais.
- [ ] Executar roda o fluxo de dentro do primeiro ao último bloco, uma vez, e segue para o próximo bloco do de fora.
- [ ] O fluxo de dentro tem as próprias variáveis, começando do valor inicial a cada vez que roda; as do de fora não mudam.
- [ ] Interromper para tudo e solta as teclas presas; avançar funciona nas gravações de dentro.
- [ ] Um erro dentro do fluxo de dentro (inclusive um ciclo vindo de arquivos editados fora do app, ou o fluxo apagado) para a execução com o motivo, dizendo o fluxo.
- [ ] O histórico mostra uma linha "Fluxo X" e as linhas do fluxo de dentro recuadas abaixo dela.
- [ ] Um fluxo com bloco Fluxo não tem ponto de parada.
- [ ] O agendamento de um fluxo recusa como hoje se algum fluxo de dentro, em qualquer profundidade, tiver gravação "até avançar" ou "Repetir até" sem limite.
- [ ] O cartão do bloco mostra o nome do fluxo de dentro.
