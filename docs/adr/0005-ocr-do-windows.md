# Ler texto da tela com o OCR do Windows

A condição "texto na tela" usa o OCR que vem no Windows 10/11 (Windows.Media.Ocr), com o pacote de idioma que o Windows já instala para o português. A comparação de imagens e a cor de um ponto usam a mesma captura de tela que o histórico já faz, sem biblioteca nova.

## Considered Options

- Tesseract: precisa de um instalador à parte e de arquivos de idioma, e aumenta muito o instalador do app.
- OpenCV/numpy para procurar uma imagem em qualquer lugar da tela: aumenta o instalador; a comparação fica restrita a uma área marcada até isso fazer falta.

## Consequences

Num Windows sem o idioma do OCR instalado, a condição de texto não funciona: a execução para com um motivo claro. O resultado depende da qualidade do OCR do Windows, que erra em letras muito pequenas ou estilizadas.
