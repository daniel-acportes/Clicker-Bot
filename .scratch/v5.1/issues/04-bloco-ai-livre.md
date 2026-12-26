# 04: Bloco AI no modo Livre

**What to build:** o bloco AI lê uma variável de texto, segue o contexto e preenche variáveis de texto, do editor ao histórico, com uma resposta só. Spec: `.scratch/v5.1/spec.md`, histórias 6 a 12, 14 a 17, 25 (só texto), 26, 32 e 44.

**Blocked by:** 01, 02

**Status:** done

**Marca:** opus (integração com o motor e bloco novo com ramos), design

**Toca:** `motor.py` (pergunta com instrução, esquema e sem imagem), `regras.py`, `execucao.py`, conferência antes do primeiro clique, agendamentos, `historico.py`, `FILAS` no Python e no JS, torre, painel e cartão, motor falso.
**Não toca:** comparar respostas (05), outros tipos (06), outros modos.
**Testes do ticket:** `test_ai.py` e `test_tela_editor_ai.py` (novos), `test_motor.py`, `test_fluxo_em_blocos.py`, `test_fluxo_dentro.py`, `test_exportar.py`, `test_tela_editor_desfazer.py`, `test_tela_editor_selecao.py`

- [x] O item AI fica na torre logo abaixo de Gravações e adiciona o bloco com os ramos RESPONDEU e EM DÚVIDA, em que se encaixam blocos.
- [x] Mover, desfazer, selecionar, duplicar, exportar, importar e renomear variável alcançam o bloco e os dois ramos.
- [x] O painel escolhe a variável lida, o contexto, e as variáveis que recebem a resposta com a descrição de cada uma; só variáveis de texto de regra fixa podem receber.
- [x] O Livre mostra um exemplo preenchido que some ao começar a escrever.
- [x] O contexto vai como instrução e o texto lido como dado, separados; um texto lido que dá ordens não muda a forma da resposta.
- [x] A resposta segue o esquema com `motivo` primeiro, as respostas depois e `faltam_dados` no fim.
- [x] Com `faltam_dados`, resposta fora do esquema ou prazo esgotado, segue por EM DÚVIDA e nenhuma variável muda.
- [x] O prazo vai de 5 a 30 minutos; o bloco seguinte começa assim que a resposta chega.
- [x] Parar interrompe em menos de 1 s; avançar encerra o bloco e segue, com as variáveis como estavam.
- [x] O motor que não abre ou fecha no meio para a execução com o motivo.
- [x] Transcrever e AI no mesmo fluxo trocam de modelo no motor sem sobrar processo.
- [x] Sem modelo baixado, adicionar o bloco avisa e leva à tela de download sem perder o fluxo; executar é recusado antes do primeiro clique, também em fluxo de dentro e em agendamento.
- [x] Trocar o modelo em uso não muda nem invalida o fluxo.
- [x] O cartão mostra o que lê e o que preenche; o histórico mostra o ramo e a resposta.
- [x] Um contexto e um texto longos demais para o modelo são recusados ou cortados com aviso, nunca em silêncio; o limite escolhido fica anotado aqui.
- [x] Uma execução real com o motor e um modelo de verdade é feita neste ticket e anotada aqui.

## Comments

- Limites: contexto de até 4.000 caracteres (salvar recusa mais); texto lido de até 12.000 (acima disso, ou vazio, segue por EM DÚVIDA sem perguntar, com o motivo no histórico); de 1 a 10 respostas; descrição de até 200. O motor abre com 12.288 tokens por resposta, 3 respostas. O que ainda assim não couber também vai para EM DÚVIDA.
- Medido na RX 6600, com três respostas juntas (`n: 3`, que lê o texto uma vez só): recibo curto, 9B 14 s e 4B 3 s, mais 9 a 12 s e 7 s para abrir; texto de 12.000 caracteres cheio de números (9.283 tokens), 9B 98 s e 4B 34 s. Com 16.384 tokens por resposta, o 9B levou 16,6 s no recibo curto; com 8.192, 11 s, mas o texto longo não coube.
- A instrução pede "texto simples" e o texto lido vai entre marcas. Sem isso, o valor do recibo voltava vazio no 9B ou como JSON no 4B. Uma ordem dentro do texto não muda a forma, mas pode mudar o conteúdo de uma das respostas: é a conferência do 05 que a barra.
- Execução real: `Transcrever → AI → AI → Transcrever` com uma imagem de `TESTE-PARA-AI-OCR` e o 4B, 48 s, dois ramos EM DÚVIDA certos e nenhum processo sobrando.
