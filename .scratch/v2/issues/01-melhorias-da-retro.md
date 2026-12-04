# 01: Melhorias da retro da v1

**What to build:** o projeto guarda os testes reais, roda a suíte a cada commit, barra cores fixas e explica no `CLAUDE.md` como abrir e testar o app.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Classificação:** Opus inline (várias mudanças pequenas)

**Toca:** `tests/`, `CLAUDE.md`, o hook de commit e `.scratch/v2/testes-reais/` (origem dos testes reais).
**Não toca:** `clicker_bot/`, exceto para trocar por token uma cor fixa que o novo teste encontrar.

- [ ] Os testes reais ficam em uma pasta do projeto, fora da suíte automática: o `pytest` não os executa.
- [ ] Um teste real se recusa a começar se alguém estiver usando o PC.
- [ ] Um commit com teste falhando é recusado; com a suíte passando, é aceito.
- [ ] Um teste falha se houver cor fixa na interface fora dos tokens. Exceções: sombras pretas translúcidas, o vermelho de perigo e a paleta de cores oferecida no modal de temas.
- [ ] O `CLAUDE.md` diz como abrir o app, como rodar a suíte, como ativar o hook em um clone novo e que os testes reais mexem no mouse e no teclado.
