# 03: "Clicar em" com variável

**What to build:** o texto do "Clicar em" aceita `{variável}`, para clicar no que outro bloco descobriu. Spec: `.scratch/v5.1/spec.md`, histórias 40.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Toca:** validação em `regras.py`, execução do "Clicar em" um texto, o campo no painel, renomear e apagar variável.
**Não toca:** OCR, "Clicar em" uma imagem, bloco AI.
**Testes do ticket:** `test_clicar_em_texto.py`, `test_tela_editor_clicar_em_texto.py`, `test_variaveis.py`

- [ ] `{variável}` no texto procurado é trocada pelo valor na hora de clicar, no formato da variável.
- [ ] Digitar `{` abre a lista de variáveis que já existe no Digitar texto.
- [ ] O texto montado vazio ou com mais de 200 caracteres para a execução, com o motivo.
- [ ] Salvar recusa uma variável que não existe; renomear a variável a troca aqui, e apagar uma em uso é tratado como nas outras ações.
- [ ] Fluxos antigos com `{` ou `}` no texto procurado continuam abrindo e procurando o mesmo texto, ou são recusados com um motivo que diz como corrigir; o caso escolhido fica anotado aqui.
- [ ] O histórico mostra o texto procurado já com o valor.
