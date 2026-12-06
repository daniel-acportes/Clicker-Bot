# 14: Testes reais da v4.0

**What to build:** a v4.0 é conferida na janela de verdade, a branch é revisada e fica pronta para juntar na `main`.

**Blocked by:** 01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12, 13

**Status:** ready-for-agent

**Classificação:** Opus inline (depende do usuário deixar o PC livre)

**Toca:** `testes_reais/`, correções que os testes reais e a revisão encontrarem.
**Não toca:** `VERSAO` e publicação (só com ordem do usuário).

- [ ] Um teste real novo do editor (avisado antes) abre o editor, monta um fluxo com clique marcado, condição de cor, condição de texto, condição de imagem e um "Repetir até", salva e executa, conferindo o resultado na tela.
- [ ] O mesmo teste fecha o editor com alterações e confere a pergunta "Salvar / Descartar / Cancelar".
- [ ] Um fluxo com resolução diferente da atual troca e restaura a resolução de verdade.
- [ ] `v2.py` e `segundo_plano.py` passam.
- [ ] A suíte inteira passa e as capturas foram geradas no escuro e no claro.
- [ ] A revisão da branch (`code-review` medium) foi feita e os achados reais, corrigidos.
- [ ] Conferir: a tela do histórico mostra as linhas das decisões e dos laços (o ticket 06 grava essas linhas em `execucao.json`, lidas por `App.linhas_da_execucao`, mas a tela do histórico ainda não as mostra).
