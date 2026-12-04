# 05: Partições

**What to build:** gravações e fluxos ficam organizados em partições, cada aba com as suas.

**Blocked by:** 04

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** `clicker_bot/ui/`, arquivo de organização em `clicker_bot/app.py`, `tests/`.
**Não toca:** captura, execução, formato dos arquivos de gravação e de fluxo.

- [ ] "Editar" permite escolher uma partição, nenhuma, ou criar outra digitando o nome. As das gravações não aparecem nos fluxos, nem o contrário.
- [ ] Cada partição é uma seção com título em pílula, como no `design-ref/01`. Itens sem partição vêm antes.
- [ ] Havendo partições, uma trilha no topo leva até a seção escolhida.
- [ ] Clicar no título renomeia a partição para todos os itens dela. Nome vazio ou repetido na mesma aba é recusado com explicação.
- [ ] Uma partição vazia fica minimizada e translúcida no fim da tela e pode ser excluída. Ao receber um item, volta ao normal.
- [ ] Sem nenhuma partição, as abas ficam como hoje.
- [ ] As partições continuam lá ao reabrir o app.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido, e as telas entram em `tests/capturas.py`.
