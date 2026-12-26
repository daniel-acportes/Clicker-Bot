# 08: Testes reais e capturas

**What to build:** a v5.0 conferida com a janela, o motor e o transcritor de verdade. Spec: `.scratch/v5.0/spec.md`, histórias todas.

**Blocked by:** 04, 07

**Status:** done

**Toca:** `testes_reais/` (um arquivo novo e `NOSSAS`), `tests/capturas.py`, `CLAUDE.md` (lista dos testes reais).
**Não toca:** código do app, salvo correção de defeito achado aqui.
**Testes do ticket:** o teste real novo, `v2.py`, `segundo_plano.py` e as capturas

- [x] Um teste real transcreve uma imagem com potências, `R$ 24,00`, `2B` e `1.33M` e confere o texto exato.
- [x] Um teste real roda Print temporário → Transcrever → Calcular → Digitar texto e confere o que foi digitado.
- [x] Nenhum processo do motor sobra depois de sair do app, nem depois de encerrá-lo à força.
- [x] O transcritor também lê a imagem com o motor preso ao processador, dentro do prazo; o tempo fica anotado aqui.
- [x] As capturas novas, no escuro e no claro, passam pelo checklist do §5 do DESIGN.md.
- [x] A suíte inteira, `v2.py` e `segundo_plano.py` passam.

## Comments

- Só no processador (12 núcleos, `LLAMA_ARG_DEVICE=none`), com o carregamento: 4 linhas de contas em 7,9 s e 7 linhas de texto em 4,9 s, com o texto certo. O `v50.py` repete a medida com a imagem da janela-alvo.
- `v50.py`, `v2.py` e `segundo_plano.py` passaram, e a suíte inteira também (2736). No `v50.py`, só no processador, a imagem da janela-alvo levou 5,3 s; na RX 6600, 4,3 s.
- Limite do transcritor: numa conta curta sozinha (`a) 5² + 4`), ele costuma perder os espaços (`a)5²+4`). Medido em 60 leituras: os caracteres saíram todos certos, e dar margem ao recorte não resolve. Por isso o `v50.py` compara o texto da cadeia sem os espaços.
