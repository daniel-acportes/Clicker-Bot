# 05: Ação "Clicar em" texto

**What to build:** a ação "Clicar em", no modo texto, lê a tela ou uma área com o OCR do Windows e clica no centro do texto achado. Spec: histórias 3, 10, 12, 13, 17.

**Blocked by:** 04

**Status:** done

**Classificação:** Opus inline (integração com o WinRT)

**Toca:** `clicker_bot/dispositivo.py` (OCR com palavras e posições), dispositivo falso, ação "Clicar em" em `clicker_bot/app.py`, painel do editor, `tests/`, `testes_reais/`.
**Não toca:** condição de texto (continua igual, pode reusar a leitura), bloco Fluxo, exportação.

- [x] O dispositivo lê as linhas de uma área (ou da tela inteira) com o retângulo de cada palavra, em pixels da tela.
- [x] No modo texto: texto procurado (até 200 caracteres) e tela inteira ou área marcada; botão, duplo e prazo como no modo imagem.
- [x] Clica no centro do retângulo das palavras que formam a primeira ocorrência, em ordem de leitura, numa linha só, sem diferenciar maiúsculas nem espaços extras.
- [x] Sem achar no prazo, para com "não achou o texto …"; sem o idioma do OCR, para com o motivo de hoje.
- [x] O cartão mostra "Clicar em "texto" na tela" ou "… na área em X, Y".
- [x] Teste real: o OCR acha um texto conhecido numa janela e o clique cai nele.

## Comments

- Fechado no commit "Fecha o ticket 05" (Opus inline na v4.1). Bloco `{"tipo":"clicar_em","modo":"texto","texto","onde":"tela"|"area",[x,y,largura,altura],"botao","duplo","prazo"}`: `clicar_em_valido` aceita os campos da condição de texto (`texto_valido`) no modo texto; a mensagem de incompleto cobre os dois modos. Só o modo imagem e o texto em área marcada entram na resolução do fluxo (`marcada_na_tela` passou a valer para o "Clicar em"; `temPontos` do editor igual), e só o modo imagem tem referência.
- Dispositivo: `ler_linhas(area)` devolve as linhas do OCR, cada uma a lista de palavras `(texto, x, y, largura, altura)` em pixels da tela (o script do PowerShell imprime as palavras de `OcrResult.Lines`/`Words` com o `BoundingRect`); `ler_texto` passou a juntar essas linhas, e a condição de texto segue igual (`testes_reais/ocr.py` sem falhas). Falso: `dispositivo.linhas`.
- `achar_texto(linhas, texto)` em `app.py`: primeira linha (na ordem do OCR) que contém o texto sem maiúsculas nem espaços extras; clica no centro do retângulo das palavras que tocam o trecho. `_acao_clicar_em` procura imagem ou texto no mesmo laço; sem achar: "não achou o texto “X” na tela/na área em X, Y em N s"; sem idioma, `SemOcr` como na condição.
- Painel: chip "Procurar texto" ligado; campo "Texto a procurar" (200), chips Tela inteira/Área marcada, a área de procura só aparece na imagem ou na área; trocar de modo mantém botão, duplo e prazo. Cartão: `Clicar em "X" na tela` / `… na área em X, Y`. Tela `editor-clicar-em-texto` em `tests/capturas.py`.
- Testes: `tests/test_clicar_em_texto.py` (26), `tests/test_tela_editor_clicar_em_texto.py` (5); em `test_tela_editor_clicar_em.py` o chip "Procurar texto" passou de desabilitado a habilitado (era o placeholder do ticket 04). Teste real novo `testes_reais/clicar_em_texto.py` (janela ALVO-TEXTO, em `NOSSAS`): área, tela inteira e sem achar, sem falhas; `v2.py` sem falhas. Suíte 2138 passed.
