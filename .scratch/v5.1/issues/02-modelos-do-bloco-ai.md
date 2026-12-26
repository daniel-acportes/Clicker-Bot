# 02: Modelos do bloco AI

**What to build:** a tela Inteligência artificial baixa, mostra, põe em uso e apaga os modelos do bloco AI. Spec: `.scratch/v5.1/spec.md`, histórias 1 a 5, 8 e 50.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Marca:** design

**Toca:** `modelos.py` (o catálogo passa a ter itens que se baixam separados), API do App, ajustes do app, aba Inteligência artificial.
**Não toca:** editor, bloco AI, abrir os modelos no motor.
**Testes do ticket:** `test_modelos.py`, `test_tela_inteligencia_artificial.py`, `test_ajustes.py`

- [ ] A tela lista Qwen3.5 9B (Q4_K_M), Qwen3.5 4B (Q4_K_M) e gpt-oss-20b (MXFP4), cada um com tamanho e estado; o 9B aparece como recomendado, e o 4B diz que é mais leve, mas acerta menos.
- [ ] Cada modelo é baixado, cancelado, continuado e apagado sozinho, com a conferência e os avisos que o transcritor já tem; baixar um também traz o motor, se faltar.
- [ ] O transcritor já baixado na v5.0 continua pronto depois de atualizar o app, sem baixar de novo.
- [ ] O primeiro modelo baixado fica em uso; com mais de um, o usuário escolhe. Apagar o que está em uso passa o uso para outro baixado, se houver.
- [ ] Um modelo grande demais para a memória do PC mostra um aviso, mas pode ser baixado.
- [ ] O nível do raciocínio mostra só as opções do modelo em uso: Ligado nos Qwen3.5; Baixo, Médio ou Alto no gpt-oss-20b. Cada modelo guarda o seu.
- [ ] Apagar é recusado durante uma execução; desinstalar o app apaga todos.
- [ ] Os endereços têm revisão fixa, tamanho e SHA-256 conferidos na página de origem.
- [ ] Um download real de um dos Qwen3.5 é feito neste ticket e anotado aqui (regra do CLAUDE.md).
- [ ] Capturas: nenhum baixado, um baixando, dois prontos com um em uso, e o aviso de memória.
