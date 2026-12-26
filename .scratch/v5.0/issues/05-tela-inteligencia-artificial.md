# 05: Tela Inteligência artificial e o download do transcritor

**What to build:** uma tela para baixar, acompanhar, cancelar e apagar o motor e o transcritor. Spec: `.scratch/v5.0/spec.md`, histórias 17 a 21 e 28.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Marca:** design

**Toca:** módulo novo do catálogo e dos downloads, com base em `atualizacao.py`; API do App; tela nova na janela principal; `instalador.iss`; `.gitignore`.
**Não toca:** editor, execução, abrir o motor, modelos do bloco AI.
**Testes do ticket:** `test_modelos.py` e `test_tela_inteligencia_artificial.py` (novos), `test_atualizacao.py`

- [ ] A tela mostra o transcritor, o que ele faz, o tamanho do download e o estado: não baixado, baixando, pronto ou com erro.
- [ ] Baixar traz o motor e o transcritor num pedido só, com um progresso só, e não trava o resto do app.
- [ ] Cancelar, perder a internet ou fechar o app no meio deixa o parcial; baixar de novo continua de onde parou, e recomeça se o servidor não aceitar continuar.
- [ ] Um arquivo com SHA-256 diferente é apagado, com o motivo; ele nunca aparece como pronto.
- [ ] O pacote do motor só é extraído depois de conferido, e uma entrada que sairia da pasta é recusada.
- [ ] Falta de espaço é avisada antes de começar.
- [ ] Apagar pede confirmação, mostra o espaço liberado e é recusado durante uma execução.
- [ ] O catálogo usa endereços com revisão fixa: motor b13714 (Vulkan, x64) e PaddleOCR-VL 1.8.
- [ ] Desinstalar o app apaga a pasta dos modelos; instalar uma versão nova por cima a mantém.
- [ ] Capturas novas: vazia, baixando, pronta e com erro.
