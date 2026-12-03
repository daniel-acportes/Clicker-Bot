# 04: Popup de execução

**What to build:** o botão de executar abre um popup com velocidade, ciclos e "Restaurar"; a execução só começa quando o usuário confirma.

**Blocked by:** 03

**Status:** ready-for-agent

**Classificação:** Design (Sonnet, sem Ponytail)

**Toca:** `clicker_bot/ui/`, gravação dos ajustes em `clicker_bot/app.py`, `tests/`.
**Não toca:** o envio de etapas.

- [ ] O popup abre com os ajustes salvos daquela gravação; sem escolha anterior, 1× e rodar até parar.
- [ ] A velocidade vai de 0,2× a 4×, em passos de 0,1.
- [ ] O usuário escolhe entre rodar até parar e um número inteiro de 1 a 99; valores fora disso são recusados, também pelo `App`.
- [ ] "Restaurar" volta os campos a 1× e rodar até parar.
- [ ] Confirmar salva os ajustes na gravação e começa; cancelar não muda nada.
- [ ] O atalho continua começando direto, com os ajustes salvos e sem popup.
- [ ] O checklist do §5 do `DESIGN.md` foi conferido.
