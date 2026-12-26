# 10: Sugestão no Livre

**What to build:** o usuário descreve o objetivo e recebe um contexto e uma resposta sugeridos, que confere antes de aceitar. Spec: `.scratch/v5.1/spec.md`, histórias 27.

**Blocked by:** 06

**Status:** ready-for-agent

**Marca:** design

**Toca:** API do editor, painel do Livre, pedido da sugestão ao motor.
**Não toca:** os outros modos, execução.
**Testes do ticket:** `test_ai_sugestao.py` (novo), `test_tela_editor_ai.py`

- [ ] Do objetivo saem um contexto e até 6 variáveis com nome, tipo e descrição, mostrados antes de qualquer mudança.
- [ ] Aceitar preenche o bloco e cria as variáveis que faltam, aproveitando as de mesmo nome e tipo; um nome que já existe com outro tipo ganha outro nome, à vista do usuário.
- [ ] Recusar ou fechar não muda nada; aceitar entra no desfazer como um passo só.
- [ ] Aceitar sobre um contexto já escrito avisa que ele será trocado.
- [ ] A pergunta que o modelo devolve aparece como dica e não impede de aceitar.
- [ ] Dá para cancelar; uma sugestão fora do esquema ou o prazo esgotado mostra o motivo.
- [ ] O contexto sugerido não fala de tipos nem de `null`.
- [ ] Sem modelo, avisa e leva ao download.
