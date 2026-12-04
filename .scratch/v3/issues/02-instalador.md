# 02: Instalador

**What to build:** um instalador que põe o app em um PC sem Python, com ícone próprio e início junto com o Windows.

**Blocked by:** 01

**Status:** resolved

**Classificação:** Opus inline (empacotamento)

**Toca:** `clicker_bot/__main__.py`, `clicker_bot/__init__.py` (número da versão), script de empacotamento, ícone, `.gitignore`, `CLAUDE.md`.
**Não toca:** `clicker_bot/ui/`, regras do `App`.

- [x] Um comando gera o instalador a partir do repositório.
- [x] Instala sem senha de administrador e cria o atalho no menu Iniciar. O app abre sem janela preta, com ícone próprio.
- [x] O app instalado guarda os dados na pasta de dados do usuário. Pelo código-fonte, continua usando a raiz do repositório.
- [x] O app instalado inicia com o Windows, escondido. O menu do ícone perto do relógio desliga e religa isso.
- [x] Reinstalar por cima mantém os dados. Desinstalar tira o início com o Windows e mantém os dados.
- [x] O Defender não acusa o instalador nem a pasta instalada.
- [x] Teste real: instalar neste PC, copiar as gravações, os fluxos e os ajustes atuais do usuário, sem apagar os originais, e executar uma gravação.

## Comments

Do teste de 2026-12-04, em pasta temporária:

- O Inno Setup 6.7.3 já está instalado, por usuário: `%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe`. O PyInstaller ainda não está no `.venv`.
- Empacotou sem erro com `pyinstaller --windowed --name Clicker --paths <raiz> --hidden-import clicker_bot.__main__ --add-data "<raiz>/clicker_bot/ui;clicker_bot/ui" entrada.py`. O `entrada.py` importa `clicker_bot.app` e `clicker_bot.dispositivo` e roda `runpy.run_module("clicker_bot", run_name="__main__")`.
- Não testado: abrir o app completo como .exe. Dentro dele, `RAIZ` aponta para a pasta interna do programa.

- 2026-12-04: o teste real (`testes_reais/instalado.py`) passou. Os dados atuais foram copiados para a pasta de dados do app instalado, sem apagar os originais. A gravação executada foi uma de teste: as do usuário mandam mensagens de verdade.
