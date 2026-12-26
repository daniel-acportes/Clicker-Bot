# 06: Transcrever a tela inteira

**What to build:** a ação Transcrever lê a tela inteira com o transcritor e guarda o texto numa variável, do editor ao histórico. Spec: `.scratch/v5.0/spec.md`, histórias 1, 6 a 15, 22 a 27, 40 a 42 e 53.

**Blocked by:** 05

**Status:** done

**Marca:** opus (integração com o motor)

**Toca:** módulo novo do motor (abrir, perguntar, fechar); validação em `regras.py`; execução, conferência antes do primeiro clique e agendamentos; painel, cartão e aviso no editor; motor falso em `tests/conftest.py`.
**Não toca:** OCR do Windows, condição de texto, "Clicar em", área e print temporário (07).
**Testes do ticket:** `test_motor.py`, `test_transcrever.py` e `test_tela_editor_transcrever.py` (novos), `test_executar_fluxo.py`, `test_fluxo_dentro.py`, `test_agendamentos.py`

- [x] Executar guarda o texto na variável, com quebras de linha; o bloco seguinte começa assim que ele chega.
- [x] `\(5^{2} \times 3\)` vira `5² × 3`; textos sem LaTeX, inclusive com `$` de dinheiro, ficam intactos.
- [x] Só dá para escolher como destino uma variável de texto de regra fixa.
- [x] O prazo começa em 5 minutos e vai até 30; ao acabar, a execução para com o motivo.
- [x] Parar interrompe a leitura em menos de 1 s; avançar a encerra e segue, com a variável como estava.
- [x] Tela sem texto deixa a variável vazia; acima de 20.000 caracteres, corta e avisa no histórico.
- [x] Sem o transcritor, adicionar a ação avisa e leva à tela de download, sem perder o fluxo aberto; executar é recusado antes do primeiro clique, também em fluxo de dentro e em agendamento.
- [x] O motor abre no primeiro uso, serve às leituras seguintes e fecha no fim da execução, inclusive com erro ou parada.
- [x] O processo do motor não sobrevive ao app, nem se o app for encerrado à força.
- [x] O servidor escuta só em 127.0.0.1, em porta livre, com chave sorteada; um pedido sem a chave é recusado.
- [x] O motor que não abre ou fecha no meio para a execução com um motivo claro.
- [x] Renomear a variável a troca na ação; exportar, importar e duplicar funcionam.
- [x] O cartão mostra o que é lido e o destino; o histórico mostra o começo do texto.

## Comments

2026-12-25, medido na RX 6600 com o motor e o transcritor de verdade: parar interrompe em até 0,23 s, abrindo, carregando ou lendo; a primeira leitura leva 4,8 s com o carregamento, e uma tela de 1920×1080, 19,2 s. Uma tela sem texto devolve vazio. Interromper fecha o motor: a leitura seguinte o abre de novo.

Corrigido junto, do ticket 05: o evento "modelos" trazia a janela para a frente a cada 1% do download (`__main__.py`). Falta conferir com a janela de verdade, no 08.
