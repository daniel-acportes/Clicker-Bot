# 10: Sugestão no Livre

**What to build:** o usuário descreve o objetivo e recebe um contexto e uma resposta sugeridos, que confere antes de aceitar. Spec: `.scratch/v5.1/spec.md`, histórias 27.

**Blocked by:** 06

**Status:** done

**Marca:** design

**Toca:** API do editor, painel do Livre, pedido da sugestão ao motor.
**Não toca:** os outros modos, execução.
**Testes do ticket:** `test_ai_sugestao.py` (novo), `test_tela_editor_ai.py`

- [x] Do objetivo saem um contexto e até 6 variáveis com nome, tipo e descrição, mostrados antes de qualquer mudança.
- [x] Aceitar preenche o bloco e cria as variáveis que faltam, aproveitando as de mesmo nome e tipo; um nome que já existe com outro tipo ganha outro nome, à vista do usuário.
- [x] Recusar ou fechar não muda nada; aceitar entra no desfazer como um passo só.
- [x] Aceitar sobre um contexto já escrito avisa que ele será trocado.
- [x] A pergunta que o modelo devolve aparece como dica e não impede de aceitar.
- [x] Dá para cancelar; uma sugestão fora do esquema ou o prazo esgotado mostra o motivo.
- [x] O contexto sugerido não fala de tipos nem de `null`.
- [x] Sem modelo, avisa e leva ao download.

## Comments

- O pedido e a leitura ficam em `sugestao_da_ai.py`, a janela em `ui/editor_sugerir_ai.js`, e a regra dos nomes em `ai.encaixar`, que os modos salvos também usam. O App faz uma pergunta por vez: o teste e a sugestão dividem a thread, o resultado e o cancelar.
- Frases do contexto que falam da forma da resposta (`null`, JSON, string...) são tiradas pelo app, além de a instrução pedir que não venham.
- A variável que o bloco lê não é aproveitada na resposta: a sugerida ganha outro nome.
- Execução real com quatro objetivos nos dois modelos: de 3 a 28 s cada, contando abrir o modelo no primeiro. Explicando os tipos na instrução, valores, datas, horas e contagens passaram a vir no tipo certo; antes vinha quase tudo como texto.
- Com um objetivo vago ("me ajuda com a tela"), o 9B pergunta o que falta, mas os dois modelos inventam variáveis. O usuário vê tudo antes de aceitar.
