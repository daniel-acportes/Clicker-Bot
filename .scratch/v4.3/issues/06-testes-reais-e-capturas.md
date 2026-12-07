# 06: Testes reais e capturas da v4.3

**What to build:** o teste real `testes_reais/v43.py` e as capturas das telas novas, conferidas contra o §5 do DESIGN.md. Spec: `.scratch/v4.3/spec.md`, Decisões de teste.

**Blocked by:** 01, 02, 03, 04, 05.

**Status:** ready-for-agent

**Classificação:** Opus inline.

**Toca:** `testes_reais/` (novo `v43.py`; `NOSSAS` em `lib.py` se clicar em janela nova), `tests/capturas.py`, ajustes de visual que a conferência pedir.
**Não toca:** regras do App além de correções achadas pelo teste real.

- [ ] `v43.py` confere de verdade: a caixa com o botão direito no editor e numa lista, mover e excluir a seleção, Ctrl+Z, e um fluxo de fora rodando um de dentro com valor próprio de laço e de condição de imagem.
- [ ] `capturas.py` ganha: a caixa no editor e na lista, a barra da seleção, o painel do laço e da condição com "Editável por fora", e o painel do bloco de fluxo com laço e condição editáveis; prints no escuro e no claro.
- [ ] Checklist do §5 do DESIGN.md rodado nas telas novas.
- [ ] `v43.py`, `v2.py` e `segundo_plano.py` passam; a suíte inteira passa.
