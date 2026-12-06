# 07: Exportar

**What to build:** o usuário marca gravações e fluxos, dá um nome e salva um arquivo `<nome>.clicker` para levar a outro PC.

**Blocked by:** 04

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** botão "Exportar" no topo das abas e a janela dele, exportação em `clicker_bot/app.py`, `tests/`.
**Não toca:** execução, agendamentos, histórico.

- [ ] A janela tem caixas de marcar, pesquisa e filtro por partição como o montador de fluxo, e um campo de nome; nome vazio ou inválido para arquivo é recusado.
- [ ] O arquivo é um zip com as gravações e os fluxos marcados; um fluxo leva junto as gravações dele. Sem ícone, partição nem histórico.
- [ ] O arquivo é salvo onde o usuário escolher, pela janela de salvar do Windows (fora da suíte; na suíte, o caminho entra pelo teste).
- [ ] Falha ao escrever é avisada e não deixa arquivo pela metade.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido, e a janela entra em `tests/capturas.py` (`JANELAS`).
