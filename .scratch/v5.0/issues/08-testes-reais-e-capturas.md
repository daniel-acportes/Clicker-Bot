# 08: Testes reais e capturas

**What to build:** a v5.0 conferida com a janela, o motor e o transcritor de verdade. Spec: `.scratch/v5.0/spec.md`, histórias todas.

**Blocked by:** 04, 07

**Status:** ready-for-human

**Toca:** `testes_reais/` (um arquivo novo e `NOSSAS`), `tests/capturas.py`, `CLAUDE.md` (lista dos testes reais).
**Não toca:** código do app, salvo correção de defeito achado aqui.
**Testes do ticket:** o teste real novo, `v2.py`, `segundo_plano.py` e as capturas

- [ ] Um teste real transcreve uma imagem com potências, `R$ 24,00`, `2B` e `1.33M` e confere o texto exato.
- [ ] Um teste real roda Print temporário → Transcrever → Calcular → Digitar texto e confere o que foi digitado.
- [ ] Nenhum processo do motor sobra depois de sair do app, nem depois de encerrá-lo à força.
- [ ] O transcritor também lê a imagem com o motor preso ao processador, dentro do prazo; o tempo fica anotado aqui.
- [x] As capturas novas, no escuro e no claro, passam pelo checklist do §5 do DESIGN.md.
- [ ] A suíte inteira, `v2.py` e `segundo_plano.py` passam.

## Comments

- Só no processador (12 núcleos, `LLAMA_ARG_DEVICE=none`), com o carregamento: 4 linhas de contas em 7,9 s e 7 linhas de texto em 4,9 s, com o texto certo. O `v50.py` repete a medida com a imagem da janela-alvo.
- Falta rodar `v50.py`, `v2.py` e `segundo_plano.py`: eles usam o mouse e o teclado, e o usuário precisa deixar o PC livre. O `v50.py` foi escrito e ainda não rodou nenhuma vez.
