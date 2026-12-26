# 08: Múltipla escolha

**What to build:** o modo que acha a opção certa e a entrega como posição, rótulo e texto. Spec: `.scratch/v5.1/spec.md`, histórias 19 a 21 e 39.

**Blocked by:** 06

**Status:** ready-for-agent

**Marca:** opus (regras de posição e dúvida), design

**Toca:** regras da Múltipla escolha num módulo do bloco AI, painel do modo, contexto do modo.
**Não toca:** "Clicar em", Transcrever, os outros modos.
**Testes do ticket:** `test_ai_multipla_escolha.py` (novo), `test_tela_editor_ai.py`

- [ ] O modelo copia as opções e o texto da escolhida; o app calcula a posição pela ordem em que elas aparecem no texto lido.
- [ ] Só vale como opção a que está em pelo menos duas das três listas; a conferência compara a opção escolhida, não a lista.
- [ ] Uma escolhida que não está entre as opções, não está no texto lido, ou aparece em mais de um lugar como opção, segue por EM DÚVIDA.
- [ ] O usuário escolhe receber a posição (1 para a primeira), o rótulo que aparece na questão, e também o texto da opção; um rótulo que não está no texto segue por EM DÚVIDA.
- [ ] Rótulos são separados do texto da opção: `a) 12`, `B Pedro Álvares Cabral`, `( ) Luís Gama` e um número na linha de baixo não mudam a comparação entre as três respostas. Uma escolhida que é só o rótulo (`d`) vale pela opção dele.
- [ ] O número de opções vai de 2 a 10 ou "Não sei"; com um número informado, achar outra quantidade segue por EM DÚVIDA.
- [ ] O painel recomenda ler só a área da questão e clicar pelo texto da opção.
- [ ] Os textos das imagens de `TESTE-PARA-AI-OCR/`, transcritos, viram casos com o motor falso.
- [ ] O raciocínio do modo começa desligado.
