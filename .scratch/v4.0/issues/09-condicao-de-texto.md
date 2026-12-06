# 09: Condição de texto (OCR)

**What to build:** a condição de texto lê a tela inteira ou uma área marcada com o OCR do Windows (ADR 0005) e é verdadeira se o texto aparece, sem diferenciar maiúsculas.

**Blocked by:** 05, 06

**Status:** done

**Classificação:** Opus inline (integração com o WinRT; avisar o usuário antes de adicionar qualquer pacote)

**Toca:** `clicker_bot/dispositivo.py` (ler texto de uma área), dispositivo falso, avaliação de condições em `clicker_bot/app.py`, painel de condição na página do editor, `requirements.txt` e `empacotar.py` se precisar de pacote, `tests/`, `testes_reais/`.
**Não toca:** outras condições.

- [x] A condição tem o texto procurado e, opcional, uma área marcada; sem área, lê a tela inteira.
- [x] É verdadeira quando o texto lido contém o procurado, sem diferenciar maiúsculas nem espaços extras.
- [x] Sem o idioma do OCR no Windows, a condição falha: a execução para com o motivo no histórico e na notificação, e "Testar agora" mostra o motivo.
- [x] "Testar agora" funciona com a condição de texto.
- [x] O instalador continua funcionando (o `empacotar.py` gera o `.exe` e o OCR roda nele).
- [x] Teste real (avisado antes): o OCR acha um texto conhecido na tela.

## Comments

- Fechado no commit 84a9421 (Opus inline). Formato: `{"tipo":"texto","texto","onde":"tela"|"area","x","y","largura","altura","negar"}` (área só com "area", que entra na resolução do fluxo). Sem pacote novo: `Dispositivo.ler_texto(area)` salva o PNG e roda o Windows.Media.Ocr pelo `powershell -EncodedCommand` (sem janela, cerca de 0,5 a 1 s por leitura); sem idioma, lança `SemOcr` com o motivo. `empacotar.py` gerou o instalador, e o OCR rodou num `.exe` `--windowed` do PyInstaller. Teste real `testes_reais/ocr.py` sem falhas; `v2.py` sem falhas; suíte 1648 passed.
- Limite visto no teste real: na tela inteira, o OCR do Windows pode juntar linhas de janelas diferentes em outra ordem, então uma frase longa pode não aparecer inteira; com área marcada, a leitura é limpa.
