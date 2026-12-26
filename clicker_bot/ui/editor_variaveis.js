/* o painel de variáveis do fluxo: a lista, o formulário (criar e editar), o "Próximo valor", apagar e renomear */
const formVariavel = $("#form-variavel"), erroVariavel = $("#erro-variavel"), recusaVariavel = $("#recusa-variavel");
const CAMPOS_DA_REGRA = { fixo: ["valor"], progressivo: ["inicial", "passo", "limite"], regressivo: ["inicial", "passo", "limite"], aleatorio: ["minimo", "maximo"], lista: [], juncao: [], percorrer: [] };
const ehArray = (v) => v.regra === "lista" || v.regra === "juncao";
const SO_NA_STRING = ["fixo", "percorrer", "lista", "juncao"]; // o que a String aceita além de ser array
const PADRAO_DOS_CAMPOS = {
  numero: { valor: 0, inicial: 1, passo: 1, limite: null, minimo: 1, maximo: 10 },
  string: { valor: "", inicial: "", passo: 1, limite: null, minimo: "", maximo: "" },
  date: { valor: "hoje", inicial: "hoje", passo: 1, limite: null, minimo: "01/01/26", maximo: "31/12/26" },
  time: { valor: "agora", inicial: "agora", passo: 1, limite: null, minimo: "00:00:00", maximo: "23:59:59" },
};
const grupoDe = (tipo) => (ehNumero(tipo) ? "numero" : tipo);
const DICA_DO_TIPO = {
  string: "O texto não muda: só vale a regra fixa.",
  date: "Datas em dd/mm/aa. Escreva hoje para o dia da execução. O passo é em dias.",
  time: "Horas em hh:mm:ss. Escreva agora para a hora da execução. Passou de 23:59:59, volta às 00:00:00.",
};
let tipoDoFormulario = "int";
const DICA_DA_REGRA = {
  fixo: "O valor não muda.",
  progressivo: "Cada “Próximo valor” soma o passo. Passou do limite, volta ao valor inicial.",
  regressivo: "Cada “Próximo valor” subtrai o passo. Passou do limite, volta ao valor inicial.",
  aleatorio: "Cada “Próximo valor” sorteia um número entre o mínimo e o máximo, incluídos. Em double, com as casas decimais dela.",
  lista: "Um item por linha, do tipo escolhido. O array não muda nem tem “Próximo valor”: outra variável do mesmo tipo o percorre.",
  juncao: "Os nomes dos arrays do mesmo tipo, em ordem, separados por vírgula. Mudar um deles muda a junção.",
  percorrer: "O primeiro valor é o primeiro item (progressiva), o último (regressiva) ou um sorteado (aleatória). Cada “Próximo valor” avança; no fim, volta ao começo.",
};
const limiteDa = (v) => (v.limite === null ? "" : `, até ${mostrarValor(v.limite)}`);
const passoDe = (v) => `${numero(v.passo)}${v.tipo === "date" ? " dias" : v.tipo === "time" ? ` ${v.unidade}` : ""}`;
const RESUMO_DA_REGRA = {
  fixo: (v) => `fixa em ${mostrarValor(v.valor)}`,
  progressivo: (v) => `progressiva de ${mostrarValor(v.inicial)}, +${passoDe(v)}${limiteDa(v)}`,
  regressivo: (v) => `regressiva de ${mostrarValor(v.inicial)}, -${passoDe(v)}${limiteDa(v)}`,
  aleatorio: (v) => `aleatória de ${mostrarValor(v.minimo)} a ${mostrarValor(v.maximo)}`,
  lista: (v) => v.itens.map(mostrarValor).join(", "),
  juncao: (v) => `junção de ${v.arrays.join(" + ")}`,
  percorrer: (v) => `percorre ${v.array}, ${{ progressivo: "progressiva", regressivo: "regressiva", aleatorio: "aleatória" }[v.ordem]}`,
};
let emEdicao; // undefined: sem formulário; null: variável nova; número: o índice da que está sendo editada

function marcarPaineis() {
  document.body.toggleAttribute("data-painel", !painel.inert || !painelVariaveis.inert);
  if (painel.inert || selecionado !== teste?.id) cancelarTeste(); // o teste é do bloco que está no painel
}

function abrirVariaveis() {
  cancelarEscolhaDeTeclas();
  painel.inert = true; // o painel do bloco fecha, mas o bloco segue selecionado: o "Próximo valor" entra abaixo dele
  painelVariaveis.inert = false;
  fecharFormulario();
  mostrarVariaveis();
  marcarPaineis();
}

function fecharVariaveis() {
  painelVariaveis.inert = true;
  fecharFormulario();
  marcarPaineis();
}

function mostrarVariaveis() {
  notar();
  recusaVariavel.hidden = true;
  $("#sem-variaveis").hidden = estado.variaveis.length > 0;
  $("#lista-variaveis").replaceChildren(...estado.variaveis.map((v, i) => {
    const item = document.createElement("div");
    item.className = "variavel";
    item.innerHTML = `<span class="tipo-bloco" aria-hidden="true"><span class="icone">data_object</span></span>
      <span class="textos-bloco"><span class="titulo-bloco"></span><span class="resumo-bloco"></span></span>
      <button type="button" class="acao-variavel proximo-da-variavel icone">skip_next</button>
      <button type="button" class="acao-variavel editar-variavel icone">edit</button>
      <button type="button" class="acao-variavel apagar-variavel icone">delete</button>`;
    item.querySelector(".titulo-bloco").textContent = v.nome;
    item.querySelector(".resumo-bloco").textContent = `${ehArray(v) ? "array " : ""}${v.tipo}${v.formato ? ` · ${FORMATOS[v.formato]}` : ""} · ${RESUMO_DA_REGRA[v.regra](v)}${v.editavel ? " · editável" : ""}`;
    const proximo = item.querySelector(".proximo-da-variavel");
    proximo.hidden = v.regra === "fixo" || ehArray(v); // a fixa e o array não mudam: não têm "Próximo valor"
    proximo.setAttribute("aria-label", `Adicionar Próximo valor de ${v.nome}`);
    proximo.onclick = () => adicionar({ tipo: "proximo", variavel: v.nome });
    item.querySelector(".editar-variavel").setAttribute("aria-label", `Editar ${v.nome}`);
    item.querySelector(".editar-variavel").onclick = () => abrirFormulario(i);
    item.querySelector(".apagar-variavel").setAttribute("aria-label", `Apagar ${v.nome}`);
    item.querySelector(".apagar-variavel").onclick = () => apagarVariavel(i);
    return item;
  }));
}

function mostrarCamposDaRegra() {
  const tipo = $("#variavel-tipo").value, radios = [...formVariavel.querySelectorAll("[name=regra-variavel]")];
  for (const r of radios) r.closest("label").hidden = tipo === "string" && !SO_NA_STRING.includes(r.value); // a String não soma nem sorteia
  if (radios.find((r) => r.checked).closest("label").hidden) radios.find((r) => r.value === "fixo").checked = true;
  const arrays = estado.variaveis.filter((v, i) => ehArray(v) && v.tipo === tipo && i !== emEdicao), escolhido = $("#v-array").value;
  $("#v-array").replaceChildren(new Option("Escolha o array", ""), ...arrays.map((v) => new Option(v.nome, v.nome)));
  $("#v-array").value = escolhido;
  const regra = formVariavel.querySelector("[name=regra-variavel]:checked").value;
  for (const campo of formVariavel.querySelectorAll("[data-regras]")) campo.hidden = !campo.dataset.regras.split(" ").includes(regra) || (campo.dataset.tipos && !campo.dataset.tipos.split(" ").includes(tipo));
  $("#rotulo-casas").hidden = tipo !== "double";
  $("#rotulo-formato").hidden = !ehNumero(tipo);
  $("#v-editavel").closest("label").hidden = !$("#v-editavel").closest("label").dataset.regras.split(" ").includes(regra);
  $("#dica-regra").textContent = [DICA_DA_REGRA[regra], DICA_DO_TIPO[tipo]].filter(Boolean).join(" ");
}

function abrirFormulario(indice) {
  emEdicao = indice;
  const v = indice === null ? { nome: "", tipo: "int", regra: "fixo", ...PADRAO_DOS_CAMPOS.numero } : estado.variaveis[indice];
  $("#variavel-nome").value = v.nome;
  $("#variavel-tipo").value = tipoDoFormulario = v.tipo;
  $("#v-unidade").value = v.unidade ?? "segundos";
  $("#v-casas").value = v.casas ?? 2;
  $("#v-formato").value = v.formato ?? "numero";
  for (const r of formVariavel.querySelectorAll("[name=regra-variavel]")) r.checked = r.value === v.regra;
  preencherCampos(v, PADRAO_DOS_CAMPOS[grupoDe(v.tipo)]);
  $("#v-itens").value = (v.itens ?? []).map(mostrarValor).join("\n");
  $("#v-arrays").value = (v.arrays ?? []).join(", ");
  $("#v-ordem").value = v.ordem ?? "progressivo";
  $("#v-editavel").checked = v.editavel === true;
  erroVariavel.textContent = "";
  $("#v-array").replaceChildren(new Option(v.array ?? "", v.array ?? "")); // a lista de arrays se refaz em mostrarCamposDaRegra
  $("#v-array").value = v.array ?? "";
  mostrarCamposDaRegra();
  formVariavel.hidden = false;
  $("#nova-variavel").hidden = true;
  $("#variavel-nome").focus();
}

function preencherCampos(v, padrao) {
  for (const [campo, p] of Object.entries(padrao)) $(`#v-${campo}`).value = mostrarValor((campo in v ? v[campo] : p) ?? "");
}

function fecharFormulario() {
  emEdicao = undefined;
  formVariavel.hidden = true;
  $("#nova-variavel").hidden = false;
}

/** O texto de um campo da regra como valor do arquivo: número, texto ou null (em branco). Serve ao formulário da variável e ao valor próprio do bloco. */
const lerTexto = (bruto, campo, tipo, formato = "numero") => {
  if (ehNumero(tipo) && formato !== "numero") return bruto.trim() || null; // o app lê o texto: a página perderia dígitos
  if (campo === "passo" || ehNumero(tipo)) {
    const t = bruto.trim().replace(",", ".");
    return t === "" ? null : isNaN(t) ? t : Number(t); // o que não é número segue como texto, para o app recusar com o motivo
  }
  return tipo === "string" ? bruto : bruto.trim() === "" ? null : bruto.trim();
};
const formatoDoFormulario = () => (ehNumero($("#variavel-tipo").value) ? $("#v-formato").value : "numero");
const lerCampo = (campo, tipo) => lerTexto($(`#v-${campo}`).value, campo, tipo, formatoDoFormulario());

/** Um item por linha (linha em branco não conta); o número que não é número segue como texto, para o app recusar com o motivo. */
const lerItens = (tipo, texto = $("#v-itens").value, formato = formatoDoFormulario()) => texto.split("\n").map((l) => l.trim()).filter((l) => l !== "").map((l) => (ehNumero(tipo) && formato === "numero" && !isNaN(l.replace(",", ".")) ? Number(l.replace(",", ".")) : l));

formVariavel.onsubmit = async (evento) => {
  evento.preventDefault();
  const regra = formVariavel.querySelector("[name=regra-variavel]:checked").value;
  const tipo = $("#variavel-tipo").value;
  const v = { nome: $("#variavel-nome").value.trim(), tipo, regra, ...Object.fromEntries(CAMPOS_DA_REGRA[regra].map((c) => [c, lerCampo(c, tipo)])) };
  if (regra === "lista") v.itens = lerItens(tipo);
  if (regra === "juncao") v.arrays = $("#v-arrays").value.split(",").map((n) => n.trim()).filter(Boolean);
  if (regra === "percorrer") Object.assign(v, { array: $("#v-array").value, ordem: $("#v-ordem").value });
  if (v.tipo === "time" && ["progressivo", "regressivo"].includes(regra)) v.unidade = $("#v-unidade").value;
  if (tipo === "double" && $("#v-casas").value !== "2") v.casas = Number($("#v-casas").value); // 2 é o padrão: não vai no arquivo
  if (formatoDoFormulario() !== "numero") v.formato = formatoDoFormulario(); // Número é o padrão: não vai no arquivo
  if ($("#v-editavel").checked && !$("#v-editavel").closest("label").hidden) v.editavel = true;
  const motivo = await api().motivo_da_variavel(v, estado.variaveis.filter((_, i) => i !== emEdicao));
  if (motivo) {
    erroVariavel.textContent = motivo;
    return balancar(formVariavel);
  }
  if (emEdicao === null) estado.variaveis.push(v);
  else {
    const antigo = estado.variaveis[emEdicao];
    estado.variaveis[emEdicao] = v;
    if (antigo.nome !== v.nome) {
      const origem = Object.keys(estado.renomeadas).find((o) => estado.renomeadas[o] === antigo.nome) ?? antigo.nome; // renomeada de novo: segue o nome de quando abriu
      estado.renomeadas[origem] = v.nome;
      estado.blocos = await api().renomear_variavel(estado.blocos, antigo.nome, v.nome); // blocos, textos e condições
      if (ehArray(antigo)) { // e as junções e as variáveis que o usam
        const troca = (n) => (n.toLowerCase() === antigo.nome.toLowerCase() ? v.nome : n);
        estado.variaveis = estado.variaveis.map((o) => (o.regra === "juncao" ? { ...o, arrays: o.arrays.map(troca) } : o.regra === "percorrer" ? { ...o, array: troca(o.array) } : o));
      }
      desenhar();
    }
  }
  fecharFormulario();
  mostrarVariaveis();
  $("#nova-variavel").focus();
};
for (const r of formVariavel.querySelectorAll("[name=regra-variavel]")) r.onchange = mostrarCamposDaRegra;
$("#variavel-tipo").onchange = () => {
  const tipo = $("#variavel-tipo").value;
  if (grupoDe(tipo) !== grupoDe(tipoDoFormulario)) preencherCampos({}, PADRAO_DOS_CAMPOS[grupoDe(tipo)]); // de outro grupo, os valores de antes não servem
  tipoDoFormulario = tipo;
  mostrarCamposDaRegra();
};
formVariavel.querySelector(".cancelar-variavel").onclick = () => { fecharFormulario(); $("#nova-variavel").focus(); };
$("#nova-variavel").onclick = () => abrirFormulario(null);
painelVariaveis.querySelector(".fechar").onclick = fecharVariaveis;

/** Apagar pede confirmação; uma variável em uso é recusada, dizendo onde. */
async function apagarVariavel(indice) {
  const { nome } = estado.variaveis[indice];
  const usos = await api().usos_da_variavel(estado.blocos, nome, estado.variaveis);
  if (usos.length) {
    recusaVariavel.querySelector("p").textContent = `Não dá para apagar “${nome}”: ela é usada em`;
    recusaVariavel.querySelector("ul").replaceChildren(...usos.map((u) => Object.assign(document.createElement("li"), { textContent: u })));
    recusaVariavel.hidden = false;
    return balancar(recusaVariavel);
  }
  modalApagarDecisao.querySelector("h2").textContent = "Apagar a variável";
  modalApagarDecisao.querySelector("p").textContent = `A variável ${nome} será apagada do fluxo.`;
  if (await abrir(modalApagarDecisao) !== "ok") return;
  estado.variaveis.splice(indice, 1);
  mostrarVariaveis();
}
