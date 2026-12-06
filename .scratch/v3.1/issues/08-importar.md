# 08: Importar

**What to build:** o usuário abre um `.clicker` e encontra as gravações e os fluxos numa partição com o nome da exportação.

**Blocked by:** 07, 02

**Status:** código pronto, teste real pendente

**Nota:** botão "Importar" no topo, ao lado do "Exportar". `App.importar()` devolve `conflitos`, `importado` ou `erro`; o aviso é o `<dialog id="substituir-importacao">`, e o "Sim" chama `confirmar_importacao()`. O "Sim" apaga o antigo pelo nome exato (inclusive quando só as maiúsculas mudam) e troca as referências. A importação é tudo ou nada. Teste real novo: `testes_reais/importar.py`, ainda não rodado: ele abre o app pelo `__main__`, e a instância única exige fechar antes o app de uso do usuário.

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** botão "Importar" no topo das abas, aviso de substituir, importação em `clicker_bot/app.py`, `tests/`.
**Não toca:** execução, captura, histórico.

- [x] Gravações entram numa partição com o nome da exportação na aba Gravações; fluxos, numa da aba Fluxos. Partição que já existe recebe os itens.
- [x] Fluxos importados usam as gravações que vieram no arquivo.
- [x] Nomes que já existem (em qualquer partição) geram um aviso só, listando todos. "Sim" apaga os antigos, põe os importados na partição da importação e troca as referências de fluxos e agendamentos; o histórico dos antigos fica. "Cancelar" não importa nada.
- [x] Um item substituído perde o ponto de parada.
- [x] Arquivo danificado ou de versão desconhecida é recusado sem importar nada.
- [x] O checklist do §5 do `DESIGN.md` foi conferido, e o aviso entra em `tests/capturas.py`.
- [ ] Teste real: exportar e importar pelas janelas do Windows, com o usuário avisado antes.
