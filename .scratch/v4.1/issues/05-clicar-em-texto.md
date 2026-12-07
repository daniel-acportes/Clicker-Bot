# 05: Ação "Clicar em" texto

**What to build:** a ação "Clicar em", no modo texto, lê a tela ou uma área com o OCR do Windows e clica no centro do texto achado. Spec: histórias 3, 10, 12, 13, 17.

**Blocked by:** 04

**Status:** ready-for-agent

**Classificação:** Opus inline (integração com o WinRT)

**Toca:** `clicker_bot/dispositivo.py` (OCR com palavras e posições), dispositivo falso, ação "Clicar em" em `clicker_bot/app.py`, painel do editor, `tests/`, `testes_reais/`.
**Não toca:** condição de texto (continua igual, pode reusar a leitura), bloco Fluxo, exportação.

- [ ] O dispositivo lê as linhas de uma área (ou da tela inteira) com o retângulo de cada palavra, em pixels da tela.
- [ ] No modo texto: texto procurado (até 200 caracteres) e tela inteira ou área marcada; botão, duplo e prazo como no modo imagem.
- [ ] Clica no centro do retângulo das palavras que formam a primeira ocorrência, em ordem de leitura, numa linha só, sem diferenciar maiúsculas nem espaços extras.
- [ ] Sem achar no prazo, para com "não achou o texto …"; sem o idioma do OCR, para com o motivo de hoje.
- [ ] O cartão mostra "Clicar em "texto" na tela" ou "… na área em X, Y".
- [ ] Teste real: o OCR acha um texto conhecido numa janela e o clique cai nele.
