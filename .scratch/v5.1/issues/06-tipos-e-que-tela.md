# 06: Tipos da resposta e "Que tela é esta?"

**What to build:** a AI preenche números, datas, horas e textos limitados a uma lista, e o modo "Que tela é esta?" usa essa lista. Spec: `.scratch/v5.1/spec.md`, histórias 13, 18 (Livre e "Que tela é esta?"), 25, 37 e 38.

**Blocked by:** 05

**Status:** done

**Marca:** design

**Toca:** esquema, conversão e comparação da resposta, validação, painel (tipo, lista de valores e escolha do modo).
**Não toca:** Múltipla escolha, Texto em cálculo.
**Testes do ticket:** `test_ai.py`, `test_tela_editor_ai.py`, `test_formato_do_numero.py`, `test_variaveis_data_hora.py`

- [x] Variáveis Int, Double, String, data e hora de regra fixa podem receber a resposta, sempre no formato que a variável aceita.
- [x] Números são comparados pelo valor: `1000` e `1.000,00` batem.
- [x] Datas e horas são copiadas pelo modelo como estão no texto e convertidas pelo app; a que não está no texto ou não converte segue por EM DÚVIDA. `12/11/2026` vira 12/11/2026.
- [x] Um número que não cabe na variável segue por EM DÚVIDA.
- [x] Uma variável de texto pode ter de 2 a 10 valores possíveis, sem repetidos, e só um deles volta como resposta, escrito como na lista.
- [x] O painel começa pela escolha do modo; trocar de modo num bloco já editado pede confirmação antes de perder o que foi escrito.
- [x] "Que tela é esta?" já vem com o contexto e a lista `questão`, `pede valor`, `terminou`, `outra`, tudo editável.
- [x] Do recibo do protótipo saem loja, valor e data numa execução com o motor falso.

## Comments

- A leitura da resposta saiu do `ai.py` para o `conferencia.py`, porque converter para o tipo da variável depende do `regras.py`, que já importa o `ai.py`.
- Separador de milhar: `1.000,50` tem uma leitura só. Em `1.152`, um Int lê 1152; um Double olha os outros números do texto lido (`9,90` mostra que a vírgula é o decimal) e, sem essa pista, segue por EM DÚVIDA em vez de adivinhar.
- Datas: `12/11/2026`, `12/11/26`, `2026-11-12`, `12 de novembro de 2026` e `Nov 12, 2026`, de 2000 a 2099; as só de números têm sempre o dia antes do mês. Horas: `08:42:10`, `8:42`, `8h42`, `8h` e `8:42 PM`. Um pedaço da data ou da hora que está no texto (`8:42` onde se lê `8:42 PM`) segue por EM DÚVIDA.
- Execução real com o 4B, três respostas sem raciocínio: recibo (loja, total, data e hora), ouro `1.33M` num Int em Auto, ouro ausente (EM DÚVIDA) e as quatro telas de "Que tela é esta?", 7 de 7 como esperado, em cerca de 4 s cada fora a primeira. São textos inventados, não um teste de acerto.
