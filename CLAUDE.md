Toda decisão visual e de interação segue o DESIGN.md na raiz. Releia-o e abra as imagens de design-ref/ antes de criar ou alterar qualquer tela, e rode o checklist do §5 antes de entregar.

## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/`. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default triage labels, unchanged. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Revisão

Quem revisa um ticket ou uma branch lê o `CODING_STANDARDS.md` da raiz e confere o código contra ele.

## Abrir e testar

Comandos na raiz do projeto:

- Clone novo: `python -m venv .venv`, `.venv\Scripts\python -m pip install -r requirements.txt` e `git config core.hooksPath .githooks`. O último ativa os hooks: cada commit roda só os testes ligados a ele, e o push da `main` roda a suíte inteira.
- Abrir o app: `.venv\Scripts\python -m clicker_bot`
- Suíte: `.venv\Scripts\python -m pytest -q -n 4`. Usa um dispositivo falso e o Edge sem janela. Rode-a inteira antes de juntar uma branch na `main`.
- Prints das telas principais, no escuro e no claro, em `capturas/`: `.venv\Scripts\python -m pytest -q -n 4 tests/capturas.py`. Tela nova entra na lista `TELAS` desse arquivo, e janela nova, também em `JANELAS`.
- Subagentes que alteram código: cada um na própria worktree, criada da branch atual com `git worktree add .worktrees/<ticket> -b <ticket>`. Passe a ele esse caminho e o `.venv` da pasta principal (`..\..\.venv\Scripts\python`). Junte a branch dele e remova a worktree ao fechar o ticket. Se o `git worktree remove` der "Permission denied", apague `.worktrees\<ticket>` e `.git\worktrees\<ticket>` com `Remove-Item -Recurse -Force` e rode `git worktree prune`.
- Testes reais: `.venv\Scripts\python testes_reais\segurar.py` (ou `v2.py`, `segundo_plano.py`, `agendar.py`, `fotos.py`, `avancar.py`, `real03.py`, `real06.py`, `editor.py`, `marcar.py`, `ocr.py`, `resolucao.py`, `clicar_em_texto.py`, `v41.py`, `v42.py`, `v43.py`, `v44.py`, `v50.py`, `v51.py`). Só eles conferem a janela de verdade: rode `v2.py` ao mudar `clicker_bot/ui/`, `v2.py` e `segundo_plano.py` ao mudar `__main__.py`, e os dois sempre antes de juntar uma branch na `main`. **Eles mexem no mouse e no teclado de verdade**: avise o usuário antes. O app precisa estar fechado antes de começar, porque ele só aceita uma cópia: feche-o com `.venv\Scripts\python -m clicker_bot --sair`, o mesmo que o "Sair" do ícone perto do relógio (o × só esconde a janela). Só começam depois de 15 s sem ninguém usar o PC. E abortam se um clique fosse cair fora do app, do alvo ou da bandeja (a lista fica em `NOSSAS`, em `testes_reais/lib.py`): janela nova que o teste clica entra nela.
- Acerto dos modelos do bloco AI: `.venv\Scripts\python testes_reais\v51_modelos.py [modelo...]`. Não mexe no mouse; ocupa a memória e a placa de vídeo por minutos. Rode-o ao mudar a pergunta, a conferência ou um modelo.
- Ticket que baixa algo ou usa um programa externo só fecha depois de uma execução real: o teste real dele é escrito e rodado no próprio ticket, não no último.
- Instalador, em `dist/`: `.venv\Scripts\python empacotar.py` (precisa do Inno Setup 6). Depois dele, `testes_reais\instalado.py` confere instalar por cima e desinstalar, e `testes_reais\atualizar.py`, o botão de atualizar.
- Publicar no GitHub, **só quando o usuário mandar**: aumente `VERSAO` em `clicker_bot/__init__.py`, guarde em `tests/fluxos_antigos/<versão>.json` um fluxo com os blocos e campos novos dela, faça o commit e o push, e rode `.venv\Scripts\python publicar.py`.
