/* editor de fluxos (janela própria). Fala com o mesmo App da janela principal; base.js e aparencia.js são os mesmos dela. */
const campoNome = $("#nome-fluxo"), fila = $("#fila"), painel = $("#painel"), area = $("#area"), mundo = $("#mundo"), marcador = $("#marcador-bloco");
const botaoMais = $("#novo-bloco"), torre = $("#torre"), menu = $("#menu");
const modalIcone = $("#icone"), modalFechar = $("#fechar-editor"), modalDescartar = $("#descartar-editor");
const seletorIcone = criarSeletor($("#icone [data-seletor-icone]"));
const ICONE_DO_BLOCO = { gravacao: "ads_click", clique: "mouse", teclas: "keyboard", texto: "text_fields", esperar: "timer", rolar: "swap_vert", print: "screenshot_monitor" };
// As ações da torre: título do cartão, o nome na torre e o bloco novo (que salvar recusa enquanto estiver incompleto).
const ACOES = {
  clique: { titulo: "Clique", oferta: "Clique", novo: () => ({ tipo: "clique", botao: "left", duplo: false, x: null, y: null }) },
  teclas: { titulo: "Teclas", oferta: "Combinação de teclas", novo: () => ({ tipo: "teclas", atalho: null }) },
  texto: { titulo: "Digitar", oferta: "Digitar texto", novo: () => ({ tipo: "texto", texto: "" }) },
  esperar: { titulo: "Esperar", oferta: "Esperar", novo: () => ({ tipo: "esperar", segundos: 1 }) },
  rolar: { titulo: "Rolar", oferta: "Rolar", novo: () => ({ tipo: "rolar", direcao: "baixo", cliques: 3 }) },
  print: { titulo: "Print", oferta: "Print guardado", novo: () => ({ tipo: "print" }) },
};
const tituloDe = (b) => (b.tipo === "gravacao" ? b.nome : ACOES[b.tipo].titulo);

let estado = { original: null, icone: "account_tree", blocos: [], resolucao: null }; // os blocos levam um `id` só da tela; `resolucao`: a da tela em que os pontos foram marcados
let nenhumaAlteracao = ""; // serializar() de quando o editor abriu ou salvou
let selecionado = null; // id do bloco
let proximoId = 1;
let existentes = new Set(); // nomes das gravações que existem, para apontar a que sumiu
let ofertas = []; // { opcao, nome (sem acento) } da torre

const temPontos = () => estado.blocos.some((b) => b.tipo === "clique");
const serializar = () => JSON.stringify({
  nome: campoNome.value.trim(), icone: estado.icone, blocos: estado.blocos.map(({ id, ...bloco }) => bloco), resolucao: temPontos() ? estado.resolucao : null, // sem pontos, o fluxo não tem resolução
});
const sujo = () => serializar() !== nenhumaAlteracao;
const bloco = (id) => estado.blocos.find((b) => b.id === id);
const comId = (b) => ({ ...b, id: proximoId++ });
const numero = (n) => String(n).replace(".", ",");

const BOTAO_DO_CLIQUE = { left: "esquerdo", right: "direito", middle: "do meio" };
const RESUMOS = {
  clique: ({ botao, duplo, x, y }) => (x === null ? "Marque o ponto" : `Clique${duplo ? " duplo" : ""} ${BOTAO_DO_CLIQUE[botao]} em ${x}, ${y}`),
  gravacao: ({ velocidade, ciclos }) => `Gravação · ${numero(velocidade)}× · ${ciclos === null ? "até avançar" : `${ciclos} ${ciclos === 1 ? "ciclo" : "ciclos"}`}`,
  teclas: ({ atalho }) => atalho?.nome ?? "Escolha as teclas",
  texto: ({ texto }) => (texto ? `Digitar '${texto.length > 40 ? `${texto.slice(0, 40)}…` : texto}'` : "Escreva o texto"),
  esperar: ({ segundos }) => `Esperar ${numero(segundos)} s`,
  rolar: ({ direcao, cliques }) => `Rolar ${cliques} para ${direcao}`,
  print: () => "Print guardado",
};
const resumoDe = (b) => RESUMOS[b.tipo](b);

/* a fila de cartões ligados por setas */
function criarCartao(b) {
  const li = document.createElement("li");
  li.className = "bloco";
  li.dataset.id = b.id;
  li.innerHTML = `<div class="cartao">
    <button type="button" class="selecionar-bloco">
      <span class="tipo-bloco" aria-hidden="true"><span class="icone"></span></span>
      <span class="textos-bloco"><span class="titulo-bloco"></span><span class="resumo-bloco"></span>
        <span class="nota-ausente"><span class="icone" aria-hidden="true">warning</span>Essa gravação não existe mais.</span></span>
    </button>
    <button type="button" class="mais-bloco icone" aria-haspopup="menu" aria-expanded="false" aria-label="Ações do bloco">more_horiz</button>
  </div>`;
  const cartao = li.querySelector(".cartao");
  li.querySelector(".tipo-bloco .icone").textContent = ICONE_DO_BLOCO[b.tipo];
  li.querySelector(".titulo-bloco").textContent = tituloDe(b);
  li.querySelector(".selecionar-bloco").setAttribute("aria-label", `${tituloDe(b)}. ${resumoDe(b)}`);
  li.querySelector(".selecionar-bloco").onclick = () => selecionar(b.id);
  const mais = li.querySelector(".mais-bloco");
  mais.setAttribute("aria-label", `Ações de ${tituloDe(b)}`);
  mais.onclick = () => abrirMenu(mais, [
    { icone: "content_copy", titulo: "Duplicar", acao: () => duplicar(b.id) },
    { icone: "delete", titulo: "Apagar", acao: () => apagar(b.id), destrutiva: true },
  ], cartao);
  atualizarCartao(li, b);
  return li;
}

function atualizarCartao(li, b) {
  const cartao = li.querySelector(".cartao");
  li.querySelector(".resumo-bloco").textContent = resumoDe(b);
  li.querySelector(".selecionar-bloco").setAttribute("aria-label", `${tituloDe(b)}. ${resumoDe(b)}`);
  cartao.toggleAttribute("data-selecionado", b.id === selecionado);
  li.querySelector(".selecionar-bloco").setAttribute("aria-pressed", b.id === selecionado);
  const ausente = b.tipo === "gravacao" && !existentes.has(b.nome);
  cartao.classList.toggle("ausente", ausente);
  li.querySelector(".nota-ausente").hidden = !ausente;
}

const cartaoDe = (id) => fila.querySelector(`.bloco[data-id="${id}"]`);

/** Refaz a fila. Os cartões que já estavam deslizam até o lugar novo (FLIP); `novos` entram com mola. */
function desenhar(novos = []) {
  const antes = new Map([...fila.querySelectorAll(".bloco")].map((li) => [li.dataset.id, li.getBoundingClientRect()]));
  const partes = [];
  estado.blocos.forEach((b, i) => {
    if (i) {
      const seta = document.createElement("li");
      seta.className = "ligacao";
      seta.setAttribute("aria-hidden", "true");
      seta.innerHTML = '<span class="icone">arrow_downward</span>';
      partes.push(seta);
    }
    const li = criarCartao(b);
    if (novos.includes(b.id)) li.classList.add("novo");
    partes.push(li);
  });
  fila.replaceChildren(...partes);
  $("#vazio-blocos").hidden = estado.blocos.length > 0;
  for (const li of fila.querySelectorAll(".bloco:not(.novo)")) {
    const velho = antes.get(li.dataset.id);
    if (!velho) continue;
    const dy = (velho.top - li.getBoundingClientRect().top) / vista.z; // a tela mede em pixels da tela; o translate, nos do quadro
    if (dy) li.animate({ translate: [`0 ${dy}px`, "0 0"] }, { duration: ms(500), easing: "cubic-bezier(0.22, 1, 0.36, 1)" });
  }
}

/* selecionar e o painel lateral */
function selecionar(id, { abrirPainel = true } = {}) {
  cancelarEscolhaDeTeclas();
  selecionado = id;
  for (const b of estado.blocos) {
    const li = cartaoDe(b.id);
    if (li) atualizarCartao(li, b);
    li?.querySelector(".cartao").classList.remove("recusado");
  }
  const b = id === null ? null : bloco(id);
  const aberto = Boolean(b) && abrirPainel;
  document.body.toggleAttribute("data-painel", aberto);
  painel.inert = !aberto;
  if (!b) return;
  painel.querySelector(".alvo-titulo").textContent = tituloDe(b);
  painel.querySelector(".tipo").textContent = b.tipo === "gravacao" ? "Gravação" : "Ação";
  for (const parte of painel.querySelectorAll("[data-tipo]")) parte.hidden = parte.dataset.tipo !== b.tipo;
  if (b.tipo === "gravacao") {
    $("#velocidade").value = b.velocidade;
    mostrarVelocidade();
    mostrarCiclos(b);
  }
  for (const r of painel.querySelectorAll("[name=botao]")) r.checked = r.value === b.botao;
  $("#duplo").checked = b.duplo === true;
  mostrarPonto(b);
  $("#texto").value = b.texto ?? "";
  $("#segundos").value = b.segundos ?? "";
  $("#cliques").value = b.cliques ?? "";
  for (const r of painel.querySelectorAll("[name=direcao]")) r.checked = r.value === b.direcao;
  mostrarTeclas(b);
  if (abrirPainel) revelar(cartaoDe(id)); // o painel cobre a direita: o cartão não pode ficar atrás dele
}

function mostrarVelocidade() {
  const campo = $("#velocidade"), { min, max } = campo;
  campo.style.setProperty("--p", `${(campo.value - min) / (max - min) * 100}%`);
  $("#velocidade-valor").textContent = `${numero(Number(campo.value))}×`;
}

function mostrarCiclos(b) {
  $("#ate-avancar").checked = b.ciclos === null;
  $("#ciclos").disabled = b.ciclos === null;
  $("#ciclos").value = b.ciclos ?? 1;
}

/** Um ajuste do painel vale na hora no bloco e no cartão. */
function ajustar(mudanca) {
  const b = bloco(selecionado);
  if (!b) return;
  Object.assign(b, mudanca);
  const li = cartaoDe(b.id);
  if (li) atualizarCartao(li, b);
}

$("#velocidade").oninput = () => {
  mostrarVelocidade();
  ajustar({ velocidade: Number($("#velocidade").value) });
};
$("#ciclos").oninput = () => {
  const n = $("#ciclos").value === "" ? NaN : Number($("#ciclos").value);
  if (Number.isInteger(n) && n >= 1 && n <= 99) ajustar({ ciclos: n }); // fora disso, vale o último número bom
};
$("#ciclos").onblur = () => mostrarCiclos(bloco(selecionado) ?? { ciclos: 1 });
$("#ate-avancar").onchange = () => {
  const ate = $("#ate-avancar").checked;
  ajustar({ ciclos: ate ? null : 1 });
  mostrarCiclos(bloco(selecionado));
  if (!ate) $("#ciclos").focus();
};
painel.querySelector(".fechar").onclick = () => selecionar(null);

/* os campos das ações: o que não é um valor aceito não vale, e fica o último bom */
$("#texto").oninput = () => ajustar({ texto: $("#texto").value });
$("#segundos").oninput = () => {
  const n = Math.round(Number($("#segundos").value) * 10) / 10;
  if ($("#segundos").value !== "" && n >= 0.1 && n <= 3600) ajustar({ segundos: n });
};
$("#cliques").oninput = () => {
  const n = $("#cliques").value === "" ? NaN : Number($("#cliques").value);
  if (Number.isInteger(n) && n >= 1 && n <= 99) ajustar({ cliques: n });
};
for (const campo of [$("#segundos"), $("#cliques")]) campo.onblur = () => { campo.value = bloco(selecionado)?.[campo.id === "cliques" ? "cliques" : "segundos"] ?? ""; };
for (const r of painel.querySelectorAll("[name=direcao]")) r.onchange = () => ajustar({ direcao: r.value });
for (const r of painel.querySelectorAll("[name=botao]")) r.onchange = () => ajustar({ botao: r.value });
$("#duplo").onchange = () => ajustar({ duplo: $("#duplo").checked });

/* marcar na tela: o App esconde o editor e abre o print; a página busca o resultado a cada 100 ms, como na escolha de teclas */
let buscaDaMarcacao = null;

function mostrarPonto(b) {
  $("#ponto-clique").textContent = b.x === null || b.x === undefined ? "Nenhum ponto marcado" : `X ${b.x} · Y ${b.y}`;
}

$("#marcar-na-tela").onclick = async () => {
  const b = bloco(selecionado);
  if (!b || buscaDaMarcacao !== null) return;
  const motivo = await api().iniciar_marcacao(estado.resolucao);
  if (motivo) return avisar(motivo, true);
  buscaDaMarcacao = setInterval(async () => {
    const marcado = await api().marcacao();
    if (!marcado) return;
    clearInterval(buscaDaMarcacao);
    buscaDaMarcacao = null;
    if (marcado.cancelada) return;
    estado.resolucao ??= marcado.resolucao; // o primeiro ponto define a resolução do fluxo
    const [x, y] = marcado.ponto ?? [marcado.area[0] + Math.floor(marcado.area[2] / 2), marcado.area[1] + Math.floor(marcado.area[3] / 2)];
    const alvo = bloco(b.id);
    if (!alvo) return;
    Object.assign(alvo, { x, y });
    atualizarCartao(cartaoDe(alvo.id), alvo);
    if (selecionado === alvo.id) mostrarPonto(alvo);
  }, 100);
};

/* a combinação de teclas: o App espera o aperto e a página o busca a cada 100 ms; Esc cancela */
let buscaDeTeclas = null;
const botaoTeclas = $("#escolher-teclas");

function mostrarTeclas(b) {
  botaoTeclas.toggleAttribute("data-escolhendo", buscaDeTeclas !== null);
  botaoTeclas.querySelector(".teclas-atuais").textContent = buscaDeTeclas !== null ? "Aperte as teclas…" : b.atalho?.nome ?? "Escolher teclas";
}

function cancelarEscolhaDeTeclas() {
  if (buscaDeTeclas === null) return false;
  clearInterval(buscaDeTeclas);
  buscaDeTeclas = null;
  api().cancelar_escolha();
  return true;
}

botaoTeclas.onclick = async () => {
  const b = bloco(selecionado);
  if (!b || cancelarEscolhaDeTeclas()) return b && mostrarTeclas(b);
  const motivo = await api().escolher_teclas();
  if (motivo) return avisar(motivo, true);
  const alvo = b.id;
  buscaDeTeclas = setInterval(async () => {
    const atalho = await api().teclas_escolhidas();
    if (!atalho || buscaDeTeclas === null) return;
    clearInterval(buscaDeTeclas);
    buscaDeTeclas = null;
    const escolhido = bloco(alvo);
    if (escolhido) Object.assign(escolhido, { atalho });
    if (escolhido) atualizarCartao(cartaoDe(alvo), escolhido);
    if (selecionado === alvo) mostrarTeclas(escolhido);
  }, 100);
  mostrarTeclas(b);
};

/* o quadro infinito: a vista é um deslocamento (x, y, em px da tela) e uma escala (z) aplicados ao #mundo */
const ZOOM_MIN = .25, ZOOM_MAX = 2;
const vista = { x: 0, y: 0, z: 1 };
const entre = (v, a, b) => Math.min(b, Math.max(a, v));

function aplicarVista(animar = false) {
  if (animar && !semMovimento.matches) {
    mundo.classList.add("deslizando");
    mundo.addEventListener("transitionend", () => mundo.classList.remove("deslizando"), { once: true });
  } else mundo.classList.remove("deslizando");
  mundo.style.transform = `translate(${vista.x}px, ${vista.y}px) scale(${vista.z})`;
  $("#zoom-valor").textContent = `${Math.round(vista.z * 100)}%`;
}

/** Onde um ponto da tela cai no quadro (em px do quadro). */
function paraOMundo(cx, cy) {
  const r = area.getBoundingClientRect();
  return [(cx - r.left - vista.x) / vista.z, (cy - r.top - vista.y) / vista.z];
}

/** A faixa da tela que o painel lateral não cobre. */
const larguraLivre = () => area.clientWidth - (document.body.hasAttribute("data-painel") ? 392 : 0);

/** Enquadra o fluxo inteiro (sem ampliar além de 100%) na área livre. */
function centralizar({ animar = true } = {}) {
  const margem = 56, largura = larguraLivre(), altura = area.clientHeight;
  const w = fila.offsetWidth, h = Math.max(fila.offsetHeight, 1);
  vista.z = entre(Math.min(1, (largura - 2 * margem) / w, (altura - 2 * margem) / h), ZOOM_MIN, ZOOM_MAX);
  vista.x = (largura - w * vista.z) / 2;
  vista.y = fila.offsetHeight ? Math.max(margem, (altura - h * vista.z) / 2) : margem;
  aplicarVista(animar);
}

/** Leva a vista, se preciso, até o cartão ficar inteiro na área livre. */
function revelar(li) {
  if (!li) return;
  const margem = 28, largura = larguraLivre(), altura = area.clientHeight;
  const x0 = (fila.offsetLeft + li.offsetLeft) * vista.z + vista.x, y0 = (fila.offsetTop + li.offsetTop) * vista.z + vista.y;
  const x1 = x0 + li.offsetWidth * vista.z, y1 = y0 + li.offsetHeight * vista.z;
  const ajuste = (a, b, tam) => (b - a > tam - 2 * margem ? (tam - (a + b)) / 2 : a < margem ? margem - a : b > tam - margem ? tam - margem - b : 0);
  const dx = ajuste(x0, x1, largura), dy = ajuste(y0, y1, altura);
  if (!dx && !dy) return;
  vista.x += dx;
  vista.y += dy;
  aplicarVista(true);
}

$("#centralizar").onclick = () => centralizar();

area.addEventListener("wheel", (evento) => {
  evento.preventDefault();
  if (evento.ctrlKey) { // Ctrl+roda (e o beliscar do touchpad): zoom em torno do cursor
    const r = area.getBoundingClientRect(), cx = evento.clientX - r.left, cy = evento.clientY - r.top;
    const z = entre(vista.z * Math.exp(-evento.deltaY * .002), ZOOM_MIN, ZOOM_MAX);
    vista.x = cx - (cx - vista.x) * z / vista.z;
    vista.y = cy - (cy - vista.y) * z / vista.z;
    vista.z = z;
  } else {
    vista.x -= evento.shiftKey && !evento.deltaX ? evento.deltaY : evento.deltaX;
    vista.y -= evento.shiftKey && !evento.deltaX ? 0 : evento.deltaY;
  }
  aplicarVista();
}, { passive: false });

/* arrastar o fundo move a vista */
area.addEventListener("pointerdown", (evento) => {
  if (evento.button !== 0 || evento.target.closest(".bloco")) return;
  let x = evento.clientX, y = evento.clientY;
  area.classList.add("movendo");
  area.setPointerCapture(evento.pointerId);
  const mover = (e) => {
    vista.x += e.clientX - x;
    vista.y += e.clientY - y;
    x = e.clientX;
    y = e.clientY;
    aplicarVista();
  };
  const largar = () => {
    area.classList.remove("movendo");
    area.removeEventListener("pointermove", mover);
    area.removeEventListener("pointerup", largar);
    area.removeEventListener("pointercancel", largar);
  };
  area.addEventListener("pointermove", mover);
  area.addEventListener("pointerup", largar);
  area.addEventListener("pointercancel", largar);
});

/* arrastar um cartão (§2.14): começa ao mover mais de 10px, Esc cancela, as bordas rolam a vista, o alvo ganha contorno tracejado.
   O alvo é "uma posição numa fila"; cada fila é um [data-fila] com o caminho dela na árvore: [] é a principal, [2, "entao"] um ramo. */
let arrasto = null; // { li, id, x0, y0, x, y, mundo0, ativo, quadro, alvo }
let acabouDeArrastar = false; // o clique que sobra do soltar não seleciona

/** A lista de blocos de uma fila, a partir do caminho: pares (posição do bloco, nome do ramo). */
function listaDe(caminho) {
  let lista = estado.blocos;
  for (let i = 0; i < caminho.length; i += 2) lista = lista[caminho[i]][caminho[i + 1]];
  return lista;
}

fila.addEventListener("pointerdown", (evento) => {
  const li = evento.target.closest(".bloco");
  if (evento.button !== 0 || arrasto || !li || evento.target.closest(".mais-bloco")) return;
  arrasto = { li, id: Number(li.dataset.id), x0: evento.clientX, y0: evento.clientY, x: evento.clientX, y: evento.clientY, mundo0: paraOMundo(evento.clientX, evento.clientY), ativo: false };
  document.addEventListener("pointermove", moverArrasto);
  document.addEventListener("pointerup", soltarArrasto);
  document.addEventListener("pointercancel", soltarArrasto);
});

function moverArrasto(evento) {
  arrasto.x = evento.clientX;
  arrasto.y = evento.clientY;
  if (!arrasto.ativo) {
    if (Math.hypot(arrasto.x - arrasto.x0, arrasto.y - arrasto.y0) <= 10) return;
    arrasto.ativo = true;
    fecharMenu();
    arrasto.li.classList.add("arrastando");
    document.body.classList.add("arrastando-bloco");
    arrasto.quadro = requestAnimationFrame(rolarNasBordas);
  }
  atualizarArrasto();
}

function atualizarArrasto() {
  const a = arrasto, [wx, wy] = paraOMundo(a.x, a.y);
  a.li.style.translate = `${wx - a.mundo0[0]}px ${wy - a.mundo0[1]}px`;
  a.alvo = alvoDeSoltura(wx, wy);
  for (const f of document.querySelectorAll("[data-fila]")) f.classList.toggle("alvo-queda", f === a.alvo.fila);
  marcador.classList.toggle("visivel", Boolean(a.alvo.marca));
  if (a.alvo.marca) Object.assign(marcador.style, { left: `${a.alvo.marca.left}px`, width: `${a.alvo.marca.width}px`, top: `${a.alvo.marca.top}px` });
}

/** A fila mais perto do ponto e o índice onde o cartão entra nela (sem contar o próprio cartão). */
function alvoDeSoltura(wx, wy) {
  const filas = [...document.querySelectorAll("[data-fila]")];
  const distancia = (f) => (wy < f.offsetTop ? f.offsetTop - wy : wy > f.offsetTop + f.offsetHeight ? wy - f.offsetTop - f.offsetHeight : 0);
  const el = filas.reduce((a, b) => (distancia(b) < distancia(a) ? b : a));
  const cartoesDaFila = [...el.querySelectorAll(":scope > .bloco")].filter((li) => li !== arrasto.li);
  const meio = (li) => el.offsetTop + li.offsetTop + li.offsetHeight / 2;
  const achado = cartoesDaFila.findIndex((li) => wy < meio(li));
  const indice = achado < 0 ? cartoesDaFila.length : achado;
  let marca = null;
  if (cartoesDaFila.length) {
    const fim = (li) => el.offsetTop + li.offsetTop + li.offsetHeight, topo = (li) => el.offsetTop + li.offsetTop;
    const y = indice === 0 ? topo(cartoesDaFila[0]) - 23 : indice === cartoesDaFila.length ? fim(cartoesDaFila[indice - 1]) + 23 : (fim(cartoesDaFila[indice - 1]) + topo(cartoesDaFila[indice])) / 2;
    marca = { left: el.offsetLeft - 12, width: el.offsetWidth + 24, top: y - 2 };
  }
  const caminho = JSON.parse(el.dataset.fila);
  const atual = listaDe(caminho).findIndex((b) => b.id === arrasto.id);
  return { fila: el, caminho, indice, marca, mudou: atual !== indice };
}

/** Perto da borda da área a vista anda sozinha (§2.14). */
function rolarNasBordas() {
  const r = area.getBoundingClientRect(), zona = 70;
  const empurrao = (v, a, b) => (v < a + zona ? (a + zona - v) : v > b - zona ? -(v - b + zona) : 0);
  const dx = empurrao(arrasto.x, r.left, r.right), dy = empurrao(arrasto.y, r.top, r.bottom);
  if (dx || dy) {
    const passo = (d) => Math.sign(d) * Math.min(18, 3 + Math.abs(d) / 3);
    vista.x += passo(dx);
    vista.y += passo(dy);
    aplicarVista();
    atualizarArrasto();
  }
  arrasto.quadro = requestAnimationFrame(rolarNasBordas);
}

function soltarArrasto(evento, cancelar = false) {
  const a = arrasto;
  arrasto = null;
  document.removeEventListener("pointermove", moverArrasto);
  document.removeEventListener("pointerup", soltarArrasto);
  document.removeEventListener("pointercancel", soltarArrasto);
  if (!a.ativo) return;
  cancelAnimationFrame(a.quadro);
  acabouDeArrastar = true;
  const liberar = () => setTimeout(() => (acabouDeArrastar = false)); // depois do clique que vem do soltar
  if (cancelar) addEventListener("pointerup", liberar, { once: true, capture: true }); // Esc: o mouse ainda está apertado
  else liberar();
  document.body.classList.remove("arrastando-bloco");
  marcador.classList.remove("visivel");
  for (const f of document.querySelectorAll("[data-fila]")) f.classList.remove("alvo-queda");
  const desfeito = cancelar || evento?.type === "pointercancel";
  if (!desfeito && a.alvo?.mudou) {
    const origem = estado.blocos.findIndex((b) => b.id === a.id), [movido] = estado.blocos.splice(origem, 1);
    listaDe(a.alvo.caminho).splice(a.alvo.indice, 0, movido);
    a.li.classList.remove("arrastando");
    desenhar(); // o FLIP parte de onde o cartão foi solto
    return;
  }
  const de = a.li.style.translate;
  a.li.classList.remove("arrastando");
  a.li.style.translate = "";
  a.li.animate({ translate: [de, "0 0"] }, { duration: ms(400), easing: "cubic-bezier(0.34, 1.56, 0.64, 1)" });
}

fila.addEventListener("click", (evento) => {
  if (!acabouDeArrastar) return;
  evento.stopPropagation();
  evento.preventDefault();
}, true);
document.addEventListener("keydown", (evento) => {
  if (evento.key !== "Escape" || !arrasto?.ativo) return;
  evento.preventDefault();
  evento.stopPropagation();
  soltarArrasto(null, true);
}, true);

/* adicionar, duplicar e apagar */
function adicionar(bloco, { abrirPainel = false } = {}) {
  const indice = selecionado === null ? estado.blocos.length : estado.blocos.findIndex((b) => b.id === selecionado) + 1;
  const novo = comId(bloco);
  estado.blocos.splice(indice, 0, novo);
  desenhar([novo.id]);
  selecionar(novo.id, { abrirPainel: abrirPainel || !painel.inert }); // clicar no cartão é que abre o painel; adicionar em sequência não o abre a cada bloco
  revelar(cartaoDe(novo.id));
}

function duplicar(id) {
  const indice = estado.blocos.findIndex((b) => b.id === id);
  const copia = comId({ ...estado.blocos[indice] });
  estado.blocos.splice(indice + 1, 0, copia);
  desenhar([copia.id]);
  selecionar(selecionado === null ? null : copia.id, { abrirPainel: !painel.inert });
}

async function apagar(id) {
  const li = cartaoDe(id);
  if (li) {
    await li.animate({ opacity: [1, 0], transform: ["none", "scale(.9)"] }, { duration: ms(250), easing: "ease-in-out", fill: "forwards" }).finished;
  }
  estado.blocos = estado.blocos.filter((b) => b.id !== id);
  if (selecionado === id) selecionar(null);
  desenhar();
}

/* menu de ações: nasce do elemento que o abriu, com a cascata de entrada e de saída */
let ancoraDoMenu = null;
let versaoDoMenu = 0;

function abrirMenu(ancora, itens, referencia = ancora) {
  if (ancoraDoMenu === ancora) return fecharMenu({ foco: true });
  if (menu.matches(":popover-open")) menu.hidePopover();
  versaoDoMenu++;
  ancoraDoMenu = ancora;
  ancora.setAttribute("aria-expanded", "true");
  referencia.classList.add("aberto");
  menu.classList.remove("saindo");
  menu.replaceChildren(...itens.map(({ icone, titulo, acao, destrutiva }, i) => {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.setAttribute("role", "menuitem");
    botao.className = `acao${destrutiva ? " destrutiva" : ""}`;
    botao.style.setProperty("--i", i);
    botao.innerHTML = '<span class="icone" aria-hidden="true"></span><span class="titulo"></span>';
    botao.querySelector(".icone").textContent = icone;
    botao.querySelector(".titulo").textContent = titulo;
    botao.onclick = async () => {
      await fecharMenu({ foco: false });
      acao();
    };
    return botao;
  }));
  menu.referencia = referencia;
  menu.setAttribute("aria-label", ancora.getAttribute("aria-label"));
  menu.showPopover();
  const caixa = ancora.getBoundingClientRect(), folga = 12;
  const { clientWidth: largura, clientHeight: altura } = document.documentElement;
  const w = menu.offsetWidth, h = menu.offsetHeight;
  const abaixo = caixa.bottom + 8 + h <= altura - folga;
  menu.dataset.sentido = abaixo ? "abaixo" : "acima";
  menu.style.left = `${Math.max(folga, Math.min(caixa.right - w, largura - w - folga))}px`;
  menu.style.top = `${abaixo ? caixa.bottom + 8 : Math.max(folga, caixa.top - 8 - h)}px`;
  menu.querySelector(".acao").focus({ preventScroll: true });
}

async function fecharMenu({ foco = false } = {}) {
  const ancora = ancoraDoMenu;
  if (!ancora) return;
  ancoraDoMenu = null;
  const versao = ++versaoDoMenu;
  ancora.setAttribute("aria-expanded", "false");
  menu.referencia?.classList.remove("aberto");
  if (foco) ancora.focus({ preventScroll: true });
  menu.classList.add("saindo");
  await Promise.all(menu.getAnimations({ subtree: true }).map((a) => a.finished.catch(() => {})));
  if (versao !== versaoDoMenu) return;
  menu.hidePopover();
  menu.classList.remove("saindo");
}

menu.addEventListener("keydown", (evento) => {
  const acoes = [...menu.querySelectorAll(".acao")], i = acoes.indexOf(document.activeElement);
  if (evento.key === "ArrowDown" || evento.key === "ArrowUp") {
    evento.preventDefault();
    acoes[(i + (evento.key === "ArrowDown" ? 1 : -1) + acoes.length) % acoes.length].focus();
  } else if (evento.key === "Tab") {
    evento.preventDefault();
    fecharMenu({ foco: true });
  }
});

$("#abrir-menu").onclick = (evento) => abrirMenu(evento.currentTarget, [
  { icone: "save", titulo: "Salvar", acao: salvar },
  { icone: "delete_sweep", titulo: "Descartar", acao: descartar, destrutiva: true },
]);

/* a torre de blocos: Ações e Gravações estão ativas por enquanto */
let versaoDaTorre = 0;

function abrirTorre() {
  versaoDaTorre++;
  torre.classList.remove("saindo");
  if (torre.matches(":popover-open")) torre.hidePopover();
  mostrarCategorias();
  torre.showPopover();
  botaoMais.setAttribute("aria-expanded", "true");
  torre.querySelector("[data-categoria=gravacoes]").focus({ preventScroll: true });
}

async function fecharTorre({ foco = false } = {}) {
  if (!torre.matches(":popover-open") || torre.classList.contains("saindo")) return;
  const versao = ++versaoDaTorre;
  botaoMais.setAttribute("aria-expanded", "false");
  if (foco) botaoMais.focus({ preventScroll: true });
  torre.classList.add("saindo");
  await Promise.all(torre.getAnimations({ subtree: true }).map((a) => a.finished.catch(() => {})));
  if (versao !== versaoDaTorre) return;
  torre.hidePopover();
  torre.classList.remove("saindo");
}

function mostrarCategorias() {
  torre.querySelector(".categorias").hidden = false;
  torre.querySelector(".gravacoes").hidden = torre.querySelector(".acoes").hidden = true;
}

botaoMais.onclick = () => (torre.matches(":popover-open") && !torre.classList.contains("saindo") ? fecharTorre() : abrirTorre());
torre.querySelector("[data-categoria=gravacoes]").onclick = async () => {
  await lerGravacoes();
  torre.querySelector(".categorias").hidden = true;
  torre.querySelector(".gravacoes").hidden = false;
  $("#busca-gravacoes").value = "";
  filtrarGravacoes();
  $("#busca-gravacoes").focus();
};
for (const voltar of torre.querySelectorAll(".voltar")) {
  voltar.onclick = () => {
    const categoria = voltar.closest(".acoes") ? "acoes" : "gravacoes";
    mostrarCategorias();
    torre.querySelector(`[data-categoria=${categoria}]`).focus();
  };
}
$("#lista-acoes").replaceChildren(...Object.entries(ACOES).map(([tipo, { oferta, novo }]) => {
  const opcao = document.createElement("button");
  opcao.type = "button";
  opcao.className = "opcao";
  opcao.setAttribute("aria-label", `Adicionar ${oferta}`);
  opcao.innerHTML = '<span class="icone" aria-hidden="true"></span><span class="texto"></span>';
  opcao.querySelector(".icone").textContent = ICONE_DO_BLOCO[tipo];
  opcao.querySelector(".texto").textContent = oferta;
  opcao.onclick = () => {
    fecharTorre({ foco: true });
    adicionar(novo(), { abrirPainel: tipo !== "print" });
  };
  return opcao;
}));
torre.querySelector("[data-categoria=acoes]").onclick = () => {
  torre.querySelector(".categorias").hidden = true;
  torre.querySelector(".acoes").hidden = false;
  $("#lista-acoes .opcao").focus();
};

function filtrarGravacoes() {
  const achou = filtrarOfertas(ofertas, $("#busca-gravacoes").value, "");
  $("#sem-resultado").hidden = achou || !ofertas.length;
}

$("#busca-gravacoes").oninput = filtrarGravacoes;
$("#busca-gravacoes").onkeydown = (evento) => {
  if (evento.key === "Enter") ofertas.find((o) => !o.opcao.hidden)?.opcao.click();
};

/** Lê as gravações que existem agora: a torre as oferece e os cartões apontam a que sumiu. */
async function lerGravacoes() {
  const { gravacoes } = await api().listar();
  existentes = new Set(gravacoes.map((g) => g.nome));
  ofertas = gravacoes.map(({ nome, icone }) => {
    const opcao = document.createElement("button");
    opcao.type = "button";
    opcao.className = "opcao";
    opcao.setAttribute("aria-label", `Adicionar ${nome}`);
    opcao.innerHTML = '<span class="icone" aria-hidden="true"></span><span class="texto"></span>';
    opcao.querySelector(".icone").textContent = icone || "article";
    opcao.querySelector(".texto").textContent = nome;
    opcao.onclick = () => {
      fecharTorre({ foco: true });
      adicionar({ tipo: "gravacao", nome, velocidade: 1, ciclos: 1 });
    };
    return { opcao, nome: semAcento(nome) };
  });
  $("#lista-gravacoes").replaceChildren(...ofertas.map((o) => o.opcao));
  $("#lista-gravacoes").hidden = !gravacoes.length;
  $("#busca-gravacoes").hidden = !gravacoes.length;
  $("#sem-gravacoes").hidden = gravacoes.length > 0;
  for (const b of estado.blocos) {
    const li = cartaoDe(b.id);
    if (li) atualizarCartao(li, b);
  }
}

/* ícone e nome */
function mostrarIcone() {
  $("#trocar-icone .icone").textContent = estado.icone;
}

$("#trocar-icone").onclick = async () => {
  seletorIcone.definir(estado.icone);
  if (await abrir(modalIcone) === "ok" && seletorIcone.valor) {
    estado.icone = seletorIcone.valor;
    mostrarIcone();
  }
};
$("#icone form").onsubmit = (evento) => {
  evento.preventDefault();
  modalIcone.close("ok");
};
campoNome.onkeydown = (evento) => { if (evento.key === "Enter") salvar(); };

/* salvar, descartar e fechar */
function destacar(caminho) {
  const li = cartaoDe(estado.blocos[caminho[0]]?.id);
  if (!li) return;
  li.querySelector(".cartao").classList.add("recusado");
  revelar(li);
  li.animate({ translate: ["0", "-9px", "8px", "-5px", "3px", "0"] }, { duration: ms(400) });
}

function balancar(elemento) {
  elemento.animate({ translate: ["0", "-9px", "8px", "-5px", "3px", "0"] }, { duration: ms(400) });
}

/** Salva o fluxo. Devolve se salvou; senão o motivo aparece num aviso e, se é de um bloco, o cartão é destacado. */
async function salvar() {
  const { nome, icone, blocos, resolucao } = JSON.parse(serializar());
  const recusa = await api().salvar_fluxo(nome, blocos, estado.original, icone, resolucao);
  if (recusa) {
    const { motivo, caminho } = typeof recusa === "string" ? { motivo: recusa } : recusa;
    avisar(motivo, true);
    if (caminho) destacar(caminho);
    else if (/nome/i.test(motivo)) {
      campoNome.focus();
      balancar(campoNome);
    }
    return false;
  }
  estado.original = campoNome.value = nome;
  nenhumaAlteracao = serializar();
  avisar("Fluxo salvo.");
  return true;
}

function descartar() {
  if (!sujo()) return api().fechar_editor();
  return abrir(modalDescartar).then((resposta) => resposta === "ok" && api().fechar_editor());
}
modalDescartar.querySelector("form").onsubmit = (evento) => {
  evento.preventDefault();
  modalDescartar.close("ok");
};

/** O × da janela (o __main__ o cancela e chama isto): fecha direto ou pergunta o que fazer com as alterações. */
async function pedirFechar() {
  if (!sujo()) return api().fechar_editor();
  if (modalFechar.open) return;
  const resposta = await abrir(modalFechar);
  if (resposta === "salvar" && await salvar()) api().fechar_editor();
  else if (resposta === "descartar") api().fechar_editor();
}
modalFechar.querySelector(".descartar-alteracoes").onclick = () => modalFechar.close("descartar");
modalFechar.querySelector(".principal").value = "salvar";

/* teclado e foco: Delete e Esc deixam em paz quem está digitando */
const CAMPO_DE_TEXTO = 'input:not([type=range], [type=checkbox]), textarea, select, [contenteditable]';
addEventListener("keydown", (evento) => {
  if ((evento.ctrlKey || evento.metaKey) && evento.key.toLowerCase() === "s") {
    evento.preventDefault();
    salvar();
  } else if (evento.key === "Escape" && !document.querySelector("dialog[open]") && !evento.target.closest(CAMPO_DE_TEXTO)) {
    if (cancelarEscolhaDeTeclas()) mostrarTeclas(bloco(selecionado));
    else if (ancoraDoMenu) fecharMenu({ foco: true });
    else if (torre.matches(":popover-open")) fecharTorre({ foco: true });
    else if (selecionado !== null) selecionar(null);
  } else if (evento.key === "Delete" && selecionado !== null && !evento.target.closest("input, textarea, select, [contenteditable]")) {
    apagar(selecionado);
  }
});
document.addEventListener("pointerdown", (evento) => {
  if (ancoraDoMenu && !evento.target.closest("#menu, .mais-bloco, #abrir-menu")) fecharMenu();
  if (torre.matches(":popover-open") && !evento.target.closest("#torre, #novo-bloco")) fecharTorre();
  if (selecionado !== null && !evento.target.closest(".bloco, #painel, #flutuantes, #torre, #menu, #cabecalho, dialog, #aviso")) selecionar(null);
}, true);
addEventListener("resize", () => fecharMenu());
addEventListener("focus", () => lerGravacoes().catch(() => { /* fica a lista de antes */ }));

/** Chamada pelo Python. */
function aoNotificar(evento, dados) {
  if (evento === "tema") aplicar(dados);
}

async function iniciar() {
  try { aplicar(await api().tema()); } catch { /* fica o padrão */ }
  const dados = await api().dados_do_editor();
  if (!dados) return; // aberta sem o App ter pedido: nada a editar
  estado = { original: dados.original, icone: dados.icone, blocos: dados.blocos.map(comId), resolucao: dados.resolucao ?? null };
  campoNome.value = dados.nome;
  mostrarIcone();
  await lerGravacoes().catch(() => { existentes = new Set(estado.blocos.map((b) => b.nome)); });
  desenhar();
  centralizar({ animar: false });
  nenhumaAlteracao = serializar();
  if (!dados.original) campoNome.focus();
}

setTimeout(() => temaNaTela || aplicar(TEMA_PADRAO), 3000); // a ponte nunca chegou: mostra a página assim mesmo
if (window.pywebview?.api?.listar) iniciar();
else addEventListener("pywebviewready", iniciar);
