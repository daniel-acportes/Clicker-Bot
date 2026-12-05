/* fluxos */
const modalFluxo = $("#fluxo"), formFluxo = $("#fluxo form"), listaItens = $("#itens-fluxo");
const corpoFluxo = modalFluxo.querySelector(".corpo"), lugar = modalFluxo.querySelector(".lugar");
let fluxos = []; // como o App os devolveu
let salvas = new Set(); // nomes das gravações que existem, para apontar a que sumiu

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

const textoDe = (velocidade, ciclos) => [
  velocidade !== 1 && `${String(velocidade).replace(".", ",")}×`,
  ciclos === null ? "até avançar" : ciclos !== 1 && `${ciclos} ciclos`,
].filter(Boolean).join(" · ");

function ajustesDe(li) {
  const [velocidade, ciclos, ateAvancar] = li.querySelectorAll(".campos input");
  return { velocidade, ciclos, ateAvancar };
}

function mostrarResumo(li) {
  const { velocidade, ciclos, ateAvancar } = ajustesDe(li);
  ciclos.disabled = ateAvancar.checked;
  const texto = textoDe(Number(velocidade.value), ateAvancar.checked ? null : Number(ciclos.value));
  const resumo = li.querySelector(".resumo");
  resumo.hidden = !texto;
  resumo.textContent = texto;
  li.querySelector(".ajustar").classList.toggle("alterado", Boolean(texto));
}

function renumerar() {
  const todos = [...listaItens.children];
  todos.forEach((li, i) => (li.querySelector(".posicao").textContent = i + 1));
  modalFluxo.querySelector(".contagem").textContent = todos.length ? `(${todos.length})` : "";
  $("#vazio-itens").hidden = todos.length > 0;
}

function anunciar(texto) {
  const lugarDoAnuncio = $("#anuncio-fluxo");
  lugarDoAnuncio.textContent = "";
  lugarDoAnuncio.textContent = texto;
}

function criarItem({ nome, velocidade = 1, ciclos = 1 }) {
  const li = $("#modelo-item-fluxo").content.cloneNode(true).firstElementChild;
  const { velocidade: campoVelocidade, ciclos: campoCiclos, ateAvancar } = ajustesDe(li);
  const [alca, ajustar, tirar] = li.querySelectorAll(".alca, .ajustar, .tirar");
  li.dataset.nome = nome;
  li.querySelector(".nome-item").textContent = nome;
  alca.setAttribute("aria-label", `Mover ${nome}`);
  ajustar.setAttribute("aria-label", `Ajustar ${nome}`);
  tirar.setAttribute("aria-label", `Tirar ${nome} do fluxo`);
  campoVelocidade.value = velocidade;
  campoCiclos.value = ciclos ?? 1;
  ateAvancar.checked = ciclos === null;
  if (salvas.has(nome)) li.querySelector(".ausente-nota").remove();
  else li.classList.add("ausente");
  mostrarResumo(li);
  li.querySelector(".campos").addEventListener("input", () => mostrarResumo(li));
  ajustar.onclick = () => {
    const aberto = ajustar.getAttribute("aria-expanded") !== "true";
    ajustar.setAttribute("aria-expanded", aberto);
    li.querySelector(".ajustes-item").inert = !aberto;
  };
  tirar.onclick = () => tirarItem(li);
  alca.onkeydown = (evento) => moverComSetas(evento, li, alca);
  alca.addEventListener("pointerdown", (evento) => comecarPressao(evento, li, alca));
  return li;
}

async function tirarItem(li) {
  if (li.matches(".saindo")) return;
  li.classList.add("saindo");
  const proximo = li.nextElementSibling ?? li.previousElementSibling;
  await li.animate(
    { opacity: [1, 0], transform: ["none", "scale(.9)"] },
    { duration: ms(250), easing: "ease-in-out", fill: "forwards" },
  ).finished;
  const antes = posicoes(listaItens, porElemento);
  li.remove();
  renumerar();
  deslizar(listaItens, antes, porElemento);
  (proximo?.querySelector(".tirar") ?? formFluxo.nome).focus({ preventScroll: true });
}

function adicionar(nome) {
  const li = criarItem({ nome });
  listaItens.append(li);
  renumerar();
  li.animate(
    { opacity: [0, 1], transform: ["translateY(14px) scale(.92)", "none"] },
    { duration: ms(500), easing: "cubic-bezier(0.34, 1.56, 0.64, 1)" },
  );
  li.scrollIntoView({ block: "nearest", behavior: semMovimento.matches ? "auto" : "smooth" });
  anunciar(`${nome} adicionada na posição ${listaItens.children.length}.`);
}

function moverComSetas(evento, li, alca) {
  const passo = { ArrowUp: -1, ArrowDown: 1 }[evento.key];
  if (!passo) return;
  evento.preventDefault();
  const todos = [...listaItens.children], i = todos.indexOf(li), vizinho = todos[i + passo];
  if (!vizinho) return;
  const antes = posicoes(listaItens, porElemento);
  if (passo > 0) vizinho.after(li);
  else vizinho.before(li);
  deslizar(listaItens, antes, porElemento);
  renumerar();
  alca.focus(); // mover o nó no DOM tira o foco
  anunciar(`${li.dataset.nome}: posição ${i + passo + 1} de ${todos.length}`);
}

/* arrastar pela alça (§2.14): começa ao mover mais de 10px, Esc cancela, as bordas rolam, o alvo é tracejado */
let arraste = null; // { li, id, x0, y0, y, pegada, ativo, original, quadro }

function comecarPressao(evento, li, alca) {
  if (evento.button !== 0 || arraste) return;
  arraste = { li, id: evento.pointerId, x0: evento.clientX, y0: evento.clientY, y: evento.clientY, ativo: false };
  arraste.pegada = evento.clientY - li.getBoundingClientRect().top;
  alca.setPointerCapture(evento.pointerId);
  alca.addEventListener("pointermove", moverArraste);
  for (const tipo of ["pointerup", "pointercancel"]) alca.addEventListener(tipo, soltarArraste);
  arraste.alca = alca;
}

function moverArraste(evento) {
  arraste.y = evento.clientY;
  if (!arraste.ativo) {
    if (Math.hypot(evento.clientX - arraste.x0, evento.clientY - arraste.y0) <= 10) return;
    arraste.ativo = true;
    arraste.original = [...listaItens.children];
    arraste.li.classList.add("arrastando");
    lugar.style.transition = "none";
    posicionarLugar();
    lugar.offsetHeight; // fixa a posição inicial antes de a transição voltar
    lugar.style.transition = "";
    lugar.classList.add("visivel");
    arraste.quadro = requestAnimationFrame(rolarAoArrastar);
  }
  atualizarArraste();
}

function posicionarLugar() {
  lugar.style.top = `${arraste.li.offsetTop}px`;
  lugar.style.height = `${arraste.li.offsetHeight}px`;
}

function atualizarArraste() {
  const { li, y, pegada } = arraste;
  const topo = y - pegada; // onde o item está na tela
  const centro = topo + li.offsetHeight / 2 - listaItens.getBoundingClientRect().top;
  const antes = posicoes(listaItens, porElemento);
  let irmao, mudou = false;
  while ((irmao = li.nextElementSibling) && centro > irmao.offsetTop + irmao.offsetHeight / 2) (irmao.after(li), mudou = true);
  while ((irmao = li.previousElementSibling) && centro < irmao.offsetTop + irmao.offsetHeight / 2) (irmao.before(li), mudou = true);
  if (mudou) {
    deslizar(listaItens, antes, porElemento);
    renumerar();
    arraste.alca.setPointerCapture(arraste.id); // mover o nó no DOM solta a captura
  }
  li.style.translate = `0 ${topo - listaItens.getBoundingClientRect().top - li.offsetTop}px`;
  posicionarLugar();
}

function rolarAoArrastar() {
  const { top, bottom } = corpoFluxo.getBoundingClientRect(), zona = 48;
  const { y } = arraste;
  const empurrao = y < top + zona ? y - top - zona : y > bottom - zona ? y - bottom + zona : 0;
  if (empurrao) {
    corpoFluxo.scrollTop += Math.sign(empurrao) * Math.min(18, 3 + Math.abs(empurrao) / 3);
    atualizarArraste();
  }
  arraste.quadro = requestAnimationFrame(rolarAoArrastar);
}

function soltarArraste(evento, cancelar = false) {
  const { li, alca, ativo, original, quadro } = arraste;
  arraste = null;
  cancelAnimationFrame(quadro);
  alca.removeEventListener("pointermove", moverArraste);
  for (const tipo of ["pointerup", "pointercancel"]) alca.removeEventListener(tipo, soltarArraste);
  if (!ativo) return;
  const antes = posicoes(listaItens, porElemento); // o item solto parte de onde o ponteiro o deixou
  if (cancelar || evento?.type === "pointercancel") for (const item of original) if (item.isConnected) listaItens.append(item); // um deles pode ter sido tirado
  li.classList.remove("arrastando");
  li.style.translate = "";
  lugar.classList.remove("visivel");
  deslizar(listaItens, antes, porElemento);
  renumerar();
}

document.addEventListener("keydown", (evento) => {
  if (evento.key !== "Escape" || !arraste?.ativo) return;
  evento.preventDefault();
  evento.stopPropagation();
  soltarArraste(null, true);
}, true);
modalFluxo.addEventListener("cancel", (evento) => { if (arraste?.ativo) evento.preventDefault(); });
modalFluxo.addEventListener("close", () => arraste && soltarArraste(null, true));

/* a janela */
listaItens.addEventListener("keydown", (evento) => {
  const campo = evento.target.closest(".ajustes-item input");
  if (evento.key !== "Enter" || !campo) return;
  evento.preventDefault(); // Enter num ajuste confirma o valor; só o botão Salvar (ou Enter no nome) salva o fluxo
  const li = campo.closest(".item-fluxo");
  const valido = [...li.querySelectorAll(".campos input[type=number]")].every((c) => c.disabled || (c.value !== "" && c.checkValidity()));
  if (valido) modalFluxo.querySelector(".erro").hidden = true;
  else recusar(modalFluxo, `${li.dataset.nome}: a velocidade vai de 0,2× a 4×, e os ciclos de 1 a 99.`);
});

/* gravações oferecidas: busca por nome e filtro de partição só escondem opções, nunca mexem no fluxo */
const buscaSalvas = $("#busca-salvas input"), filtroSalvas = $("#busca-salvas select");
const SEM_PARTICAO = " sem"; // nenhum nome de partição começa com espaço
let ofertas = []; // [{ opcao, nome (sem acento), particao }]

function filtrarSalvas() {
  const q = semAcento(buscaSalvas.value.trim()), p = filtroSalvas.value;
  let achou = false;
  for (const o of ofertas) {
    o.opcao.hidden = !(o.nome.includes(q) && (!p || (p === SEM_PARTICAO ? !o.particao : o.particao === p)));
    achou ||= !o.opcao.hidden;
  }
  $("#sem-resultado").hidden = achou || !ofertas.length;
}

buscaSalvas.oninput = filtroSalvas.onchange = filtrarSalvas;
buscaSalvas.onkeydown = (evento) => { if (evento.key === "Enter") evento.preventDefault(); }; // não salva a janela
$("#sem-resultado button").onclick = () => {
  buscaSalvas.value = filtroSalvas.value = "";
  filtrarSalvas();
  buscaSalvas.focus();
};

/** As gravações que a janela oferece para o fluxo. */
async function mostrarSalvas() {
  const { gravacoes, particoes } = await api().listar();
  salvas = new Set(gravacoes.map((g) => g.nome));
  ofertas = gravacoes.map(({ nome, icone, particao }) => {
    const opcao = document.createElement("button");
    opcao.type = "button";
    opcao.className = "opcao";
    opcao.setAttribute("aria-label", `Adicionar ${nome}`);
    opcao.innerHTML = '<span class="icone" aria-hidden="true"></span><span class="texto"></span>';
    opcao.querySelector(".icone").textContent = icone || "article";
    opcao.querySelector(".texto").textContent = nome;
    opcao.onclick = () => adicionar(nome);
    return { opcao, nome: semAcento(nome), particao };
  });
  $("#gravacoes-salvas").replaceChildren(...ofertas.map((o) => o.opcao));
  filtroSalvas.replaceChildren(new Option("Todas as partições", ""), new Option("Sem partição", SEM_PARTICAO), ...particoes.map((p) => new Option(p, p)));
  filtroSalvas.parentElement.hidden = !particoes.length;
  buscaSalvas.value = filtroSalvas.value = "";
  $("#busca-salvas").hidden = !gravacoes.length;
  $("#gravacoes-salvas").hidden = !gravacoes.length;
  $("#sem-resultado").hidden = true;
  $("#sem-salvas").hidden = gravacoes.length > 0;
}

async function abrirFluxo(fluxo = null) {
  await mostrarSalvas();
  modalFluxo.dataset.original = fluxo?.nome ?? "";
  $("#titulo-fluxo").textContent = fluxo ? "Editar fluxo" : "Novo fluxo";
  seletorFluxo.definir(fluxo?.icone ?? "account_tree");
  particaoFluxo.definir("fluxo", fluxo?.particao ?? null);
  formFluxo.nome.value = fluxo?.nome ?? "";
  listaItens.replaceChildren(...(fluxo?.gravacoes ?? []).map(criarItem));
  corpoFluxo.scrollTop = 0;
  anunciar("");
  renumerar();
  const fechou = abrir(modalFluxo);
  if (fluxo) formFluxo.nome.select();
  if (await fechou !== "ok") return;
  const antes = posicoes($("#lista-fluxos")), novo = modalFluxo.dataset.novo;
  if (fluxo) {
    antes.set(novo, antes.get(fluxo.nome));
    if (novo !== fluxo.nome) antes.delete(fluxo.nome);
  }
  await carregarFluxos(antes);
  $(`#lista-fluxos .gravacao[data-nome="${CSS.escape(novo)}"] .selecionar`)?.focus({ preventScroll: true });
}

formFluxo.onsubmit = async (evento) => {
  evento.preventDefault();
  const dados = [...listaItens.querySelectorAll(".item-fluxo:not(.saindo)")].map((li) => {
    const { velocidade, ciclos, ateAvancar } = ajustesDe(li);
    return { nome: li.dataset.nome, velocidade: Number(velocidade.value), ciclos: ateAvancar.checked ? null : Number(ciclos.value) };
  });
  const motivo = await api().salvar_fluxo(formFluxo.nome.value, dados, modalFluxo.dataset.original || null, seletorFluxo.valor, particaoFluxo.valor);
  if (motivo) return recusar(modalFluxo, motivo);
  modalFluxo.dataset.novo = formFluxo.nome.value.trim();
  modalFluxo.close("ok");
};

$("#novo-fluxo").onclick = () => abrirFluxo();
