# Regras do código que não estão escritas em outro lugar

Lido por quem revisa um ticket ou uma branch. Cada regra que uma revisão pegar e não estiver aqui entra nesta lista.

1. **Conferir tudo antes do primeiro clique ou tecla.** Uma execução confere o fluxo inteiro, inclusive os fluxos de dentro, antes de mandar qualquer clique ou tecla. Um problema descoberto no meio da execução chega depois que os blocos de fora já clicaram e digitaram.
2. **Seletor que só alcança o seu elemento.** O JS pega um elemento único pelo id (`#chave-das-fotos`), ou pela classe dentro do contêiner dele. Classes de visual são reaproveitadas em outras telas, e um `$(".classe")` solto passa a pegar o primeiro elemento da página com ela.
3. **Limite que aumenta: conferir quem usa o valor.** Ao aumentar um limite, procure todo código que recebe o valor e confira se ele aguenta o tamanho novo. O texto de uma variável passou a ter até 20.000 caracteres, e o Digitar texto não parava no meio dele.
4. **Validação de um tipo só roda nesse tipo.** Uma regra que vale para números não pode recusar um texto, nem uma lista de textos. O aviso sobre o "5m", feito para números, recusava um array String.
5. **Arquivo já salvo continua abrindo.** Regra nova de validação passa também pelo que versões anteriores gravaram. Um fluxo que deixou de valer abre para ser corrigido, e salvar e executar o recusam dizendo como. O `{Enviar}` no texto do "Clicar em" virou variável, e os fluxos da v5.0 com ele passaram a aparecer como danificados, sem como corrigir.
