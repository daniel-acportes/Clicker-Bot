# 04: Atualizar os valores próprios quando o fluxo de dentro muda

**What to build:** ao salvar um fluxo de dentro, os fluxos que o usam se atualizam: renomear uma variável leva o valor próprio junto; apagar a variável, desmarcar "Editável", trocar o tipo ou a regra, ou deixar um valor próprio inválido descarta esse valor, com um aviso dizendo os fluxos que perderam valores. Spec: `.scratch/v4.2/spec.md`, histórias 43 a 45; ADR 0007.

**Blocked by:** 03

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e tdd)

**Toca:** `clicker_bot/app.py` (o mecanismo que hoje atualiza os fluxos quando uma gravação ou um fluxo muda de nome, e o salvar do fluxo), aviso no editor se precisar (`clicker_bot/ui/editor.*`), `tests/`.
**Não toca:** `clicker_bot/dispositivo.py`, print temporário, autocompletar.

- [ ] Renomear uma variável editável e salvar renomeia a chave dos valores próprios nos blocos dos fluxos que usam esse fluxo, em qualquer fila.
- [ ] Apagar a variável, desmarcar "Editável", trocar o tipo ou a regra, ou mudar o fluxo de dentro de um jeito que deixe um valor próprio inválido descarta só esse valor; um bloco sem valores fica sem o campo.
- [ ] O salvar devolve um aviso com os nomes dos fluxos que perderam valores próprios, e o editor o mostra como os avisos de troca de nome; sem perdas, sem aviso.
- [ ] Os fluxos que não usam o fluxo salvo não são regravados.
- [ ] Se um fluxo de fora não puder ser atualizado (arquivo danificado), o aviso diz qual, como hoje no troca de nome.
