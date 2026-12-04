# 11: Tela do histórico

**What to build:** a aba "Histórico", em que o usuário acha uma execução e vê as fotos uma a uma ou como vídeo.

**Blocked by:** 10

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** `clicker_bot/ui/`, leitura do histórico no `App`, `tests/`.
**Não toca:** como as fotos são tiradas e apagadas.

- [ ] A aba lista as execuções, da mais recente para a mais antiga, com nome, data, duração e resultado. As que deram errado se destacam.
- [ ] Abrir uma mostra as fotos em ordem, com barra de tempo, setas do teclado e a marca de cada clique.
- [ ] Reproduzir passa as fotos como vídeo, de 1× a 16×, com pausa. A velocidade muda sem recomeçar.
- [ ] Uma execução longa abre sem travar: as fotos são carregadas conforme a necessidade.
- [ ] Uma execução sem fotos, ou com fotos que faltam, diz isso e mostra o resto.
- [ ] A aba desliga e religa as fotos e avisa que elas mostram tudo que está na tela.
- [ ] "Apagar histórico" pede confirmação em tom de perigo.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido, e as telas entram em `tests/capturas.py`.
