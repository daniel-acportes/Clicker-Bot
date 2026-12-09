# 01: Ajuste rápido com variáveis e laços

**What to build:** "Ajuste rápido" no menu da engrenagem de um fluxo com editáveis abre o popup com a trilha e uma seção por variável e laço editável; salvar muda o próprio fluxo. Spec: `.scratch/v4.4/spec.md`, histórias 1 a 9, 13 a 15, 17 e 19; ADR 0009.

**Blocked by:** None (can start immediately).

**Status:** done

**Marca:** design

**Toca:** `clicker_bot/app.py`, `clicker_bot/ui/` (index.html, comum.js, fluxos.js, style.css), `tests/`.
**Não toca:** `clicker_bot/ui/editor.js`, `dispositivo.py`.
**Testes:** `tests/test_ajuste_rapido.py`, `tests/test_tela_ajuste_rapido.py`.

- [x] O App devolve os editáveis de um fluxo para o ajuste e salva variáveis e laços no próprio fluxo, com as validações dos valores próprios; recusa fluxo em edição e valor inválido com o motivo.
- [x] Salvar mantém repetição, tempo, ícone, partição e resolução, e atualiza os fluxos que usam este.
- [x] O menu da engrenagem mostra "Ajuste rápido" só para fluxo com editável.
- [x] O popup tem trilha de pílulas com os nomes; a pílula à vista fica marcada; clicar leva à seção.
- [x] Cada variável mostra os campos da regra; cada laço, o número de vezes ou do limite.
- [x] Salvar fecha e aplica; recusa mostra o motivo acima dos botões e balança; Esc, ×, clique fora e Cancelar fecham sem mudar.
