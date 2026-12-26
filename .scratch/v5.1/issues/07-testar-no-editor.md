# 07: Testar o bloco AI no editor

**What to build:** o botão Testar mostra o que a AI responderia, sem clicar em nada nem mudar variáveis. Spec: `.scratch/v5.1/spec.md`, histórias 33.

**Blocked by:** 05

**Status:** done

**Marca:** design

**Toca:** API do editor, painel do bloco, marcar área.
**Não toca:** execução de fluxos, histórico.
**Testes do ticket:** `test_ai.py`, `test_tela_editor_ai.py`, `test_tela_marcar.py`

- [x] O teste usa um texto colado ou uma área marcada da tela, lida pelo transcritor.
- [x] Mostra as respostas, os motivos, o ramo e o tempo; com a área, também o texto lido.
- [x] Usa o bloco como está no painel, mesmo sem salvar o fluxo; um bloco incompleto é recusado com o motivo.
- [x] Dá para cancelar; fechar o painel ou o editor cancela, e o motor fecha.
- [x] Testar durante uma execução é recusado, e executar durante um teste também, com o motivo.
- [x] Sem modelo, ou sem o transcritor ao usar uma área, avisa e leva ao download.
- [x] Capturas: o teste rodando, com RESPONDEU e com EM DÚVIDA.

## Comments

- A área usa o recorte que a janela de marcar já tira das imagens de referência: o editor não se esconde de novo, testar outra vez lê a mesma imagem, e a área não define a resolução do fluxo.
- A regra fica em `teste_da_ai.py` (pergunta e conta o que veio) e a tela em `ui/editor_testar_ai.js`. O motor fecha ao fim de cada teste, então o tempo mostrado inclui abrir o modelo.
- O resultado continua à vista enquanto se ajusta o bloco, com o aviso "O bloco mudou depois deste teste". Trocar de bloco ou fechar o painel no meio cancela.
- O teste também segura os agendamentos, como uma execução faria, e impede apagar modelos.
- Execução real com o 4B: texto, 15 s; texto sem o dado, 15 s; cancelar aos 2 s, 0,1 s para acabar; imagem 12 com o transcritor, 28 s. Com um contexto vago ("O texto é um recibo."), o 4B marcou dados faltando mesmo tendo achado a loja.
