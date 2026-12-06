# 04: Ações sem ponto

**What to build:** a categoria Ações do "+" oferece combinação de teclas, digitar texto, esperar, rolar e print guardado. Cada uma se configura no painel lateral e é executada no fluxo.

**Blocked by:** 02

**Status:** done

**Classificação:** Delegável (Sonnet, com Ponytail e `tdd`)

**Toca:** execução de blocos em `clicker_bot/app.py`, `clicker_bot/dispositivo.py` (digitar Unicode, rolar), dispositivo falso em `tests/conftest.py`, a página do editor, `tests/`.
**Não toca:** histórico (só a pasta de prints, fora dele), agendamentos, janela principal.

- [x] Combinação de teclas: escolhida apertando as teclas pela mesma escolha de atalho que já existe; ao executar, o dispositivo recebe o aperto e a soltura na ordem certa.
- [x] Digitar texto: o dispositivo recebe o texto inteiro, incluindo acentos e "ç", sem depender do layout do teclado.
- [x] Esperar N segundos (com décimos): a execução espera pelo relógio do dispositivo; o atalho de avançar encerra a espera e segue para o bloco seguinte; o de parar interrompe.
- [x] Rolar: para cima ou para baixo, N cliques da roda, onde o cursor estiver.
- [x] Print guardado: grava `Documentos\Clicker-Bot\Prints\<fluxo>\AAAA-MM-DD HH-MM-SS.png` (no teste, numa pasta temporária); limpar o histórico não apaga a pasta; renomear o fluxo não move prints antigos.
- [x] Os cartões mostram um resumo de cada ação ("Ctrl+C", "Digitar 'Olá'", "Esperar 2,5 s"...), e salvar recusa uma ação incompleta, destacando-a.
- [x] Um fluxo com ações e sem decisão, laço ou variável mantém o ponto de parada; o popup diz "Continuar do bloco N de M".

## Comments

- Fechado no commit 218d30c (subagente Sonnet, Ponytail + tdd). Tipos de ação: `teclas`, `texto`, `esperar`, `rolar`, `print` (validados por `ACOES` em `app.py`). Dispositivo: etapa `roda` (rola sem mover o cursor), `guardar_print`, `documentos()`. Evento "ponto" ganha `blocos: true` quando há bloco que não é gravação. Suíte 1340 passed; `v2.py` sem falhas. Digitar Unicode, teclas e roda de verdade ficam para o teste real do ticket 05.
