# 05: Testes reais e capturas da v4.2

**What to build:** um teste real confirma o print temporário com a tela de verdade, e as telas novas entram nas capturas.

**Blocked by:** 01, 02, 03, 04

**Status:** done

**Classificação:** Opus inline

**Toca:** `testes_reais/`, `tests/capturas.py`, `CLAUDE.md` (lista dos testes reais).
**Não toca:** código do app, a não ser para corrigir o que os testes reais acharem.

- [x] Teste real: um fluxo tira um print temporário, muda a janela-alvo e a condição "área igual ao print" dá falso; sem mudar, verdadeiro.
- [x] Teste real: um fluxo de fora roda um fluxo de dentro com valor próprio, e o de dentro usa esse valor (por exemplo, digitando-o na janela-alvo).
- [x] As telas novas (painel do print temporário, condição com print temporário, lista do autocompletar, painel do bloco de fluxo com variáveis editáveis) estão em `capturas/`, no escuro e no claro.
- [x] `v2.py` e `segundo_plano.py` passam.

## Comments

- Fechado no commit 433826d, direto na v4.2. Teste real novo: `testes_reais/v42.py` (print temporário igual/mudado e valor próprio digitado pelo fluxo de dentro), passou junto com `v2.py` e `segundo_plano.py`. Capturas novas: `editor-print-temporario`, `editor-condicao-print-temporario`, `editor-autocompletar`, `editor-fluxo-valores`. Conferido contra o DESIGN.md: o `.valor-proprio` usava `--border-color` (não existe) e passou a `--border-soft` com o fundo do `.condicao`; o item do autocompletar ganhou o hover de levantar e brilhar. O recorte com origem negativa da tela virtual (ticket 01) ganhou teste unitário em `tests/test_dispositivo.py`; não foi conferido com dois monitores de verdade. Suíte: 2270 passaram.
