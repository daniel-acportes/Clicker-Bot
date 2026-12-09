# 01: Escrita segura no disco, "Iniciar com o Windows" honesto e uma só forma de trazer a janela

**What to build:** os itens 1, 2 e 5 da auditoria (`.scratch/auditoria/auditoria-2026-12-09.md`).

**Blocked by:** None (can start immediately).

**Status:** done

**Toca:** `clicker_bot/app.py` (`escrever_json`), `clicker_bot/__main__.py`.
**Não toca:** `clicker_bot/ui/`, o resto da `App`.
**Testes:** a suíte inteira; os testes reais `v2.py` e `segundo_plano.py`, porque muda o `__main__.py`.

- [x] `escrever_json` força os dados para o disco (`flush` e `fsync`) antes de trocar o arquivo. Uma queda de energia logo depois de salvar não deixa mais o arquivo cheio de zeros.
- [x] O item "Iniciar com o Windows" sai desmarcado quando o Gerenciador de Tarefas desativou o app. O "desativado" fica em `Explorer\StartupApproved\Run`, e o primeiro byte do valor é ímpar (`03`; ativado é `02`).
- [x] Marcar o item apaga esse "desativado", e o app volta a abrir com o Windows.
- [x] Desmarcar não quebra quando o valor em `Run` já foi apagado por fora.
- [x] `abrir(j)` traz qualquer janela para a frente; `gerir_editor("trazer"/"mostrar")` usa ele em vez de repetir a sequência.

## Comments
