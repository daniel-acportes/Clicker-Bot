/* a aba Inteligência artificial: um cartão para o transcritor e um para cada modelo do bloco AI, com o estado, o download, o uso e o apagar */
const modalApagarModelo = $("#apagar-modelo"), cartoesIA = new Map(); // id -> { cartao, dados }
const NOMES_DO_ESTADO = { nao_baixado: "Não baixado", baixando: "Baixando", pronto: "Pronto", erro: "Com erro" };
const NOMES_DO_NIVEL = { ligado: "Ligado", baixo: "Baixo", medio: "Médio", alto: "Alto" };
const TRANSCRITOR = { id: "transcritor", nome: "Transcritor", sobre: "Lê o texto da tela para a ação Transcrever. Roda no seu PC: nada do que é lido sai dele.", niveis: [] };
const tamanhoEmDisco = (bytes) => (bytes >= 1e9 ? `${(bytes / 1e9).toFixed(1).replace(".", ",")} GB` : `${Math.max(1, Math.round(bytes / 1e6))} MB`);

function mostrarModelos({ transcritor, modelos }) {
  mostrarModelo($("#ia-transcritor"), { ...TRANSCRITOR, ...transcritor });
  for (const m of modelos) mostrarModelo($("#ia-modelos"), m);
}

function mostrarModelo(lugar, d) {
  if (!cartoesIA.has(d.id)) criarCartaoDoModelo(lugar, d);
  const { cartao } = cartoesIA.get(d.id), q = (s) => cartao.querySelector(s);
  cartoesIA.get(d.id).dados = d;
  const { estado, progresso, tamanho, ocupa, erro } = d;
  q(".estado").textContent = estado === "baixando" ? `Baixando ${progresso}%` : d.em_uso ? "Em uso" : NOMES_DO_ESTADO[estado];
  q(".tamanho").textContent = estado === "pronto" ? `Ocupa ${tamanhoEmDisco(ocupa)} no disco.` : `Download de ${tamanhoEmDisco(tamanho)}.`;
  q(".aviso-memoria").hidden = !d.grande;
  q("progress").hidden = estado !== "baixando";
  q("progress").value = progresso;
  q(".erro").hidden = estado !== "erro";
  q(".erro").textContent = erro;
  q(".raciocinio").hidden = !d.em_uso;
  for (const nivel of cartao.querySelectorAll("[data-nivel]")) nivel.setAttribute("aria-pressed", nivel.dataset.nivel === d.nivel);
  q(".usar-modelo").hidden = estado !== "pronto" || d.em_uso !== false; // o transcritor não tem `em_uso`
  q(".baixar-modelo").hidden = estado === "baixando" || estado === "pronto";
  q(".cancelar-download").hidden = estado !== "baixando";
  q(".apagar-modelo").hidden = estado === "baixando" || !(estado === "pronto" || ocupa); // também o que ficou de um download pela metade
}

function criarCartaoDoModelo(lugar, d) {
  const cartao = $("#cartao-modelo").content.firstElementChild.cloneNode(true), q = (s) => cartao.querySelector(s);
  cartoesIA.set(d.id, { cartao });
  cartao.dataset.item = d.id;
  cartao.setAttribute("role", "group");
  cartao.setAttribute("aria-label", d.nome);
  q(".caixa").textContent = d.id === "transcritor" ? "document_scanner" : "neurology";
  q(".nome-modelo").textContent = d.nome;
  q(".selo-recomendado").hidden = !d.recomendado;
  q(".sobre").textContent = d.sobre;
  const pedir = (acao) => async () => {
    const motivo = await acao();
    if (motivo) avisar(motivo, true);
  };
  for (const nivel of d.niveis) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "opcao";
    botao.dataset.nivel = nivel;
    botao.textContent = NOMES_DO_NIVEL[nivel];
    botao.onclick = pedir(() => api().definir_raciocinio(d.id, nivel));
    q(".raciocinio").append(botao);
  }
  q(".usar-modelo").onclick = pedir(() => api().usar_modelo(d.id));
  q(".baixar-modelo").onclick = pedir(() => api().baixar_modelo(d.id));
  q(".cancelar-download").onclick = () => api().cancelar_download();
  q(".apagar-modelo").onclick = () => apagarModelo(d.id);
  lugar.append(cartao);
}

async function apagarModelo(id) {
  const { nome, ocupa } = cartoesIA.get(id).dados, liberado = tamanhoEmDisco(ocupa);
  modalApagarModelo.querySelector(".alvo-titulo").textContent = id === "transcritor" ? "transcritor" : nome;
  modalApagarModelo.querySelector(".liberado").textContent = liberado;
  if (await abrir(modalApagarModelo) !== "ok") return;
  const motivo = await api().apagar_modelo(id);
  avisar(motivo ?? `${nome} apagado: ${liberado} liberados.`, Boolean(motivo));
  carregarModelos();
}
modalApagarModelo.querySelector("form").onsubmit = (evento) => { evento.preventDefault(); modalApagarModelo.close("ok"); };

async function carregarModelos() {
  mostrarModelos(await api().inteligencia_artificial());
}
