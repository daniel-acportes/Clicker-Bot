# 02: Barra lateral

**What to build:** uma barra lateral alterna entre as abas "Gravações" e "Fluxos". A de fluxos ainda está vazia e convida a criar o primeiro.

**Blocked by:** 01

**Status:** resolved

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** `clicker_bot/ui/`, `tests/test_tela.py`.
**Não toca:** `clicker_bot/app.py`, `clicker_bot/dispositivo.py`.

- [x] O app abre em "Gravações", com a barra em pílula vertical à esquerda e a aba atual marcada em face cheia.
- [x] O nome da aba aparece no hover e no foco; a troca funciona pelo mouse e pelo teclado.
- [x] "Fluxos" mostra um texto de estado vazio. O botão "+" vem no ticket 03.
- [x] O botão de gravar só aparece em "Gravações". O de executar aparece nas duas abas.
- [x] Salvar uma gravação feita pelo atalho com "Fluxos" aberta leva à aba "Gravações".
- [x] Na menor largura de janela que já funciona hoje, a barra não cobre gravações nem botões.
- [x] O checklist do §5 do `DESIGN.md` foi conferido.
