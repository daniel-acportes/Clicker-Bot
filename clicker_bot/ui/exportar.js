/* exportar: marcar gravações e fluxos, dar um nome e salvar um .clicker */
const modalExportar = $("#exportar"), formExportar = $("#exportar form");
const buscaExportar = formExportar.busca, filtroExportar = formExportar.filtro;
let ofertasExportar = []; // [{ opcao, nome (sem acento), particao, tipo, original }]

function filtrarExportar() {
  filtrarOfertas(ofertasExportar, buscaExportar.value, filtroExportar.value);
  for (const grupo of formExportar.querySelectorAll("fieldset")) grupo.hidden = !grupo.querySelector(".opcao:not([hidden])");
  const algum = ofertasExportar.length > 0;
  formExportar.querySelector(".sem-resultado").hidden = !algum || ofertasExportar.some((o) => !o.opcao.hidden);
  atualizarMarcarTodos();
}

// a caixinha do título de cada grupo olha e age só nos itens visíveis (busca e partição)
const ICONE_MARCAR_TODOS = { true: "check_box", false: "check_box_outline_blank", mixed: "indeterminate_check_box" };
const visiveisDoGrupo = (botao) => [...botao.closest("fieldset").querySelectorAll(".opcao:not([hidden])")];

function atualizarMarcarTodos() {
  for (const botao of formExportar.querySelectorAll(".marcar-todos")) {
    const visiveis = visiveisDoGrupo(botao);
    const marcados = visiveis.filter((o) => o.getAttribute("aria-checked") === "true").length;
    const estado = marcados === 0 ? "false" : marcados === visiveis.length ? "true" : "mixed";
    botao.setAttribute("aria-checked", estado);
    botao.querySelector(".icone").textContent = ICONE_MARCAR_TODOS[estado];
  }
}

for (const botao of formExportar.querySelectorAll(".marcar-todos")) {
  botao.onclick = () => {
    const marcar = botao.getAttribute("aria-checked") !== "true";
    for (const opcao of visiveisDoGrupo(botao)) opcao.setAttribute("aria-checked", marcar);
    atualizarMarcarTodos();
  };
}

buscaExportar.oninput = filtroExportar.onchange = filtrarExportar;
buscaExportar.onkeydown = (evento) => { if (evento.key === "Enter") evento.preventDefault(); }; // não exporta
formExportar.querySelector(".limpar-busca").onclick = () => {
  buscaExportar.value = filtroExportar.value = "";
  filtrarExportar();
  buscaExportar.focus();
};

function criarOpcaoExportar(tipo, { nome, icone, particao }) {
  const opcao = document.createElement("button");
  opcao.type = "button";
  opcao.className = "opcao";
  opcao.setAttribute("role", "checkbox");
  opcao.setAttribute("aria-checked", "false");
  opcao.setAttribute("aria-label", nome);
  opcao.innerHTML = '<span class="icone" aria-hidden="true"></span><span class="texto"></span>';
  opcao.querySelector(".icone").textContent = icone || (tipo === "fluxo" ? "account_tree" : "article");
  opcao.querySelector(".texto").textContent = nome;
  opcao.onclick = () => {
    opcao.setAttribute("aria-checked", opcao.getAttribute("aria-checked") !== "true");
    atualizarMarcarTodos();
  };
  return { opcao, nome: semAcento(nome), particao, tipo, original: nome };
}

async function abrirExportar() {
  const [{ gravacoes, particoes: deGravacoes }, { fluxos: deFluxos, particoes: deFluxo }] = await Promise.all([api().listar(), api().listar_fluxos()]);
  ofertasExportar = [
    ...gravacoes.map((g) => criarOpcaoExportar("gravacao", g)),
    ...deFluxos.map((f) => criarOpcaoExportar("fluxo", f)),
  ];
  for (const lista of formExportar.querySelectorAll(".salvas")) lista.replaceChildren(...ofertasExportar.filter((o) => o.tipo === lista.dataset.tipo).map((o) => o.opcao));
  const particoes = [...new Map([...deGravacoes, ...deFluxo].map((p) => [p.toLowerCase(), p])).values()];
  filtroExportar.replaceChildren(new Option("Todas as partições", ""), new Option("Sem partição", SEM_PARTICAO), ...particoes.map((p) => new Option(p, p)));
  filtroExportar.parentElement.hidden = !particoes.length;
  buscaExportar.parentElement.hidden = !ofertasExportar.length;
  buscaExportar.value = filtroExportar.value = formExportar.nome.value = "";
  formExportar.querySelector(".sem-itens").hidden = ofertasExportar.length > 0;
  filtrarExportar();
  abrir(modalExportar);
}

formExportar.onsubmit = async (evento) => {
  evento.preventDefault();
  const marcados = (tipo) => ofertasExportar.filter((o) => o.tipo === tipo && o.opcao.getAttribute("aria-checked") === "true").map((o) => o.original);
  const { erro, salvo } = await api().exportar(formExportar.nome.value, marcados("gravacao"), marcados("fluxo"));
  if (erro) return recusar(modalExportar, erro);
  if (!salvo) return; // o usuário cancelou a janela de salvar: continua na exportação
  modalExportar.close("ok");
  avisar(`Exportado em ${salvo}.`);
};

$("#abrir-exportar").onclick = abrirExportar;
