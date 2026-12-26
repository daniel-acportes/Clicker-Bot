# 11: Modos salvos

**What to build:** o usuário salva a configuração de um bloco AI com um nome e a usa em outros blocos e fluxos. Spec: `.scratch/v5.1/spec.md`, histórias 45 a 49.

**Blocked by:** 08, 09

**Status:** ready-for-agent

**Marca:** design

**Toca:** arquivo dos modos na pasta de dados do app, API do App, lista de modos no painel do bloco.
**Não toca:** arquivo do fluxo (o bloco já tem a cópia), exportação.
**Testes do ticket:** `test_modos.py` (novo), `test_tela_editor_ai.py`

- [ ] "Salvar como modo" guarda contexto, variáveis da resposta (nome, tipo, descrição e lista de valores), raciocínio, conferência, o que fazer na dúvida, abreviações, prazo e o modo do app de que partiu; não guarda a variável lida.
- [ ] Vale a partir de qualquer modo; um modo salvo a partir da Múltipla escolha ou do Texto em cálculo mantém as regras deles.
- [ ] Os modos salvos aparecem na lista junto com os do app, em qualquer fluxo, inclusive depois de reabrir o app.
- [ ] Usar um modo num fluxo sem as variáveis dele mostra as que faltam e as cria ao confirmar; as de mesmo nome e tipo são aproveitadas, e um nome de outro tipo não é sobrescrito. Cancelar não muda nada.
- [ ] Mudar, renomear ou apagar um modo não altera os blocos que partiram dele.
- [ ] Um nome já salvo pergunta se é para substituir, sem diferenciar maiúsculas; os nomes dos modos do app são recusados.
- [ ] O menu ⋯ dos salvos renomeia e apaga, com confirmação em tom de perigo; os do app não têm o menu.
- [ ] Um arquivo de modos danificado é guardado à parte e avisado, sem impedir o editor de abrir; uma falha ao gravar mostra o motivo e não perde os modos.
