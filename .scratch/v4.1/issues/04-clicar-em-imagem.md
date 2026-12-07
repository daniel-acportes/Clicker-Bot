# 04: Ação "Clicar em" imagem

**What to build:** a ação "Clicar em", no modo imagem, procura um print de referência numa área marcada e clica no centro do que achou, esperando até o prazo. Spec: histórias 1, 2, 4 a 11, 13 a 16.

**Blocked by:** 03

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e tdd)

**Toca:** `clicker_bot/app.py` (ação, execução, resolução, imagens de referência), página do editor (torre de ações e painel), `tests/`.
**Não toca:** `clicker_bot/dispositivo.py` (a busca já existe pelo ticket 03), OCR, bloco Fluxo, exportação além de levar a imagem de referência da ação.

- [ ] A torre de ações oferece "Clicar em", com ícone próprio, ao lado do Clique; o painel escolhe texto ou imagem (o texto chega no ticket 05).
- [ ] No modo imagem: área marcada, print de referência tirado no editor, semelhança mínima (1 a 100 %, mesmo padrão da condição de imagem), botão (esquerdo, direito, meio), simples ou duplo, prazo de 0 a 3600 s (padrão 10).
- [ ] Executar clica no centro da melhor ocorrência, com o botão e o duplo escolhidos, e registra o clique no histórico.
- [ ] Sem achar, a ação procura de novo no máximo duas vezes por segundo até o prazo; prazo 0 procura uma vez; interromper e avançar cortam a espera.
- [ ] Sem achar no prazo, a execução para com o motivo "não achou …" no histórico e na notificação.
- [ ] A área entra na resolução do fluxo como o ponto do Clique; a imagem de referência segue as regras das outras (pasta do fluxo, renomeada, apagada e exportada com ele).
- [ ] Salvar recusa a ação incompleta, com o motivo; o cartão mostra "Clicar na imagem na área em X, Y".
