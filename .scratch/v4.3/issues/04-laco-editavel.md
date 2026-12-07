# 04: Laço editável

**What to build:** um laço pode ser marcado "Editável por fora", com um nome; no fluxo de fora, o painel do bloco do fluxo de dentro mostra os laços editáveis e deixa dar a cada um um valor próprio (o número de vezes, ou de voltas ou segundos do limite). Spec: `.scratch/v4.3/spec.md`, histórias 37 a 43, e 51 a 61 e 64 para laços; ADR 0007 e 0008.

**Blocked by:** 02 (serializa as mudanças no editor).

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e tdd).

**Toca:** `clicker_bot/app.py` (validação do laço e do bloco de fluxo, a chamada que dá ao editor os editáveis de um fluxo, execução do fluxo de dentro, atualização dos fluxos de fora ao salvar o de dentro), página do editor, `tests/`.
**Não toca:** `clicker_bot/dispositivo.py`, condições (ticket 05), as listas.

- [ ] O laço aceita `"editavel": "<nome>"` (só quando marcado), com a regra de nome das variáveis e único entre os laços e condições editáveis do fluxo; o "Repetir até" sem limite recusa.
- [ ] O painel do laço tem "Editável por fora" e o nome; o cartão mostra que é editável.
- [ ] O bloco de fluxo guarda valores próprios de laços pelo nome, separados dos das variáveis, só com o número alterado; salvar recusa valor fora dos limites do painel do laço (1 a 999 vezes, 1 a 99999 voltas, 1 a 86400 segundos), dizendo o bloco e o laço.
- [ ] O painel do bloco do fluxo de dentro lista os laços editáveis pelo nome, com o número do fluxo à vista e "Usar o do fluxo" / "Valor próprio"; nunca muda o tipo do limite. Sem nenhum editável: "Esse fluxo não tem nada editável."
- [ ] Executar roda o laço com o valor próprio do bloco; dois blocos do mesmo fluxo são independentes; o fluxo sozinho usa o dele; só o fluxo logo de fora ajusta.
- [ ] Salvar o fluxo de dentro: renomear leva o valor junto; apagar, desmarcar ou trocar o tipo do limite descarta, com aviso na mesma lista da v4.2.
- [ ] Valor próprio inválido na execução (fluxo mudado fora do app) para com o motivo, dizendo o fluxo. Fluxos antigos abrem e rodam igual; exportar e importar levam os campos novos.
