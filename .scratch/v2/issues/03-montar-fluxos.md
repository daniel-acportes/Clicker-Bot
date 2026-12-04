# 03: Montar fluxos

**What to build:** na aba "Fluxos", o usuário cria, edita e exclui fluxos feitos de gravações salvas.

**Blocked by:** 02

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** `clicker_bot/ui/`, fluxos em `clicker_bot/app.py`, `.gitignore`, `tests/`.
**Não toca:** captura e execução, `clicker_bot/dispositivo.py`.

- [ ] O botão "+" abre uma janela para dar nome ao fluxo e adicionar gravações. Um fluxo sem gravações não é salvo, e a janela explica por quê.
- [ ] A mesma gravação pode entrar mais de uma vez.
- [ ] Cada gravação entra com velocidade 1× e 1 ciclo. Os dois valores podem mudar naquele ponto do fluxo, e o arquivo da gravação não muda.
- [ ] A velocidade vai de 0,2× a 4×, e os ciclos de 1 a 99 ou "até avançar". Valores fora disso são recusados pelo `App`.
- [ ] A ordem muda arrastando e também pelo teclado.
- [ ] A mesma janela edita e renomeia um fluxo existente. Fechar sem salvar não altera nada.
- [ ] Nome vazio, inválido ou de outro fluxo é recusado com explicação, pelas regras das gravações. Um fluxo e uma gravação podem ter o mesmo nome.
- [ ] Excluir um fluxo pede confirmação em tom de perigo e não apaga as gravações dele.
- [ ] Os fluxos continuam lá ao reabrir o app. Um arquivo de fluxo danificado gera aviso e não impede o uso dos outros.
- [ ] `fluxos/` fica fora do git.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido.
