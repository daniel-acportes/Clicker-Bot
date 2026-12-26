# 12: Testes reais e capturas

**What to build:** a v5.1 conferida com a janela, o motor e os três modelos de verdade. Spec: `.scratch/v5.1/spec.md`, histórias todas.

**Blocked by:** 03, 07, 10, 11

**Status:** ready-for-agent

**Toca:** `testes_reais/v51.py` (novo) e `NOSSAS`, `tests/capturas.py`, `CLAUDE.md` (lista dos testes reais).
**Não toca:** código do app, salvo correção de defeito achado aqui.
**Testes do ticket:** `v51.py`, `v50.py`, `v2.py`, `segundo_plano.py` e as capturas

- [ ] Um teste real roda Transcrever → AI (Múltipla escolha) → Clicar em `{opção}` na janela-alvo e confere o clique.
- [ ] O teste real roda os modos com o motor de verdade e mostra o acerto; só falha por defeito, não por resposta errada.
- [ ] As imagens de `TESTE-PARA-AI-OCR/` rodam pelo app no 9B e no 4B, e o acerto fica anotado aqui.
- [ ] O gpt-oss-20b é baixado e roda ao menos uma vez; tempo e memória ficam anotados aqui.
- [ ] Nenhum processo do motor sobra depois de sair do app, nem depois de encerrá-lo à força.
- [ ] As capturas novas, no escuro e no claro, passam pelo checklist do §5 do DESIGN.md.
- [ ] A suíte inteira, `v50.py`, `v2.py` e `segundo_plano.py` passam.
