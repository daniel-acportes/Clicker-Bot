# 02: Autocompletar de variáveis com `{`

**What to build:** ao digitar `{` no "Digitar texto" ou no nome do print guardado, abre uma lista com as variáveis do fluxo aberto, que filtra conforme se digita e insere `{nome}`. Spec: `.scratch/v4.2/spec.md`, histórias 21 a 27.

**Blocked by:** None (can start immediately). Serializar depois do 01: os dois mexem no editor.

**Status:** ready-for-agent

**Classificação:** Design (Sonnet com `frontend-design`, sem Ponytail). Segue o DESIGN.md e as imagens de `design-ref/`.

**Toca:** página do editor (`clicker_bot/ui/editor.*`, e `comum.js`/`style.css`/`tokens.css` só se o componente precisar), `tests/`.
**Não toca:** `clicker_bot/app.py`, `clicker_bot/dispositivo.py`, formato dos arquivos.

- [ ] Digitar `{` no "Digitar texto" ou no nome do print guardado abre uma lista com as variáveis do fluxo aberto, sem os arrays (lista e junção).
- [ ] Continuar digitando filtra pelo começo do nome, sem diferenciar maiúsculas; nenhum nome bate → a lista fecha sem mexer no texto.
- [ ] Setas mudam a escolha; Enter, Tab ou clique inserem `{nome}` no lugar do que foi digitado depois do `{`, com o cursor logo depois do `}`; o bloco recebe o texto novo.
- [ ] Esc fecha a lista sem perder o que foi digitado, e não fecha o painel.
- [ ] Sem variáveis no fluxo, a lista não abre.
- [ ] A lista é acessível (papel de listbox ligado ao campo, opção ativa anunciada) e segue o DESIGN.md no escuro e no claro.
