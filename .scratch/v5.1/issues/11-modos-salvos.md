# 11: Modos salvos

**What to build:** o usuário salva a configuração de um bloco AI com um nome e a usa em outros blocos e fluxos. Spec: `.scratch/v5.1/spec.md`, histórias 45 a 49.

**Blocked by:** 08, 09

**Status:** done

**Marca:** design

**Toca:** arquivo dos modos na pasta de dados do app, API do App, lista de modos no painel do bloco.
**Não toca:** arquivo do fluxo (o bloco já tem a cópia), exportação.
**Testes do ticket:** `test_modos.py` (novo), `test_tela_editor_ai.py`

- [x] "Salvar como modo" guarda contexto, variáveis da resposta (nome, tipo, descrição e lista de valores), raciocínio, conferência, o que fazer na dúvida, abreviações, prazo e o modo do app de que partiu; não guarda a variável lida.
- [x] Vale a partir de qualquer modo; um modo salvo a partir da Múltipla escolha ou do Texto em cálculo mantém as regras deles.
- [x] Os modos salvos aparecem na lista junto com os do app, em qualquer fluxo, inclusive depois de reabrir o app.
- [x] Usar um modo num fluxo sem as variáveis dele mostra as que faltam e as cria ao confirmar; as de mesmo nome e tipo são aproveitadas, e um nome de outro tipo não é sobrescrito. Cancelar não muda nada.
- [x] Mudar, renomear ou apagar um modo não altera os blocos que partiram dele.
- [x] Um nome já salvo pergunta se é para substituir, sem diferenciar maiúsculas; os nomes dos modos do app são recusados.
- [x] O menu ⋯ dos salvos renomeia e apaga, com confirmação em tom de perigo; os do app não têm o menu.
- [x] Um arquivo de modos danificado é guardado à parte e avisado, sem impedir o editor de abrir; uma falha ao gravar mostra o motivo e não perde os modos.

## Comments

- Os modos ficam em `modos.json`, na pasta de dados, pela classe `Modos` de `modos.py`; a tela é `ui/editor_modos.js`. O arquivo é lido a cada uso e só com a trava do App.
- O campo Modo deixou de ser um seletor do Windows e virou uma lista que abre no painel, porque um seletor não aceita o menu ⋯ em cada linha.
- O bloco não guarda de que modo salvo partiu: depois de usá-lo, o campo mostra o modo do app (Livre, Múltipla escolha...).
- Os nomes das variáveis seguem a mesma regra da sugestão (`ai.encaixar`): a de outro tipo, a que não é fixa e a que o bloco lê não são tocadas, e a nova ganha outro nome, à vista na pergunta.
- Num arquivo danificado, os modos que ainda servem continuam na lista, e o original fica em `modos.json.danificado`. Um arquivo que não dá para ler nunca é trocado.
