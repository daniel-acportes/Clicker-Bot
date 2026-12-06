# 07: Exportar

**What to build:** o usuário marca gravações e fluxos, dá um nome e salva um arquivo `<nome>.clicker` para levar a outro PC.

**Blocked by:** 04

**Status:** closed (done)

**Nota:** botão "Exportar" no topo, junto de Temas e Atalhos. `App.exportar(nome, gravacoes, fluxos)`; a janela de salvar entra pela função injetada `arquivo(modo, sugestao)` ("salvar"/"abrir"). Zip: `exportacao.json` ({"versao": 1, "nome"}), `gravacoes/<nome>.json`, `fluxos/<nome>.json`. A janela de salvar real é conferida no teste real do 08.

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** botão "Exportar" no topo das abas e a janela dele, exportação em `clicker_bot/app.py`, `tests/`.
**Não toca:** execução, agendamentos, histórico.

- [x] A janela tem caixas de marcar, pesquisa e filtro por partição como o montador de fluxo, e um campo de nome; nome vazio ou inválido para arquivo é recusado.
- [x] O arquivo é um zip com as gravações e os fluxos marcados; um fluxo leva junto as gravações dele. Sem ícone, partição nem histórico.
- [x] O arquivo é salvo onde o usuário escolher, pela janela de salvar do Windows (fora da suíte; na suíte, o caminho entra pelo teste).
- [x] Falha ao escrever é avisada e não deixa arquivo pela metade.
- [x] O checklist do §5 do `DESIGN.md` foi conferido, e a janela entra em `tests/capturas.py` (`JANELAS`).
