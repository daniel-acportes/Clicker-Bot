# Números com formato são guardados como o usuário os escreveu

Uma variável numérica nos formatos Letras, Notação científica ou Auto guarda os seus valores no arquivo do fluxo como texto ("1,5T"), e a execução os lê como número decimal exato, como já acontece com datas e horas. A página do editor é JavaScript, que perde dígitos acima de 9 quatrilhões, e os jogos usam valores bem maiores. O formato Número continua guardado como número, com o limite de 1 bilhão, e os fluxos antigos não mudam.

## Considered Options

- Subir o limite de todas as variáveis para 1 trilhão: não cobre os valores dos jogos (Qa em diante) e perde exatidão com 5 casas decimais.
- Guardar valor e sufixo em campos separados: mais campos para validar, com o mesmo resultado.

## Consequences

O limite nesses formatos é 10³⁶ (de K a Dc). A soma e a comparação são feitas com o valor inteiro, nunca com o texto: `1000K` é igual a `1M`.
