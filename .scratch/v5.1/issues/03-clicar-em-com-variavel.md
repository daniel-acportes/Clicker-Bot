# 03: "Clicar em" com variável

**What to build:** o texto do "Clicar em" aceita `{variável}`, para clicar no que outro bloco descobriu. Spec: `.scratch/v5.1/spec.md`, histórias 40.

**Blocked by:** None (can start immediately)

**Status:** done

**Toca:** validação em `regras.py`, execução do "Clicar em" um texto, o campo no painel, renomear e apagar variável.
**Não toca:** OCR, "Clicar em" uma imagem, bloco AI.
**Testes do ticket:** `test_clicar_em_texto.py`, `test_tela_editor_clicar_em_texto.py`, `test_variaveis.py`

- [x] `{variável}` no texto procurado é trocada pelo valor na hora de clicar, no formato da variável.
- [x] Digitar `{` abre a lista de variáveis que já existe no Digitar texto.
- [x] O texto montado vazio ou com mais de 200 caracteres para a execução, com o motivo.
- [x] Salvar recusa uma variável que não existe; renomear a variável a troca aqui, e apagar uma em uso é tratado como nas outras ações.
- [x] Fluxos antigos com `{` ou `}` no texto procurado continuam abrindo e procurando o mesmo texto, ou são recusados com um motivo que diz como corrigir; o caso escolhido fica anotado aqui.
- [x] O histórico mostra o texto procurado já com o valor.

## Comments

- Fluxos antigos: `{palavra}` no texto procurado passa a ser uma variável. Se ela não existe, salvar e executar são recusados, dizendo para criá-la ou tirar as chaves (sem elas, o texto ainda é achado). Chaves que não formam um nome, como `{ a}` ou `{`, continuam sendo texto. Se houver uma variável com o mesmo nome, vale o valor dela.
- O valor entra com as quebras de linha e os espaços repetidos trocados por um espaço.
