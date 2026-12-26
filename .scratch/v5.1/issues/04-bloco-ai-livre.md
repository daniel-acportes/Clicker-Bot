# 04: Bloco AI no modo Livre

**What to build:** o bloco AI lê uma variável de texto, segue o contexto e preenche variáveis de texto, do editor ao histórico, com uma resposta só. Spec: `.scratch/v5.1/spec.md`, histórias 6 a 12, 14 a 17, 25 (só texto), 26, 32 e 44.

**Blocked by:** 01, 02

**Status:** ready-for-agent

**Marca:** opus (integração com o motor e bloco novo com ramos), design

**Toca:** `motor.py` (pergunta com instrução, esquema e sem imagem), `regras.py`, `execucao.py`, conferência antes do primeiro clique, agendamentos, `historico.py`, `FILAS` no Python e no JS, torre, painel e cartão, motor falso.
**Não toca:** comparar respostas (05), outros tipos (06), outros modos.
**Testes do ticket:** `test_ai.py` e `test_tela_editor_ai.py` (novos), `test_motor.py`, `test_fluxo_em_blocos.py`, `test_fluxo_dentro.py`, `test_exportar.py`, `test_tela_editor_desfazer.py`, `test_tela_editor_selecao.py`

- [ ] O item AI fica na torre logo abaixo de Gravações e adiciona o bloco com os ramos RESPONDEU e EM DÚVIDA, em que se encaixam blocos.
- [ ] Mover, desfazer, selecionar, duplicar, exportar, importar e renomear variável alcançam o bloco e os dois ramos.
- [ ] O painel escolhe a variável lida, o contexto, e as variáveis que recebem a resposta com a descrição de cada uma; só variáveis de texto de regra fixa podem receber.
- [ ] O Livre mostra um exemplo preenchido que some ao começar a escrever.
- [ ] O contexto vai como instrução e o texto lido como dado, separados; um texto lido que dá ordens não muda a forma da resposta.
- [ ] A resposta segue o esquema com `motivo` primeiro, as respostas depois e `faltam_dados` no fim.
- [ ] Com `faltam_dados`, resposta fora do esquema ou prazo esgotado, segue por EM DÚVIDA e nenhuma variável muda.
- [ ] O prazo vai de 5 a 30 minutos; o bloco seguinte começa assim que a resposta chega.
- [ ] Parar interrompe em menos de 1 s; avançar encerra o bloco e segue, com as variáveis como estavam.
- [ ] O motor que não abre ou fecha no meio para a execução com o motivo.
- [ ] Transcrever e AI no mesmo fluxo trocam de modelo no motor sem sobrar processo.
- [ ] Sem modelo baixado, adicionar o bloco avisa e leva à tela de download sem perder o fluxo; executar é recusado antes do primeiro clique, também em fluxo de dentro e em agendamento.
- [ ] Trocar o modelo em uso não muda nem invalida o fluxo.
- [ ] O cartão mostra o que lê e o que preenche; o histórico mostra o ramo e a resposta.
- [ ] Um contexto e um texto longos demais para o modelo são recusados ou cortados com aviso, nunca em silêncio; o limite escolhido fica anotado aqui.
- [ ] Uma execução real com o motor e um modelo de verdade é feita neste ticket e anotada aqui.
