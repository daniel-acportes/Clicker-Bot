# 12: Testes reais e capturas

**What to build:** a v5.1 conferida com a janela, o motor e os três modelos de verdade. Spec: `.scratch/v5.1/spec.md`, histórias todas.

**Blocked by:** 03, 07, 10, 11

**Status:** done

**Toca:** `testes_reais/v51.py` (novo) e `NOSSAS`, `tests/capturas.py`, `CLAUDE.md` (lista dos testes reais).
**Não toca:** código do app, salvo correção de defeito achado aqui.
**Testes do ticket:** `v51.py`, `v50.py`, `v2.py`, `segundo_plano.py` e as capturas

- [x] Um teste real roda Transcrever → AI (Múltipla escolha) → Clicar em `{opção}` na janela-alvo e confere o clique.
- [x] O teste real roda os modos com o motor de verdade e mostra o acerto; só falha por defeito, não por resposta errada.
- [x] As imagens de `TESTE-PARA-AI-OCR/` rodam pelo app no 9B e no 4B, e o acerto fica anotado aqui.
- [x] O gpt-oss-20b é baixado e roda ao menos uma vez; tempo e memória ficam anotados aqui.
- [x] Nenhum processo do motor sobra depois de sair do app, nem depois de encerrá-lo à força.
- [x] As capturas novas, no escuro e no claro, passam pelo checklist do §5 do DESIGN.md.
- [x] A suíte inteira, `v50.py`, `v2.py` e `segundo_plano.py` passam.

## Comments

Medido em 26/12/2026 num PC com 16 GB de memória e placa de 8 GB, com um jogo aberto, sem raciocínio (gpt-oss-20b no Baixo). Teste: `v51_modelos.py`. Uma rodada por modelo; as respostas variam entre rodadas.

| Modelo | 16 imagens | 7 casos dos outros modos | Tempo por pergunta | Memória do motor |
|---|---|---|---|---|
| Qwen3.5 9B | 6 certas, 9 dúvidas, 1 dúvida correta | 5 certas, 2 dúvidas corretas | 10 a 18 s | 5,3 GB |
| Qwen3.5 4B | 2 certas, 13 dúvidas, 1 dúvida correta | 4 certas, 1 dúvida, 2 dúvidas corretas | 3 a 8 s | 3,7 GB |
| gpt-oss-20b | 9 certas, 6 dúvidas, 1 dúvida correta | 4 certas, 1 dúvida, 2 dúvidas corretas | 6 a 30 s | 7,1 GB, com 0,3 GB livres no PC |

- Nenhuma resposta errada. A primeira pergunta demora mais, até 44 s, porque abre o modelo. `boss.png` ficou de fora. São as imagens usadas para ajustar o contexto: falta medir com prints novos, como a spec pede antes de publicar.
- A dúvida do 4B e do gpt-oss-20b nos outros modos era a data copiada com a hora do recibo. Corrigido depois da medição: a data e a hora copiadas juntas agora valem.
- O gpt-oss-20b acertou mais que o 9B. O 9B continua o recomendado, por deixar memória para os outros programas, e as descrições dos dois na tela mudaram.
- O teto do raciocínio funciona no gpt-oss-20b, conferido no Alto com um teto de 100 tokens. Ele escreve uns 13 tokens por segundo: no Alto, uma resposta longa passou de 280 s, perto do prazo mínimo de 5 minutos.
- Testes reais que passaram: `v51.py`, `v50.py`, `v2.py` e `segundo_plano.py`.
