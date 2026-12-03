# 01: Abrir o app e ver as gravações

**What to build:** o usuário abre o app e vê, no visual do `DESIGN.md`, as gravações salvas na pasta, podendo selecionar uma. Este ticket fixa a estrutura que os outros usam: o `App`, o dispositivo recebido de fora, o formato do JSON e os testes de tela.

**Blocked by:** None (can start immediately)

**Status:** resolved

**Classificação:** Opus inline (arquitetura)

**Toca:** `clicker_bot/` (entrada do programa, `app.py`, `ui/`), `tests/`, dependências e `.gitignore`.
**Não toca:** `DESIGN.md`, `design-ref/`, captura real de mouse e teclado.

- [x] Com a pasta vazia, a tela convida a fazer a primeira gravação.
- [x] Cada JSON válido de `gravacoes/` aparece como um tile com o nome sempre visível; duração e número de etapas aparecem no hover e no foco.
- [x] Um JSON danificado gera um aviso e não impede a listagem dos outros.
- [x] Clicar em uma gravação a seleciona, e só uma fica selecionada por vez.
- [x] Sem escolha salva, o tema segue o sistema, e os dois modos funcionam.
- [x] As fontes e os ícones funcionam sem internet.
- [x] `gravacoes/` e o arquivo de configuração ficam fora do git.
- [x] A suíte roda com pytest e inclui um teste de tela com Playwright no Edge instalado, usando o `App` real com dispositivo falso.
- [x] O checklist do §5 do `DESIGN.md` foi conferido.
