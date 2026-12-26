# Transcrever com o PaddleOCR-VL, ao lado do OCR do Windows

A ação Transcrever usa o PaddleOCR-VL 1.8 (0,9B, Apache 2.0, 1,8 GB) no motor do ADR 0010. A condição de texto e o "Clicar em" continuam no OCR do Windows (ADR 0005): precisam ser rápidos e saber onde cada palavra está, o que o modelo não informa.

Teste de 2026-12-25 na RX 6600, com 3 imagens criadas e 5 prints reais de um jogo: o PaddleOCR-VL acertou todos os trechos conferidos, em 2,6 a 19,3 s. O do Windows leu `5²` como `52`, `R$ 24,00` como `2400` e `2B` como `28`, e errou letras nas 5 cartas em letra cursiva.

## Consequences

São dois leitores de texto no app, com resultados que podem diferir. O modelo pode omitir textos soltos: em 4 dos 5 prints, pulou os números das teclas ao lado das opções, mas manteve a ordem delas. Transcrever exige um download próprio.
