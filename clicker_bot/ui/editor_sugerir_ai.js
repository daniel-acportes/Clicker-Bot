/* a sugestão do Livre: do objetivo que o usuário descreve, um contexto e as variáveis da resposta. O App pergunta ao modelo numa thread, e só o "Usar" muda o fluxo */
const modalSugestao = $("#sugestao-ai"), objetivoAi = $("#objetivo-ai"), botaoSugerir = $("#pedir-sugestao"), andamentoDaSugestao = $("#andamento-sugestao");
const resultadoDaSugestao = $("#resultado-sugestao"), usarSugestao = modalSugestao.querySelector(".principal"), erroDaSugestao = $("#erro-sugestao");
let sugerido = null, buscaDaSugestao = null;

function mostrarSugestao() {
  const rodando = Boolean(buscaDaSugestao);
  botaoSugerir.querySelector(".icone").textContent = rodando ? "stop" : "lightbulb";
  botaoSugerir.querySelector(".rotulo-sugerir").textContent = rodando ? "Cancelar o pedido" : sugerido ? "Sugerir de novo" : "Sugerir";
  objetivoAi.readOnly = rodando;
  andamentoDaSugestao.hidden = !rodando;
  resultadoDaSugestao.hidden = usarSugestao.hidden = !sugerido;
}

/** Uma variável da resposta que ainda não está no fluxo, ou que ele já tem. */
function linhaDeVariavel(variavel, descricao, novas, trocadas) {
  const parte = (tag, classe, texto) => Object.assign(document.createElement(tag), { className: classe, textContent: texto });
  const nova = novas.find((v) => v.nome === variavel), div = parte("div", "variavel-sugerida", "");
  div.append(parte("strong", "", variavel), parte("span", "dica", `${nova ? `nova, ${nova.tipo}` : "já existe no fluxo"}${trocadas[variavel] ? `. O nome ${trocadas[variavel]} já é de outra variável` : ""}`));
  if (descricao) div.append(parte("p", "", descricao));
  return div;
}

function desenharSugestao({ pergunta, contexto, resposta, novas, trocadas }) {
  const parte = (tag, classe, texto) => Object.assign(document.createElement(tag), { className: classe, textContent: texto });
  const troca = bloco(selecionado).contexto.trim() ? [parte("p", "aviso-da-troca", "Usar a sugestão troca o contexto e as respostas que estão no bloco.")] : [];
  resultadoDaSugestao.replaceChildren(...troca, parte("span", "rotulo-campo", "Contexto"), parte("p", "contexto-sugerido", contexto), parte("span", "rotulo-campo", "Resposta"));
  for (const { variavel, descricao } of resposta) {
    resultadoDaSugestao.append(linhaDeVariavel(variavel, descricao, novas, trocadas));
  }
  if (pergunta) resultadoDaSugestao.append(parte("p", "dica", `Para melhorar a sugestão, diga no objetivo: ${pergunta}`));
}

function pararSugestao() {
  if (!buscaDaSugestao) return;
  clearInterval(buscaDaSugestao);
  buscaDaSugestao = null;
  api().cancelar_teste_da_ai(); // o App faz uma pergunta por vez: a do teste ou esta
}

botaoSugerir.onclick = async () => {
  if (buscaDaSugestao) {
    pararSugestao();
    return mostrarSugestao();
  }
  erroDaSugestao.hidden = true;
  const falhou = (motivo) => Object.assign(erroDaSugestao, { textContent: motivo, hidden: false });
  const motivo = await api().sugerir_ai(objetivoAi.value, estado.variaveis, bloco(selecionado).ler);
  if (motivo) return falhou(motivo);
  if (!modalSugestao.open) return api().cancelar_teste_da_ai(); // fechou enquanto o App respondia
  const inicio = Date.now(), relogio = andamentoDaSugestao.querySelector("span");
  relogio.textContent = "";
  sugerido = null;
  const busca = buscaDaSugestao = setInterval(async () => {
    relogio.textContent = `${Math.floor((Date.now() - inicio) / 1000)} s`;
    const resultado = await api().teste_da_ai();
    if (!resultado || buscaDaSugestao !== busca) return;
    clearInterval(busca);
    buscaDaSugestao = null;
    if (resultado.motivo) falhou(resultado.motivo);
    else if (!resultado.cancelado) desenharSugestao(sugerido = resultado);
    mostrarSugestao();
  }, 200);
  mostrarSugestao();
};

$("#sugerir-ai").onclick = async () => {
  const b = bloco(selecionado);
  if (await avisarSemModelo("ai", "sugerir")) return;
  cancelarTeste();
  sugerido = null;
  mostrarSugestao();
  const usar = await abrir(modalSugestao) === "ok";
  pararSugestao();
  if (!usar || !sugerido || bloco(selecionado) !== b) return;
  estado.variaveis.push(...sugerido.novas);
  ajustar({ contexto: sugerido.contexto, resposta: sugerido.resposta });
  mostrarAi(bloco(selecionado));
  notar(); // as variáveis e o bloco entram no mesmo passo do desfazer
};
modalSugestao.querySelector("form").onsubmit = (evento) => {
  evento.preventDefault();
  if (sugerido) modalSugestao.close("ok");
};
