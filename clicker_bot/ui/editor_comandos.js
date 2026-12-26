/* adicionar, duplicar e apagar */
function adicionar(modelo, { abrirPainel = false } = {}) {
  let lista = estado.blocos, indice = lista.length; // sem seleção, no fim do fluxo
  if (selecionado !== null) {
    const achado = achar(selecionado);
    [lista, indice] = [achado.lista, achado.indice + 1]; // abaixo do selecionado, na fila dele
  } else if (ramoSelecionado) {
    lista = bloco(ramoSelecionado.id)[ramoSelecionado.ramo];
    indice = lista.length;
  }
  const novo = comId(modelo);
  lista.splice(indice, 0, novo);
  desenhar([novo.id]);
  selecionar(novo.id, { abrirPainel: abrirPainel || !painel.inert }); // clicar no cartão é que abre o painel; adicionar em sequência não o abre a cada bloco
  revelar(cartaoDe(novo.id));
}

function duplicar(id) {
  const { bloco: original, lista, indice } = achar(id);
  const copia = comId(structuredClone(semIds(original))); // cópia funda: as condições e os ramos de uma não são os da outra
  lista.splice(indice + 1, 0, copia);
  desenhar([copia.id]);
  selecionar(selecionado === null ? null : copia.id, { abrirPainel: !painel.inert });
}

async function apagar(id) {
  const original = bloco(id);
  if (!original) return;
  if (FILAS.some((f) => original[f]?.length)) {
    const laco = ehLaco(original);
    modalApagarDecisao.querySelector("h2").textContent = laco ? "Apagar o laço" : "Apagar a decisão";
    modalApagarDecisao.querySelector("p").textContent = laco ? "Os blocos que estão dentro deste laço também serão apagados." : "Os blocos que estão nos ramos desta decisão também serão apagados.";
    if (await abrir(modalApagarDecisao) !== "ok") return;
  }
  const li = cartaoDe(id);
  if (li) {
    await li.animate({ opacity: [1, 0], transform: ["none", "scale(.9)"] }, { duration: ms(250), easing: "ease-in-out", fill: "forwards" }).finished;
  }
  const achado = achar(id);
  if (!achado) return;
  achado.lista.splice(achado.indice, 1);
  if (selecionado !== null && !bloco(selecionado) || ramoSelecionado && !bloco(ramoSelecionado.id) || [...selecao].some((id) => !bloco(id))) selecionar(null); // o apagado, ou algo dentro dele, estava selecionado
  desenhar();
}

/** Apaga a Seleção de uma vez, sem perguntar. */
async function apagarSelecao() {
  const apagados = [...topos()];
  selecionar(null);
  await Promise.all(apagados.map((b) => cartaoDe(b.id)?.animate({ opacity: [1, 0], transform: ["none", "scale(.9)"] }, { duration: ms(250), easing: "ease-in-out", fill: "forwards" }).finished));
  for (const b of apagados) {
    const achado = achar(b.id);
    achado?.lista.splice(achado.indice, 1);
  }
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

/* a torre de blocos */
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
  for (const lista of torre.querySelectorAll("[data-de]")) lista.hidden = true;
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
torre.querySelector("[data-categoria=fluxos]").onclick = async () => {
  await lerGravacoes();
  torre.querySelector(".categorias").hidden = true;
  torre.querySelector(".fluxos").hidden = false;
  $("#lista-fluxos .opcao")?.focus();
};
for (const voltar of torre.querySelectorAll(".voltar")) {
  voltar.onclick = () => {
    const categoria = voltar.closest("[data-de]").dataset.de;
    mostrarCategorias();
    torre.querySelector(`[data-categoria=${categoria}]`).focus();
  };
}
/** As opções de uma categoria da torre: cada uma adiciona o bloco novo e fecha a torre. */
const ofertasDe = (blocos) => Object.entries(blocos).map(([tipo, { oferta, novo }]) => {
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
    if (tipo === "transcrever") avisarSemTranscritor();
  };
  return opcao;
});
$("#lista-acoes").replaceChildren(...ofertasDe(ACOES));
$("#lista-decisoes").replaceChildren(...ofertasDe(DECISOES));
$("#lista-lacos").replaceChildren(...ofertasDe(LACOS));
torre.querySelector("[data-categoria=variaveis]").onclick = () => {
  fecharTorre();
  abrirVariaveis();
  $("#nova-variavel").focus();
};
for (const categoria of ["decisoes", "lacos", "acoes"]) {
  torre.querySelector(`[data-categoria=${categoria}]`).onclick = () => {
    torre.querySelector(".categorias").hidden = true;
    torre.querySelector(`.${categoria}`).hidden = false;
    $(`#lista-${categoria} .opcao`).focus();
  };
}

function filtrarGravacoes() {
  const achou = filtrarOfertas(ofertas, $("#busca-gravacoes").value, "");
  $("#sem-resultado").hidden = achou || !ofertas.length;
}

$("#busca-gravacoes").oninput = filtrarGravacoes;
$("#busca-gravacoes").onkeydown = (evento) => {
  if (evento.key === "Enter") ofertas.find((o) => !o.opcao.hidden)?.opcao.click();
};

/** Lê as gravações e os fluxos que existem agora: a torre os oferece e os cartões apontam o que sumiu. */
async function lerGravacoes() {
  const [{ gravacoes }, { fluxos }, oferecidos] = await Promise.all([api().listar(), api().listar_fluxos(), api().fluxos_para_o_bloco(estado.original)]);
  existentes = new Set(gravacoes.map((g) => g.nome));
  fluxosExistentes = new Set(fluxos.map((f) => f.nome));
  $("#lista-fluxos").replaceChildren(...oferecidos.map(({ nome, icone }) => {
    const opcao = document.createElement("button");
    opcao.type = "button";
    opcao.className = "opcao";
    opcao.setAttribute("aria-label", `Adicionar ${nome}`);
    opcao.innerHTML = '<span class="icone" aria-hidden="true"></span><span class="texto"></span>';
    opcao.querySelector(".icone").textContent = icone || "account_tree";
    opcao.querySelector(".texto").textContent = nome;
    opcao.onclick = () => {
      fecharTorre({ foco: true });
      adicionar({ tipo: "fluxo", nome }, { abrirPainel: false });
    };
    return opcao;
  }));
  $("#lista-fluxos").hidden = !oferecidos.length;
  $("#sem-fluxos").hidden = oferecidos.length > 0;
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
  for (const b of percorrer()) {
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
  let b = estado.blocos[caminho[0]]; // [2, "entao", 0]: o bloco 2, o ramo dele e o bloco 0 do ramo
  for (let i = 1; b && i < caminho.length; i += 2) b = b[caminho[i]]?.[caminho[i + 1]];
  const li = cartaoDe(b?.id);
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
  const { nome, icone, blocos, resolucao, variaveis } = JSON.parse(serializar());
  const recusa = await api().salvar_fluxo(nome, blocos, estado.original, icone, resolucao, variaveis, estado.renomeadas, estado.editaveisRenomeados);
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
  if (agendado) conferir(); // a mudança ainda não conferida entra no Desfazer antes da foto do salvo
  estado.original = campoNome.value = nome;
  estado.renomeadas = {}; estado.editaveisRenomeados = {}; // o fluxo salvo é o novo ponto de partida dos nomes
  copias = copias.map((f) => JSON.stringify({ ...JSON.parse(f), renomeadas: {}, editaveisRenomeados: {} })); // desfazer depois de salvar não refaz a troca de nomes já gravada
  fotoAtual = foto();
  nenhumaAlteracao = serializar();
  avisar("Fluxo salvo.");
  return true;
}

function descartar() {
  if (!sujo()) return api().fechar_editor();
  return abrir(modalDescartar).then((resposta) => resposta === "ok" && api().fechar_editor());
}
modalApagarDecisao.querySelector("form").onsubmit = (evento) => {
  evento.preventDefault();
  modalApagarDecisao.close("ok");
};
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
  } else if ((evento.ctrlKey || evento.metaKey) && !evento.shiftKey && evento.key.toLowerCase() === "z" && !document.querySelector("dialog[open]")) {
    evento.preventDefault(); // também num campo: o desfazer do campo não age à parte
    desfazer();
  } else if (evento.key === "Escape" && !document.querySelector("dialog[open]") && !evento.target.closest(CAMPO_DE_TEXTO)) {
    if (cancelarEscolhaDeTeclas()) mostrarTeclas(bloco(selecionado));
    else if (ancoraDoMenu) fecharMenu({ foco: true });
    else if (torre.matches(":popover-open")) fecharTorre({ foco: true });
    else if (!painelVariaveis.inert) fecharVariaveis();
    else if (selecionado !== null || ramoSelecionado || selecao.size) selecionar(null);
  } else if (evento.key === "Delete" && (selecionado !== null || selecao.size) && !evento.target.closest("input, textarea, select, [contenteditable]")) {
    if (selecao.size) apagarSelecao();
    else apagar(selecionado);
  }
});
document.addEventListener("pointerdown", (evento) => {
  if (ancoraDoMenu && !evento.target.closest("#menu, .mais-bloco, #abrir-menu")) fecharMenu();
  if (torre.matches(":popover-open") && !evento.target.closest("#torre, #novo-bloco")) fecharTorre();
  if (evento.button === 0 && (selecionado !== null || ramoSelecionado || selecao.size) && !evento.target.closest(".bloco, #painel, #painel-variaveis, #flutuantes, #torre, #menu, #sugestoes, #cabecalho, dialog, #aviso")) selecionar(null);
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
  estado = { original: dados.original, icone: dados.icone, blocos: dados.blocos.map(comId), resolucao: dados.resolucao ?? null, variaveis: dados.variaveis ?? [], renomeadas: {}, editaveisRenomeados: {} };
  campoNome.value = dados.nome;
  mostrarIcone();
  await lerGravacoes().catch(() => { existentes = new Set([...percorrer()].map((b) => b.nome)); fluxosExistentes = existentes; });
  desenhar();
  centralizar({ animar: false });
  fotoAtual = foto();
  nenhumaAlteracao = serializar();
  if (!dados.original) campoNome.focus();
}

setTimeout(() => temaNaTela || aplicar(TEMA_PADRAO), 3000); // a ponte nunca chegou: mostra a página assim mesmo
if (window.pywebview?.api?.listar) iniciar();
else addEventListener("pywebviewready", iniciar);
