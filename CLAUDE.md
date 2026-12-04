Toda decisão visual e de interação segue o DESIGN.md na raiz. Releia-o e abra as imagens de design-ref/ antes de criar ou alterar qualquer tela, e rode o checklist do §5 antes de entregar.

## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/`. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default triage labels, unchanged. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Abrir e testar

Comandos na raiz do projeto:

- Clone novo: `python -m venv .venv`, `.venv\Scripts\python -m pip install -r requirements.txt` e `git config core.hooksPath .githooks`. O último ativa o hook que roda a suíte a cada commit (cerca de 1 minuto) e recusa o commit se ela falhar.
- Abrir o app: `.venv\Scripts\python -m clicker_bot`
- Suíte: `.venv\Scripts\python -m pytest -q -n 4`. Usa um dispositivo falso e o Edge sem janela.
- Prints das telas principais, no escuro e no claro, em `capturas/`: `.venv\Scripts\python -m pytest -q -n 4 tests/capturas.py`. Tela nova entra na lista `TELAS` desse arquivo.
- Testes reais: `.venv\Scripts\python testes_reais\segurar.py` (ou `v2.py`, `segundo_plano.py`, `agendar.py`, `fotos.py`, `avancar.py`, `real03.py`, `real06.py`). Só eles conferem a janela de verdade: rode `v2.py` e `segundo_plano.py` ao mudar `__main__.py` e sempre antes de juntar uma branch na `main`. **Eles mexem no mouse e no teclado de verdade**: avise o usuário antes e feche o app pelo "Sair" do ícone perto do relógio (o × só esconde a janela). Só começam depois de 15 s sem ninguém usar o PC.
- Instalador, em `dist/`: `.venv\Scripts\python empacotar.py` (precisa do Inno Setup 6). Depois dele, `testes_reais\instalado.py` confere instalar por cima e desinstalar, e `testes_reais\atualizar.py`, o botão de atualizar.
- Publicar no GitHub, **só quando o usuário mandar**: aumente `VERSAO` em `clicker_bot/__init__.py`, faça o commit e o push, e rode `.venv\Scripts\python publicar.py`.
