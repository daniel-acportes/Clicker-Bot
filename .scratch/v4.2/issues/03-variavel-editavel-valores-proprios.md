# 03: Variável editável e valores próprios no bloco do fluxo

**What to build:** a variável ganha a opção "Editável por outro fluxo". No fluxo de fora, o painel do bloco do fluxo de dentro mostra as variáveis editáveis e deixa dar a cada uma um valor próprio, que vale só quando esse bloco roda. O fluxo de dentro não muda. Spec: `.scratch/v4.2/spec.md`, histórias 28 a 42 e 46 a 48; ADR 0007.

**Blocked by:** None (can start immediately). Serializar depois do 02: os dois mexem no editor.

**Status:** done

**Classificação:** Delegável (Sonnet, com Ponytail e tdd)

**Toca:** `clicker_bot/app.py` (validação da variável e do bloco de fluxo, uma chamada para o editor pedir as variáveis editáveis de um fluxo, execução do fluxo de dentro), página do editor (`clicker_bot/ui/editor.*`), `tests/`.
**Não toca:** `clicker_bot/dispositivo.py`, print temporário, autocompletar, atualização dos fluxos de fora quando o de dentro é salvo (ticket 04).

- [x] A variável aceita `"editavel": true` (só presente quando verdadeiro) nas regras fixa, progressiva, regressiva, aleatória e lista; salvar recusa nas regras junção e percorrer.
- [x] O formulário da variável tem "Editável por outro fluxo", desligado por padrão e escondido em junção e percorrer; a lista de variáveis marca as editáveis.
- [x] O bloco de fluxo aceita `"valores": {"<variável>": {"<campo>": <valor>}}`, só com campos de valor da regra (nunca nome, tipo, regra nem editavel), só para variáveis editáveis do fluxo de dentro; salvar recusa valor próprio inválido juntando-o à variável do fluxo de dentro e passando pela validação de variável, com o motivo dizendo o bloco e a variável. Sem valores, o campo não existe.
- [x] Clicar no bloco de um fluxo de dentro mostra, no painel, as variáveis editáveis dele, cada uma com o valor do fluxo à vista e a escolha "Usar o do fluxo" / "Valor próprio"; no valor próprio, os campos da regra, nos formatos do formulário da variável. Sem editáveis: "Esse fluxo não tem variáveis editáveis."
- [x] O cartão do bloco indica quando ele tem valores próprios.
- [x] Executar roda o fluxo de dentro com os valores próprios do bloco por cima das variáveis dele; dois blocos do mesmo fluxo têm valores independentes; o fluxo de dentro aberto ou executado sozinho usa os dele; quem usa "Usar o do fluxo" acompanha mudanças do fluxo de dentro.
- [x] Só o fluxo logo de fora ajusta (A não alcança as variáveis de C dentro de B).
- [x] Se, na execução, um valor próprio está inválido (fluxo de dentro mudado fora do app, variável sumida ou não editável), a execução para com o motivo, dizendo o fluxo.
- [x] Exportar e importar levam os campos novos; fluxos antigos abrem e rodem igual.

## Comments

- Fechado no commit 1de7c4e (branch 03-variavel-editavel, juntada na v4.2). Chamada nova do App: `variaveis_editaveis(fluxo)`, que devolve as variáveis editáveis com os valores de agora. O editor só grava os campos que diferem do fluxo de dentro.
