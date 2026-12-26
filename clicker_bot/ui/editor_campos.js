/* os campos das ações: o que não é um valor aceito não vale, e fica o último bom */
$("#texto").oninput = () => ajustar({ texto: $("#texto").value });
function mostrarDestinoDoPrint(b) {
  const temporario = b.temporario !== undefined;
  for (const r of painel.querySelectorAll("[name=destino-print]")) r.checked = (r.value === "temporario") === temporario;
  $("#print-pasta").hidden = temporario;
  $("#print-temporario").hidden = !temporario;
  $("#nome-temporario").value = b.temporario ?? "";
  $("#nome-print").value = b.nome ?? "";
}
for (const r of painel.querySelectorAll("[name=destino-print]")) r.onchange = () => {
  const b = bloco(selecionado);
  if (b?.tipo !== "print" || (b.temporario !== undefined) === (r.value === "temporario")) return;
  delete b.nome, delete b.temporario;
  if (r.value === "temporario") b.temporario = "";
  atualizarCartao(cartaoDe(b.id), b);
  mostrarDestinoDoPrint(b);
};
/* autocompletar de `{`: uma lista só, ligada aos campos que aceitam {nome} (não aos arrays: o salvar os recusaria) */
const sugestoes = $("#sugestoes");
let sugestao = { campo: null, de: 0, itens: [], ativo: 0 };
function fecharSugestoes() {
  sugestoes.classList.remove("aberta");
  sugestao.campo?.setAttribute("aria-expanded", "false");
  sugestao.campo?.removeAttribute("aria-activedescendant");
  sugestao.campo = null;
}
function marcarSugestao(i) {
  sugestao.ativo = (i + sugestao.itens.length) % sugestao.itens.length;
  sugestoes.querySelectorAll("[role=option]").forEach((o, n) => o.setAttribute("aria-selected", n === sugestao.ativo));
  const ativa = sugestoes.children[sugestao.ativo];
  sugestao.campo.setAttribute("aria-activedescendant", ativa.id);
  ativa.scrollIntoView({ block: "nearest" });
}
function inserirSugestao(nome) {
  const { campo, de } = sugestao, fim = campo.selectionStart;
  campo.focus();
  campo.setRangeText(`{${nome}}`, de, fim, "end");
  fecharSugestoes();
  campo.dispatchEvent(new Event("input", { bubbles: true })); // o bloco recebe o texto como se tivesse sido digitado
}
function atualizarSugestoes(campo) {
  const aberto = /\{([^{}]*)$/.exec(campo.value.slice(0, campo.selectionStart));
  const itens = aberto ? estado.variaveis.filter((v) => !ehArray(v) && (campo !== campoConta || ehNumero(v.tipo)) && v.nome.toLowerCase().startsWith(aberto[1].toLowerCase())) : [];
  if (!itens.length) return sugestao.campo === campo && fecharSugestoes();
  Object.assign(sugestao, { campo, de: aberto.index, itens });
  sugestoes.replaceChildren(...itens.map((v, i) => {
    const o = document.createElement("li");
    o.setAttribute("role", "option");
    o.id = `sugestao-${i}`;
    o.style.setProperty("--i", i);
    o.innerHTML = '<span class="nome-sugestao"></span><span class="tipo-sugestao"></span>';
    o.firstChild.textContent = v.nome;
    o.lastChild.textContent = v.tipo;
    o.onclick = () => inserirSugestao(v.nome);
    return o;
  }));
  const r = campo.getBoundingClientRect();
  Object.assign(sugestoes.style, { left: `${r.left}px`, top: `${r.bottom + 6}px`, width: `${r.width}px` });
  campo.setAttribute("aria-expanded", "true");
  sugestoes.classList.add("aberta");
  marcarSugestao(0);
}
sugestoes.onmousedown = (evento) => evento.preventDefault(); // o clique não tira o foco do campo
function ligarSugestoes(campo) {
  campo.setAttribute("role", "combobox");
  campo.setAttribute("aria-autocomplete", "list");
  campo.setAttribute("aria-controls", "sugestoes");
  campo.setAttribute("aria-expanded", "false");
  campo.addEventListener("input", () => atualizarSugestoes(campo));
  campo.addEventListener("click", () => atualizarSugestoes(campo));
  campo.addEventListener("blur", () => sugestao.campo === campo && fecharSugestoes());
  campo.addEventListener("keyup", (e) => ["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key) && atualizarSugestoes(campo));
  campo.addEventListener("keydown", (e) => {
    if (sugestao.campo !== campo) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") marcarSugestao(sugestao.ativo + (e.key === "ArrowDown" ? 1 : -1));
    else if (e.key === "Enter" || e.key === "Tab") inserirSugestao(sugestao.itens[sugestao.ativo].nome);
    else if (e.key === "Escape") fecharSugestoes();
    else return;
    e.preventDefault();
    e.stopPropagation();
  });
}
addEventListener("scroll", () => sugestao.campo && fecharSugestoes(), true);
/* o Calcular: o campo da conta (o teclado vira a escrita visual), os botões dela, o erro enquanto se escreve e o destino */
const campoConta = $("#conta"), erroConta = $("#erro-conta"), destinoConta = $("#destino-calcular");
const SOBRESCRITOS = "⁰¹²³⁴⁵⁶⁷⁸⁹";
const paraCima = (d) => [...d].map((c) => SOBRESCRITOS[c]).join("");
/** `*` vira ×, `/` vira ÷ e o `^` seguido de dígitos vira expoente; um expoente com vírgula ou de outro expoente fica como `^`. */
const contaVisual = (s) => s.replace(/[*×]\*/g, "^").replace(/\*/g, "×").replace(/\//g, "÷")
  .replace(new RegExp(`([${SOBRESCRITOS}]+)([.,A-Za-z])`, "g"), (_, e, p) => `^${[...e].map((c) => SOBRESCRITOS.indexOf(c)).join("")}${p}`)
  .replace(new RegExp(`(?<![${SOBRESCRITOS}]|\\^[\\d.,]+)\\^(\\d+)(?![\\d.,A-Za-z])`, "g"), (_, d) => paraCima(d))
  .replace(new RegExp(`([${SOBRESCRITOS}])(\\d+)(?![\\d.,A-Za-z])`, "g"), (_, a, d) => a + paraCima(d));
let vezDaConta = 0; // a resposta do App que chega depois de outra digitação é descartada
async function conferirConta() {
  const vez = ++vezDaConta, motivo = campoConta.value.trim() ? await api().motivo_da_conta(campoConta.value) : null;
  if (vez !== vezDaConta) return;
  erroConta.textContent = motivo ?? "";
  campoConta.setAttribute("aria-invalid", String(Boolean(motivo)));
}
const contaDaAi = $("#conta-da-ai"), deOndeVemAConta = painel.querySelectorAll("[name=de-onde-conta]");
function mostrarCalcular(b) {
  const daAi = b.da_ai !== undefined;
  for (const r of deOndeVemAConta) r.checked = (r.value === "ai") === daAi;
  $("#conta-escrita").hidden = daAi;
  $("#conta-pronta").hidden = !daAi;
  oferecerVariaveis(contaDaAi, b.da_ai, (v) => v.tipo === "string" && !ehArray(v));
  campoConta.value = b.conta ?? "";
  const nomes = estado.variaveis.filter((v) => v.regra === "fixo" && ehNumero(v.tipo)).map((v) => v.nome);
  if (b.variavel && !nomes.includes(b.variavel)) nomes.push(b.variavel); // o App recusa ao salvar, dizendo por quê
  destinoConta.replaceChildren(new Option("Escolha a variável", ""), ...nomes.map((n) => new Option(n, n)));
  destinoConta.value = b.variavel ?? "";
  conferirConta();
}
for (const r of deOndeVemAConta) r.onchange = () => {
  ajustar(r.value === "ai" ? { conta: undefined, da_ai: null } : { conta: "", da_ai: undefined });
  mostrarCalcular(bloco(selecionado));
};
contaDaAi.onchange = () => ajustar({ da_ai: contaDaAi.value || null });
campoConta.oninput = () => {
  const visual = contaVisual(campoConta.value);
  if (visual !== campoConta.value) {
    const cursor = contaVisual(campoConta.value.slice(0, campoConta.selectionStart)).length;
    campoConta.value = visual;
    campoConta.setSelectionRange(cursor, cursor);
  }
  ajustar({ conta: campoConta.value });
  conferirConta();
};
for (const botao of painel.querySelectorAll("[data-conta]")) {
  botao.onmousedown = (evento) => evento.preventDefault(); // o cursor fica onde estava no campo
  botao.onclick = () => {
    campoConta.focus();
    campoConta.setRangeText(botao.dataset.conta, campoConta.selectionStart, campoConta.selectionEnd, "end");
    campoConta.dispatchEvent(new Event("input", { bubbles: true })); // abre a lista, no `{`
  };
}
destinoConta.onchange = () => ajustar({ variavel: destinoConta.value || null });
ligarSugestoes(campoConta);
ligarSugestoes($("#texto"));
ligarSugestoes($("#texto-clicar"));
ligarSugestoes($("#nome-print"));
$("#nome-temporario").oninput = () => {
  const b = bloco(selecionado);
  if (b?.tipo !== "print" || b.temporario === undefined) return;
  b.temporario = $("#nome-temporario").value;
  atualizarCartao(cartaoDe(b.id), b);
};
$("#nome-print").oninput = () => {
  const b = bloco(selecionado);
  if (!b) return;
  if ($("#nome-print").value === "") delete b.nome; // sem nome, vale a data e a hora
  else b.nome = $("#nome-print").value;
  atualizarCartao(cartaoDe(b.id), b);
};
$("#segundos").oninput = () => {
  const n = Math.round(Number($("#segundos").value) * 10) / 10;
  if ($("#segundos").value !== "" && dentro($("#segundos"), n)) ajustar({ segundos: n });
};
$("#cliques").oninput = () => {
  const n = $("#cliques").value === "" ? NaN : Number($("#cliques").value);
  if (Number.isInteger(n) && dentro($("#cliques"), n)) ajustar({ cliques: n });
};
for (const campo of [$("#segundos"), $("#cliques")]) campo.onblur = () => { campo.value = bloco(selecionado)?.[campo.id === "cliques" ? "cliques" : "segundos"] ?? ""; };
for (const r of painel.querySelectorAll("[name=direcao]")) r.onchange = () => ajustar({ direcao: r.value });
for (const r of painel.querySelectorAll("[name=botao]")) r.onchange = () => ajustar({ botao: r.value });
$("#duplo").onchange = () => ajustar({ duplo: $("#duplo").checked });

/* as condições da decisão e do "Repetir até" (o mesmo painel): a junção "e"/"ou" e o "Testar agora" */
async function lerAbertos() {
  try { abertos = await api().executaveis_abertos(); } catch { abertos = []; }
}

function preencherApps(campo, condicao) {
  const nomes = condicao.app && !abertos.includes(condicao.app) ? [...abertos, condicao.app] : abertos; // o app salvo que não está aberto agora continua escolhido
  campo.replaceChildren(new Option("Escolha um app", ""), ...nomes.map((n) => new Option(n, n)));
  campo.value = condicao.app ?? "";
}

function criarCondicao(b, c, i) {
  const modelo = CONDICOES[c.tipo];
  const div = document.createElement("div");
  div.className = "condicao";
  div.innerHTML = `<div class="cabeca-condicao"><span class="tipo-condicao"><span class="icone" aria-hidden="true"></span><span class="titulo"></span></span>
      <button type="button" class="remover-condicao icone" aria-label="Remover condição">close</button></div>
    ${modelo.html()}
    <div class="acoes-condicao"><label class="chip"><input type="checkbox">Negar</label>
      <button type="button" class="botao testar-condicao"><span class="icone" aria-hidden="true">play_arrow</span>Testar agora</button></div>
    <output class="resultado-teste" aria-live="polite"></output>`;
  div.querySelector(".tipo-condicao .icone").textContent = modelo.icone;
  div.querySelector(".tipo-condicao .titulo").textContent = modelo.titulo;
  const negar = div.querySelector(".acoes-condicao input"), resultado = div.querySelector(".resultado-teste");
  negar.checked = c.negar;
  const mudou = () => {
    resultado.textContent = ""; // o resultado de antes era de outra condição
    atualizarCartao(cartaoDe(b.id), b);
  };
  modelo.ligar(div, c, mudou, b);
  negar.onchange = () => { c.negar = negar.checked; mudou(); };
  div.querySelector(".remover-condicao").onclick = () => {
    b.condicoes.splice(i, 1);
    mostrarDecisao(b);
    atualizarCartao(cartaoDe(b.id), b);
  };
  div.querySelector(".testar-condicao").onclick = async () => {
    const teste = await api().testar_condicao({ ...c });
    if (teste.motivo) return avisar(teste.motivo, true);
    resultado.textContent = teste.resultado ? "Verdadeiro" : "Falso";
    resultado.dataset.valor = teste.resultado;
  };
  return div;
}

function mostrarDecisao(b) {
  $("#dica-juncao").textContent = b.tipo === "decisao"
    ? "Com “E”, todas precisam ser verdadeiras. Com “Ou”, basta uma. A decisão segue pelo ENTÃO se o teste der verdadeiro e pelo SENÃO se der falso."
    : "Com “E”, todas precisam ser verdadeiras. Com “Ou”, basta uma. As condições são testadas antes de cada volta; quando dão verdadeiro, o laço termina.";
  for (const r of painel.querySelectorAll("[name=juncao]")) r.checked = r.value === b.juncao;
  $("#condicoes").replaceChildren(...b.condicoes.map((c, i) => criarCondicao(b, c, i)));
  lerAbertos().then(() => {
    if (selecionado !== b.id) return;
    [...$("#condicoes").children].forEach((div, i) => b.condicoes[i]?.tipo === "app" && preencherApps(div.querySelector("select"), b.condicoes[i]));
  });
}

$("#adicionar-condicao").onclick = async () => {
  const b = bloco(selecionado);
  if (!b?.condicoes) return;
  await lerAbertos();
  b.condicoes.push(CONDICOES.app.nova());
  mostrarDecisao(b);
  atualizarCartao(cartaoDe(b.id), b);
};
for (const tipo of ["cor", "imagem", "texto", "variavel"]) {
  $(`#adicionar-condicao-${tipo}`).onclick = () => {
    const b = bloco(selecionado);
    if (!b?.condicoes) return;
    b.condicoes.push(CONDICOES[tipo].nova());
    mostrarDecisao(b);
    atualizarCartao(cartaoDe(b.id), b);
  };
}
for (const r of painel.querySelectorAll("[name=juncao]")) r.onchange = () => ajustar({ juncao: r.value });

/* os laços: quantas vezes, e o limite opcional do "Repetir até" */
$("#vezes").max = LIMITES.vezes.max;
$("#vezes").oninput = () => {
  const n = $("#vezes").value === "" ? NaN : Number($("#vezes").value);
  if (Number.isInteger(n) && dentro($("#vezes"), n)) ajustar({ vezes: n }); // fora disso, vale o último número bom
};
$("#vezes").onblur = () => { $("#vezes").value = bloco(selecionado)?.vezes ?? ""; };

function mostrarLimite(b) {
  const [tipo, n] = Object.entries(b.limite ?? {})[0] ?? ["nenhum"];
  for (const r of painel.querySelectorAll("[name=limite]")) r.checked = r.value === tipo;
  const campo = $("#limite-valor");
  campo.hidden = tipo === "nenhum";
  campo.value = n ?? "";
  campo.max = LIMITES[tipo]?.max ?? "";
  campo.setAttribute("aria-label", tipo === "nenhum" ? "Limite" : `Limite de ${tipo}`);
}
for (const r of painel.querySelectorAll("[name=limite]")) {
  r.onchange = () => {
    ajustar({ limite: r.value === "nenhum" ? null : { [r.value]: r.value === "voltas" ? 10 : 60 } });
    const b = bloco(selecionado);
    if (r.value === "nenhum" && "editavel" in b) { // sem limite não há número para mudar por fora
      delete b.editavel;
      atualizarCartao(cartaoDe(b.id), b);
    }
    mostrarLimite(b);
    mostrarEditavelDoLaco(b);
    if (r.value !== "nenhum") $("#limite-valor").focus();
  };
}
$("#limite-valor").oninput = () => {
  const b = bloco(selecionado), tipo = Object.keys(b?.limite ?? {})[0], n = $("#limite-valor").value === "" ? NaN : Number($("#limite-valor").value);
  if (tipo && Number.isInteger(n) && n >= 1 && n <= LIMITES[tipo].max) ajustar({ limite: { [tipo]: n } });
};
$("#limite-valor").onblur = () => { const b = bloco(selecionado); if (b) mostrarLimite(b); };

/** Um nome livre para um editável novo: `base` seguido do primeiro número que nenhum laço nem condição editável usa. */
function nomeDeEditavel(base) {
  const usados = new Set([...percorrer()].flatMap((o) => [o, ...(o.condicoes ?? [])]).filter((o) => o.editavel).map((o) => o.editavel.toLowerCase()));
  let n = 1;
  while (usados.has(`${base}${n}`)) n++;
  return `${base}${n}`;
}

/** O editável trocou de nome: guarda de onde veio, para os valores próprios dos outros fluxos o seguirem. */
function renomearEditavel(antigo, novo) {
  const trocas = estado.editaveisRenomeados;
  const origem = Object.keys(trocas).find((o) => trocas[o] === antigo) ?? antigo; // renomeado de novo: segue o nome de quando abriu
  trocas[origem] = novo;
}

/* a condição de imagem editável por fora: como o laço, um nome único entre os editáveis (ADR 0008); a com print temporário não tem */
function ligarEditavel(div, c, mudou, temporario) {
  const caixa = div.querySelector(".condicao-editavel"), nome = div.querySelector(".nome-editavel input");
  const mostrar = () => {
    caixa.checked = c.editavel !== undefined;
    for (const e of div.querySelectorAll(".nome-editavel")) e.hidden = !caixa.checked;
    nome.value = c.editavel ?? "";
  };
  div.querySelector(".parte-editavel").hidden = temporario;
  mostrar();
  caixa.onchange = () => {
    if (caixa.checked) c.editavel = nomeDeEditavel("condicao");
    else delete c.editavel;
    mostrar();
    mudou();
    if (caixa.checked) nome.select();
  };
  nome.oninput = () => {
    const novo = nome.value.trim();
    renomearEditavel(c.editavel, novo);
    c.editavel = novo;
    mudou();
  };
}

/* o laço editável por fora: um nome, único entre os editáveis, pelo qual o fluxo de fora acha o laço (ADR 0008) */
function mostrarEditavelDoLaco(b) {
  $("#parte-laco-editavel").hidden = b.tipo === "repetir_ate" && b.limite === null;
  $("#laco-editavel").checked = "editavel" in b;
  $("#nome-laco-editavel").hidden = !("editavel" in b);
  $("#laco-editavel-nome").value = b.editavel ?? "";
}
$("#laco-editavel").onchange = () => {
  const b = bloco(selecionado);
  if (!b) return;
  if ($("#laco-editavel").checked) b.editavel = nomeDeEditavel("laco");
  else delete b.editavel;
  atualizarCartao(cartaoDe(b.id), b);
  mostrarEditavelDoLaco(b);
  if (b.editavel) $("#laco-editavel-nome").select();
};
$("#laco-editavel-nome").oninput = () => {
  const b = bloco(selecionado), novo = $("#laco-editavel-nome").value.trim();
  if (!b || !("editavel" in b)) return;
  renomearEditavel(b.editavel, novo);
  ajustar({ editavel: novo });
};
