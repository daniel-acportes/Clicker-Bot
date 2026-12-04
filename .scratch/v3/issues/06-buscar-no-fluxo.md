# 06: Buscar gravações ao montar um fluxo

**What to build:** na janela do fluxo, o usuário pesquisa gravações por nome e filtra por partição.

**Blocked by:** 05

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** janela do fluxo em `clicker_bot/ui/`, `tests/`.
**Não toca:** `clicker_bot/app.py`, itens já adicionados ao fluxo.

- [ ] A busca filtra enquanto o usuário digita, sem diferenciar maiúsculas nem acentos.
- [ ] O filtro de partição combina com a busca e inclui "Sem partição". Sem partições, ele não aparece.
- [ ] Cada gravação aparece com o seu ícone.
- [ ] Sem resultado, a lista diz isso e oferece limpar a busca.
- [ ] Filtrar não mexe nas gravações que já estão no fluxo.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido.
