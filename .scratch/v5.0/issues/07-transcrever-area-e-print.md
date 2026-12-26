# 07: Transcrever uma área ou um print temporário

**What to build:** Transcrever também lê uma área marcada, ou um print temporário inteiro ou em parte. Spec: `.scratch/v5.0/spec.md`, histórias 2 a 5 e 16.

**Blocked by:** 06

**Status:** ready-for-agent

**Toca:** validação e temporários em `regras.py`; recorte em `dispositivo.py` e no dispositivo falso; painel e marcação da área no editor.
**Não toca:** módulo do motor, telas de download, condições.
**Testes do ticket:** `test_transcrever.py`, `test_print_temporario.py`, `test_tela_editor_transcrever.py`, `test_tela_marcar.py`, `test_outra_resolucao.py`

- [ ] O painel oferece Tela inteira, Área e Print temporário; no print, a área é opcional.
- [ ] Marcar a área usa a mesma janela das outras ações.
- [ ] Só a área escolhida chega ao transcritor, inclusive com origem negativa (dois monitores).
- [ ] Salvar recusa um print temporário que nenhuma ação do fluxo tira; executar antes de ele existir para com o motivo que já existe.
- [ ] A área marcada segue a resolução do fluxo, como a condição de texto; ler um print não troca a resolução.
- [ ] O cartão diz a área ou o nome do print.
