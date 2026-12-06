# 10: Laços

**What to build:** a categoria Laços do "+" cria "Repetir N vezes" e "Repetir até", que envolvem os blocos que repetem. O "Repetir até" usa o mesmo editor de condições da decisão, tem um limite opcional e olha a tela no máximo duas vezes por segundo.

**Blocked by:** 04, 06

**Status:** done

**Classificação:** Design (Sonnet, sem Ponytail, com `frontend-design`)

**Toca:** execução e formato dos laços em `clicker_bot/app.py`, recusa no agendamento, `clicker_bot/historico.py` (linhas do laço), a página do editor, `tests/`, `tests/capturas.py`.
**Não toca:** dispositivo, condições individuais.

- [x] O laço é desenhado como uma moldura em volta dos blocos de dentro, com o resumo no topo e uma seta de volta na lateral; vazio, mostra a área tracejada.
- [x] Blocos entram e saem do laço pelo "+" ou arrastando; laços e decisões podem ficar uns dentro dos outros.
- [x] "Repetir N vezes" (1 a 999) roda os blocos de dentro N vezes.
- [x] "Repetir até" testa as condições antes de cada volta e sai quando dão verdadeiro; com o corpo vazio, testa no máximo duas vezes por segundo pelo relógio do dispositivo.
- [x] Limite opcional de voltas ou de tempo: atingido, a execução para com erro e o motivo no histórico.
- [x] O atalho de avançar encerra o "Repetir até" em andamento e segue; o de parar interrompe dentro de qualquer laço.
- [x] O agendamento recusa um fluxo com "Repetir até" sem limite, com o motivo.
- [x] O histórico anota cada saída de "Repetir até" e cada limite atingido.
- [x] Um fluxo com laço não grava ponto de parada.
- [x] Salvar recusa um laço vazio ou um "Repetir até" sem condição.
- [x] O checklist do §5 do `DESIGN.md` foi conferido, e a captura do editor mostra um laço.

## Comments

- Fechado no commit d5cffe8 (subagente Sonnet). Formato: `{"tipo":"repetir","vezes":1..999,"blocos"}` e `{"tipo":"repetir_ate","juncao","condicoes","limite":null|{"voltas"}|{"segundos"},"blocos"}`. Limite atingido lança `LimiteDoLaco` (erro com motivo); `Registro.laco` anota cada saída e cada limite. "Repetir até" com corpo vazio é aceito ao salvar (história 48: esperar algo aparecer); "Repetir N vezes" vazio é recusado. O avançar encerra só o "Repetir até" mais interno. Suíte 1702 passed; `v2.py` sem falhas.
