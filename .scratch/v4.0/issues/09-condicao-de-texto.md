# 09: Condição de texto (OCR)

**What to build:** a condição de texto lê a tela inteira ou uma área marcada com o OCR do Windows (ADR 0005) e é verdadeira se o texto aparece, sem diferenciar maiúsculas.

**Blocked by:** 05, 06

**Status:** ready-for-agent

**Classificação:** Opus inline (integração com o WinRT; avisar o usuário antes de adicionar qualquer pacote)

**Toca:** `clicker_bot/dispositivo.py` (ler texto de uma área), dispositivo falso, avaliação de condições em `clicker_bot/app.py`, painel de condição na página do editor, `requirements.txt` e `empacotar.py` se precisar de pacote, `tests/`, `testes_reais/`.
**Não toca:** outras condições.

- [ ] A condição tem o texto procurado e, opcional, uma área marcada; sem área, lê a tela inteira.
- [ ] É verdadeira quando o texto lido contém o procurado, sem diferenciar maiúsculas nem espaços extras.
- [ ] Sem o idioma do OCR no Windows, a condição falha: a execução para com o motivo no histórico e na notificação, e "Testar agora" mostra o motivo.
- [ ] "Testar agora" funciona com a condição de texto.
- [ ] O instalador continua funcionando (o `empacotar.py` gera o `.exe` e o OCR roda nele).
- [ ] Teste real (avisado antes): o OCR acha um texto conhecido na tela.
