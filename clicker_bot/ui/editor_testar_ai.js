/* o Testar do bloco AI: o texto colado ou uma área da tela, o andamento e o que a AI respondeu. O App pergunta numa thread e a página busca o resultado */
const secaoDoTeste = $("#teste-ai"), textoDoTeste = $("#texto-teste-ai"), marcarTeste = $("#marcar-teste-ai"), miniaturaDoTeste = $("#miniatura-teste-ai");
const botaoTestar = $("#testar-ai"), andamentoDoTeste = $("#andamento-teste-ai"), resultadoDoTeste = $("#resultado-teste-ai");
let imagemDoTeste = null; // o recorte que o App tirou da área marcada: testar de novo lê o mesmo
let teste = null; // o último: { id do bloco, enviado (o bloco como foi, em JSON), busca (null: acabou), resultado }

const comoVaiNoTeste = (b) => JSON.stringify({ ...semIds(b), respondeu: [], duvida: [] });
const entradaDoTeste = () => secaoDoTeste.querySelector("[name=entrada-teste]:checked").value;

/** Mostra o teste do bloco que está no painel: o andamento, o resultado ou nenhum dos dois. */
function mostrarTeste() {
  const deste = teste?.id === selecionado ? teste : null, rodando = Boolean(deste?.busca);
  botaoTestar.querySelector(".icone").textContent = rodando ? "stop" : "play_arrow";
  botaoTestar.querySelector(".rotulo-testar").textContent = rodando ? "Cancelar o teste" : "Testar";
  andamentoDoTeste.hidden = !rodando;
  resultadoDoTeste.hidden = !deste?.resultado;
  if (deste?.resultado) conferirSeMudou();
}

/** O resultado continua à vista enquanto o bloco é ajustado, mas diz que é de antes da mudança. */
function conferirSeMudou() {
  const b = bloco(selecionado), nota = resultadoDoTeste.querySelector(".teste-antigo");
  if (nota && b?.id === teste?.id) nota.hidden = comoVaiNoTeste(b) === teste.enviado;
}
for (const evento of ["input", "change", "click"]) painel.addEventListener(evento, conferirSeMudou);

function desenharResultado({ ramo, porque, segundos, lido, respostas }) {
  const parte = (tag, classe, texto) => Object.assign(document.createElement(tag), { className: classe, textContent: texto });
  const rotulo = parte("p", "ramo-do-teste", ramo === "respondeu" ? "RESPONDEU" : "EM DÚVIDA");
  rotulo.dataset.ramo = ramo;
  const n = numero(segundos < 10 ? Math.round(segundos * 10) / 10 : Math.round(segundos));
  resultadoDoTeste.replaceChildren(
    rotulo,
    parte("p", "dica", `${porque ? `${porque[0].toUpperCase()}${porque.slice(1)}. ` : ""}Levou ${n} s, contando abrir o modelo.`),
    Object.assign(parte("p", "dica teste-antigo", "O bloco mudou depois deste teste."), { hidden: true }),
  );
  if (lido !== undefined) resultadoDoTeste.append(parte("span", "rotulo-campo", "Texto lido"), Object.assign(parte("div", "campo texto-lido", lido || "Nenhum texto"), { tabIndex: 0 }));
  respostas.forEach(({ valores, motivo, problema }, i) => {
    const div = parte("div", "resposta-do-teste", "");
    if (respostas.length > 1) div.append(parte("span", "rotulo-campo", `Resposta ${i + 1}`));
    for (const [nome, valor] of valores) {
      const linha = parte("p", "valor-do-teste", valor);
      linha.prepend(parte("span", "nome-do-valor", `${nome} = `));
      div.append(linha);
    }
    if (problema) div.append(parte("p", "problema-do-teste", `${problema[0].toUpperCase()}${problema.slice(1)}.`));
    if (motivo) div.append(parte("p", "dica", `Motivo: ${motivo}`));
    resultadoDoTeste.append(div);
  });
}

/** Encerra o teste em curso, se houver um; o App fecha o motor. */
function cancelarTeste() {
  if (!teste?.busca) return;
  clearInterval(teste.busca);
  teste = null;
  api().cancelar_teste_da_ai();
  mostrarTeste();
}

botaoTestar.onclick = async () => {
  if (teste?.busca) return cancelarTeste();
  const b = bloco(selecionado), comArea = entradaDoTeste() === "area", enviado = comoVaiNoTeste(b);
  if (await avisarSemModelo("ai", "testar") || comArea && await avisarSemModelo("transcrever", "testar")) return;
  const motivo = await api().testar_ai(JSON.parse(enviado), estado.variaveis, comArea ? { imagem: imagemDoTeste } : { texto: textoDoTeste.value });
  if (motivo) return avisar(motivo, true);
  if (selecionado !== b.id || painel.inert) return api().cancelar_teste_da_ai(); // o painel fechou enquanto o App respondia
  const inicio = Date.now(), relogio = andamentoDoTeste.querySelector("span");
  relogio.textContent = "";
  const busca = setInterval(async () => {
    relogio.textContent = `${Math.floor((Date.now() - inicio) / 1000)} s`;
    const resultado = await api().teste_da_ai();
    if (!resultado || teste?.busca !== busca) return;
    clearInterval(busca);
    teste.busca = null;
    if (resultado.motivo) avisar(resultado.motivo, true);
    else if (!resultado.cancelado) {
      teste.resultado = resultado;
      desenharResultado(resultado);
    }
    mostrarTeste();
    if (teste.resultado) resultadoDoTeste.scrollIntoView({ block: "start", behavior: semMovimento.matches ? "auto" : "smooth" });
  }, 200);
  teste = { id: b.id, enviado, busca, resultado: null };
  mostrarTeste();
};

for (const r of secaoDoTeste.querySelectorAll("[name=entrada-teste]")) r.onchange = () => {
  textoDoTeste.hidden = entradaDoTeste() === "area";
  $("#area-teste-ai").hidden = !textoDoTeste.hidden;
};
// a resolução do fluxo vai dita: a área do teste não é um ponto dele e não pode defini-la
marcarTeste.onclick = () => marcarNaTela(false, async ({ referencia }) => {
  imagemDoTeste = referencia;
  marcarTeste.querySelector(".rotulo-marcar").textContent = "Marcar outra área";
  const url = await api().imagem_da_referencia(referencia);
  if (url && imagemDoTeste === referencia) Object.assign(miniaturaDoTeste, { src: url, hidden: false });
}, true, estado.resolucao);
