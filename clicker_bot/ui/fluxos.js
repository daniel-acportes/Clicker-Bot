/* fluxos */
let fluxos = []; // como o App os devolveu

async function carregarFluxos(antes) {
  const { fluxos: lidos, danificados, selecionado, particoes } = await api().listar_fluxos();
  fluxos = lidos;
  $("#vazio-fluxos").hidden = lidos.length > 0;
  montarTiles("fluxo", $("#lista-fluxos"), lidos.map(({ nome, gravacoes, icone, particao }) => ({
    nome, icone, particao,
    detalhes: `${gravacoes.length} ${gravacoes.length === 1 ? "gravação" : "gravações"}`,
    aoSelecionar: async () => {
      await api().selecionar_fluxo(nome);
      marcarSelecionada("#lista-fluxos", nome);
      marcarSelecionada("#lista", null);
    },
  })), particoes, antes);
  marcarSelecionada("#lista-fluxos", selecionado);
  return danificados;
}

/** O "+" e o "Editar": o editor abre numa janela própria; só um fica aberto, e o App traz o aberto para a frente. */
async function abrirEditor(nome = null) {
  const motivo = await api().abrir_editor(nome);
  if (motivo) avisar(motivo, true);
}

$("#novo-fluxo").onclick = () => abrirEditor();

/* a pausa ao fim de cada bloco */
const campoDaPausa = $(".painel-pausa input");
let pausaSalva = null;

function mostrarPausa(segundos) {
  pausaSalva = segundos;
  campoDaPausa.value = segundos;
}

campoDaPausa.onchange = async () => {
  const motivo = campoDaPausa.value === "" ? "A pausa vai de 0 a 60 segundos." : await api().salvar_pausa(campoDaPausa.valueAsNumber);
  if (motivo) {
    campoDaPausa.value = pausaSalva;
    avisar(motivo, true);
  } else mostrarPausa(await api().pausa()); // o App arredonda
};

/* ajuste rápido (ADR 0009): os editáveis do fluxo num popup, uma seção por editável e a trilha com os nomes; salvar muda o próprio fluxo */
const modalAjuste = $("#ajuste"), secoesAjuste = $("#ajuste .secoes-ajuste"), trilhaAjuste = $("#ajuste .trilha");
const CAMPOS_DO_AJUSTE = { fixo: ["valor"], progressivo: ["inicial", "passo", "limite"], regressivo: ["inicial", "passo", "limite"], aleatorio: ["minimo", "maximo"], lista: ["itens"] };
const ROTULOS_DO_AJUSTE = { valor: "Valor", inicial: "Valor inicial", passo: "Passo", limite: "Limite (opcional)", minimo: "Mínimo", maximo: "Máximo", itens: "Itens, um por linha" };
const NOMES_DA_REGRA = { fixo: "fixa", progressivo: "progressiva", regressivo: "regressiva", aleatorio: "aleatória", lista: "lista" };
const NUMEROS_DO_LACO = { vezes: ["Vezes", 999], voltas: ["Voltas", 99999], segundos: ["Segundos", 86400] };
const ehNumerica = (tipo) => tipo === "int" || tipo === "double";
const comVirgula = (x) => (typeof x === "number" ? String(x).replace(".", ",") : x ?? "");
/** O texto de um campo como valor do arquivo; o número que não é número segue como texto, para o App recusar com o motivo. */
function lerDoAjuste(bruto, campo, tipo) {
  if (campo === "passo" || ehNumerica(tipo)) {
    const t = bruto.trim().replace(",", ".");
    return t === "" ? null : isNaN(t) ? t : Number(t);
  }
  return tipo === "string" ? bruto : bruto.trim() || null;
}

function secaoDoAjuste(nome, resumo) {
  const secao = document.createElement("section");
  secao.className = "secao-ajuste";
  secao.dataset.particao = nome; // o texto da pílula na trilha
  secao.innerHTML = '<h3></h3><p class="resumo"></p><div class="campos"></div>';
  secao.querySelector("h3").textContent = nome;
  secao.querySelector(".resumo").textContent = resumo;
  return secao;
}

function campoDoAjuste(secao, rotulo, entrada) {
  const label = document.createElement("label");
  label.append(rotulo, entrada);
  secao.querySelector(".campos").append(label);
  return entrada;
}

function secaoDaVariavel(v) {
  const secao = secaoDoAjuste(v.nome, `Variável · ${v.tipo} · ${NOMES_DA_REGRA[v.regra]}`), leitores = {};
  const unidade = v.tipo === "date" ? " (dias)" : v.tipo === "time" ? ` (${v.unidade})` : "";
  for (const campo of CAMPOS_DO_AJUSTE[v.regra]) {
    const entrada = document.createElement(campo === "itens" ? "textarea" : "input");
    Object.assign(entrada, { autocomplete: "off", spellcheck: false, value: campo === "itens" ? v.itens.map(comVirgula).join("\n") : comVirgula(v[campo]) });
    if (campo === "itens") entrada.rows = 4;
    campoDoAjuste(secao, ROTULOS_DO_AJUSTE[campo] + (campo === "passo" ? unidade : ""), entrada);
    leitores[campo] = campo === "itens"
      ? () => entrada.value.split("\n").map((l) => l.trim()).filter(Boolean).map((l) => (ehNumerica(v.tipo) && !isNaN(l.replace(",", ".")) ? Number(l.replace(",", ".")) : l))
      : () => lerDoAjuste(entrada.value, campo, v.tipo);
  }
  secao.ler = () => Object.fromEntries(Object.entries(leitores).map(([campo, ler]) => [campo, ler()]));
  return secao;
}

function secaoDoLaco(l) {
  const campo = l.tipo === "repetir" ? "vezes" : Object.keys(l.limite)[0], [rotulo, maximo] = NUMEROS_DO_LACO[campo];
  const secao = secaoDoAjuste(l.nome, l.tipo === "repetir" ? "Laço · Repetir N vezes" : `Laço · Repetir até, com limite em ${campo}`);
  const entrada = campoDoAjuste(secao, rotulo, Object.assign(document.createElement("input"), {
    type: "number", min: 1, max: maximo, step: 1, inputMode: "numeric", value: l.tipo === "repetir" ? l.vezes : l.limite[campo],
  }));
  secao.ler = () => ({ [campo]: entrada.value.trim() === "" || isNaN(entrada.value) ? entrada.value : Number(entrada.value) });
  return secao;
}

async function abrirAjuste(nome) {
  const [variaveis, lacos] = await Promise.all([api().variaveis_editaveis(nome), api().lacos_editaveis(nome)]);
  const secoes = { valores: variaveis.map(secaoDaVariavel), lacos: lacos.map(secaoDoLaco) };
  $("#ajuste .nome-ajuste").textContent = nome;
  secoesAjuste.replaceChildren(...secoes.valores, ...secoes.lacos);
  secoesAjuste.scrollTop = 0;
  modalAjuste.salvar = () => api().salvar_ajuste(nome, ...["valores", "lacos"].map((g) => Object.fromEntries(secoes[g].map((s) => [s.dataset.particao, s.ler()]))));
  const fechou = abrir(modalAjuste);
  montarTrilha(trilhaAjuste, [...secoesAjuste.children], ["Itens anteriores", "Próximos itens"]);
  if (await fechou === "ok") await carregarFluxos();
}

secoesAjuste.onscroll = () => atualizarTrilha(trilhaAjuste);
$("#ajuste form").onsubmit = async (evento) => {
  evento.preventDefault();
  const motivo = await modalAjuste.salvar();
  if (motivo) recusar(modalAjuste, motivo);
  else modalAjuste.close("ok");
};
