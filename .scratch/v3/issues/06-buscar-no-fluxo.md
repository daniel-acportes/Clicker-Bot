# 06: Buscar gravações ao montar um fluxo

**What to build:** na janela do fluxo, o usuário pesquisa gravações por nome e filtra por partição.

**Blocked by:** 05

**Status:** resolved

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** janela do fluxo em `clicker_bot/ui/`, `tests/`.
**Não toca:** `clicker_bot/app.py`, itens já adicionados ao fluxo.

- [x] A busca filtra enquanto o usuário digita, sem diferenciar maiúsculas nem acentos.
- [x] O filtro de partição combina com a busca e inclui "Sem partição". Sem partições, ele não aparece.
- [x] Cada gravação aparece com o seu ícone.
- [x] Sem resultado, a lista diz isso e oferece limpar a busca.
- [x] Filtrar não mexe nas gravações que já estão no fluxo.
- [x] O checklist do §5 do `DESIGN.md` foi conferido.
