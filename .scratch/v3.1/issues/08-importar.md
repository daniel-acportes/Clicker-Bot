# 08: Importar

**What to build:** o usuário abre um `.clicker` e encontra as gravações e os fluxos numa partição com o nome da exportação.

**Blocked by:** 07, 02

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** botão "Importar" no topo das abas, aviso de substituir, importação em `clicker_bot/app.py`, `tests/`.
**Não toca:** execução, captura, histórico.

- [ ] Gravações entram numa partição com o nome da exportação na aba Gravações; fluxos, numa da aba Fluxos. Partição que já existe recebe os itens.
- [ ] Fluxos importados usam as gravações que vieram no arquivo.
- [ ] Nomes que já existem (em qualquer partição) geram um aviso só, listando todos. "Sim" apaga os antigos, põe os importados na partição da importação e troca as referências de fluxos e agendamentos; o histórico dos antigos fica. "Cancelar" não importa nada.
- [ ] Um item substituído perde o ponto de parada.
- [ ] Arquivo danificado ou de versão desconhecida é recusado sem importar nada.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido, e o aviso entra em `tests/capturas.py`.
- [ ] Teste real: exportar e importar pelas janelas do Windows, com o usuário avisado antes.
