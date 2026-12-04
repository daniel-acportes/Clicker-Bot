const $ = (seletor) => document.querySelector(seletor);
const api = () => window.pywebview.api;

let fimDoAviso;
function avisar(texto, perigo = false) {
  const aviso = $("#aviso");
  aviso.querySelector(".icone").textContent = perigo ? "error" : "info";
  aviso.querySelector(".texto").textContent = texto;
  aviso.classList.toggle("perigo", perigo);
  aviso.hidePopover(); // reabrir o coloca acima de um modal aberto depois dele
  aviso.showPopover();
  clearTimeout(fimDoAviso);
  fimDoAviso = setTimeout(() => aviso.hidePopover(), 6000);
}

/** Abre o modal e devolve "ok" se ele foi confirmado. */
function abrir(modal) {
  modal.returnValue = "";
  const erro = modal.querySelector(".erro");
  if (erro) erro.hidden = true;
  modal.showModal();
  return new Promise((fechou) => {
    modal.addEventListener("close", () => fechou(modal.returnValue), { once: true });
  });
}

function recusar(modal, motivo) {
  const erro = modal.querySelector(".erro");
  erro.textContent = motivo;
  erro.hidden = false;
  modal.animate(
    { translate: ["0", "-9px", "8px", "-5px", "3px", "0"] },
    { duration: matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 400 },
  );
}

for (const modal of document.querySelectorAll("dialog")) {
  for (const botao of modal.querySelectorAll(".fechar, .cancelar")) botao.onclick = () => modal.close("");
  modal.addEventListener("pointerdown", (evento) => { if (evento.target === modal) modal.close(""); });
}

/* seletor de ícone: a grade mostra um lote dos ~4300 ícones e carrega mais ao rolar */
const LOTE = 84; // múltiplo das 7 colunas
let catalogo = null; // { ordem: nomes (os mais comuns primeiro), termos: nome -> palavras em português sem acento }
const semAcento = (texto) => texto.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

async function catalogoDeIcones() {
  if (!catalogo) {
    const { nomes, termos } = await api().icones();
    catalogo = {
      ordem: [...Object.keys(termos), ...nomes.filter((nome) => !(nome in termos))],
      termos: Object.fromEntries(Object.entries(termos).map(([nome, texto]) => [nome, semAcento(texto)])),
    };
  }
  return catalogo;
}

/** Nomes em inglês de toda a fonte ou termos em português dos comuns; o que bate exato vem antes do que só contém. */
function buscarIcones({ ordem, termos }, texto) {
  const q = semAcento(texto.trim());
  if (!q) return ordem;
  const nome = q.replaceAll(" ", "_");
  const palavras = (n) => termos[n]?.split(" ") ?? [];
  const peso = (n) => n === nome || palavras(n).includes(q) ? 0 : n.startsWith(nome) || palavras(n).some((p) => p.startsWith(q)) ? 1 : 2;
  return ordem.filter((n) => n.includes(nome) || termos[n]?.includes(q))
    .map((n) => [peso(n), n]).sort((a, b) => a[0] - b[0]).map(([, n]) => n);
}

/** Põe o seletor de ícone (busca, prévia e grade) em `raiz`. `valor` é o ícone escolhido; `definir` o troca e limpa a busca. */
function criarSeletor(raiz) {
  raiz.replaceChildren($("#modelo-seletor-icone").content.cloneNode(true));
  const campo = raiz.querySelector("input"), grade = raiz.querySelector(".grade");
  const previa = raiz.querySelector(".previa .icone"), vazio = raiz.querySelector(".sem-icones");
  let escolhido = null, resultados = [], mostrados = 0, versao = 0;

  /** O ícone escolhido (se está à mostra) é a única parada do Tab; senão, o primeiro. */
  function marcar() {
    const celulas = [...grade.children];
    for (const c of celulas) c.setAttribute("aria-pressed", c.dataset.nome === escolhido);
    const parada = celulas.find((c) => c.dataset.nome === escolhido) ?? celulas[0];
    for (const c of celulas) c.tabIndex = c === parada ? 0 : -1;
  }

  function maisIcones() {
    const lote = resultados.slice(mostrados, mostrados + LOTE);
    mostrados += lote.length;
    grade.append(...lote.map((nome) => {
      const celula = document.createElement("button");
      celula.type = "button";
      celula.className = "ic";
      celula.dataset.nome = celula.title = nome;
      celula.setAttribute("aria-label", nome);
      celula.innerHTML = '<span class="icone" aria-hidden="true"></span>';
      celula.firstChild.textContent = nome;
      celula.onclick = () => {
        escolhido = previa.textContent = nome;
        marcar();
      };
      return celula;
    }));
    marcar();
  }

  async function mostrar() {
    const minha = ++versao;
    let lista = [];
    try { lista = buscarIcones(await catalogoDeIcones(), campo.value); } catch { /* sem a lista: a janela segue com o ícone atual */ }
    if (minha !== versao) return;
    // sem busca, o ícone atual vai à frente: assim aparece escolhido mesmo sendo um dos raros
    if (escolhido && !campo.value.trim() && lista.length) lista = [escolhido, ...lista.filter((nome) => nome !== escolhido)];
    resultados = lista;
    mostrados = 0;
    grade.replaceChildren();
    grade.scrollTop = 0;
    maisIcones();
    vazio.hidden = lista.length > 0 || !campo.value.trim();
  }

  campo.oninput = mostrar;
  campo.onkeydown = (evento) => { if (evento.key === "Enter") evento.preventDefault(); }; // não salva a janela
  grade.onscroll = () => {
    if (mostrados < resultados.length && grade.scrollTop + grade.clientHeight >= grade.scrollHeight - 120) maisIcones();
  };
  grade.onkeydown = (evento) => {
    const colunas = getComputedStyle(grade).gridTemplateColumns.split(" ").length;
    const passo = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: colunas, ArrowUp: -colunas }[evento.key];
    const i = [...grade.children].indexOf(document.activeElement);
    if (!passo || i < 0) return;
    evento.preventDefault();
    if (i + passo >= grade.children.length && mostrados < resultados.length) maisIcones();
    grade.children[Math.max(0, Math.min(i + passo, grade.children.length - 1))].focus();
  };
  return {
    get valor() { return escolhido; },
    definir(icone) {
      escolhido = previa.textContent = icone;
      campo.value = "";
      return mostrar();
    },
  };
}

const seletorEditar = criarSeletor($("#editar [data-seletor-icone]"));
const seletorFluxo = criarSeletor($("#fluxo [data-seletor-icone]"));

/* seletor de partição: Nenhuma, as da aba e "Nova partição…", que abre um campo para digitar o nome */
const NOVA = " nova"; // nenhum nome de partição começa com espaço
const particoesDe = { gravacao: [], fluxo: [] }; // como o App as devolveu, na ordem da criação

function criarSeletorParticao(raiz) {
  raiz.replaceChildren($("#modelo-seletor-particao").content.cloneNode(true));
  const lista = raiz.querySelector("select"), campo = raiz.querySelector(".nova-particao");
  lista.onchange = () => {
    campo.hidden = lista.value !== NOVA;
    if (!campo.hidden) campo.focus();
  };
  return {
    /** null: nenhuma; senão o nome (escolhido ou digitado; o App recusa o inválido). */
    get valor() { return lista.value === NOVA ? campo.value : lista.value || null; },
    definir(tipo, atual) {
      lista.replaceChildren(new Option("Nenhuma", ""), ...particoesDe[tipo].map((p) => new Option(p, p)), new Option("Nova partição…", NOVA));
      lista.value = atual ?? "";
      campo.value = "";
      campo.hidden = true;
    },
  };
}

const particaoEditar = criarSeletorParticao($("#editar [data-seletor-particao]"));
const particaoFluxo = criarSeletorParticao($("#fluxo [data-seletor-particao]"));

/* menu de ações em gota */
const menu = $("#menu");
let itemDoMenu = null; // item aberto; nulo quando fechado ou saindo
let versaoDoMenu = 0; // abrir de novo durante a saída cancela o hidePopover pendente
let rolagemAoAbrir = 0; // o evento de rolagem chega com atraso: só fecha se a página saiu do lugar
let pressaoLonga = false; // o toque longo abriu o menu: o clique que sobra não seleciona

function posicionarMenu(item) {
  const gota = item.querySelector(".engrenagem");
  const caixa = item.getBoundingClientRect();
  const x = caixa.left + gota.offsetLeft + gota.offsetWidth / 2;
  const y = caixa.top + gota.offsetTop + gota.offsetHeight / 2;
  const { clientWidth: largura, clientHeight: altura } = document.documentElement;
  const folga = 12, recuo = gota.offsetHeight / 2 + 8;
  const w = menu.offsetWidth, h = menu.offsetHeight;
  const acima = y - recuo - h >= folga;
  const topo = acima ? y - recuo - h : Math.min(y + recuo, altura - h - folga);
  menu.dataset.sentido = acima ? "acima" : "abaixo";
  menu.style.left = `${Math.max(folga, Math.min(x - w / 2, largura - w - folga))}px`;
  menu.style.top = `${Math.max(folga, topo)}px`;
}

function abrirMenu(item) {
  if (itemDoMenu === item) return;
  if (itemDoMenu) fecharAgora();
  versaoDoMenu++;
  menu.classList.remove("saindo");
  if (menu.matches(":popover-open")) menu.hidePopover();
  itemDoMenu = item;
  rolagemAoAbrir = scrollY;
  item.classList.add("aberto");
  item.querySelector(".engrenagem").setAttribute("aria-expanded", "true");
  const fluxo = item.dataset.tipo === "fluxo";
  menu.setAttribute("aria-label", fluxo ? "Ações do fluxo" : "Ações da gravação");
  for (const acao of ["Editar", "Excluir"]) {
    menu.querySelector(`[data-acao=${acao.toLowerCase()}] .titulo`).textContent = `${acao} ${fluxo ? "fluxo" : "gravação"}`;
  }
  menu.showPopover();
  posicionarMenu(item);
  menu.querySelector(".acao").focus({ preventScroll: true });
}

function fecharAgora() {
  const item = itemDoMenu;
  itemDoMenu = null;
  item.classList.remove("aberto");
  item.querySelector(".engrenagem").setAttribute("aria-expanded", "false");
  return item;
}

async function fecharMenu({ foco = false } = {}) {
  if (!itemDoMenu) return;
  const item = fecharAgora(), versao = ++versaoDoMenu;
  if (foco) item.querySelector(".engrenagem").focus({ preventScroll: true });
  menu.classList.add("saindo");
  await Promise.all(menu.getAnimations({ subtree: true }).map((a) => a.finished.catch(() => {})));
  if (versao !== versaoDoMenu) return;
  menu.hidePopover();
  menu.classList.remove("saindo");
}

function prepararMenu(item) {
  const selecionar = item.querySelector(".selecionar");
  const gota = item.querySelector(".engrenagem");
  gota.setAttribute("aria-description", item.dataset.nome);
  // a volta da gota só anima depois da primeira ida: sem isso ela piscaria ao carregar a lista
  for (const tipo of ["pointerenter", "focusin"]) item.addEventListener(tipo, () => item.classList.add("viva"), { once: true });
  gota.onclick = () => (itemDoMenu === item ? fecharMenu({ foco: true }) : abrirMenu(item));
  item.oncontextmenu = (evento) => {
    evento.preventDefault();
    abrirMenu(item);
  };
  let espera, inicio;
  const cancelar = () => clearTimeout(espera);
  selecionar.addEventListener("pointerdown", (evento) => {
    pressaoLonga = false;
    if (evento.button !== 0) return;
    inicio = [evento.clientX, evento.clientY];
    espera = setTimeout(() => {
      pressaoLonga = true;
      abrirMenu(item);
    }, 500);
  });
  selecionar.addEventListener("pointermove", (evento) => {
    if (Math.hypot(evento.clientX - inicio?.[0], evento.clientY - inicio?.[1]) > 10) cancelar();
  });
  for (const tipo of ["pointerup", "pointercancel", "pointerleave"]) selecionar.addEventListener(tipo, cancelar);
}

menu.addEventListener("click", async (evento) => {
  const acao = evento.target.closest(".acao")?.dataset.acao;
  if (!acao || !itemDoMenu) return;
  const { nome, tipo } = itemDoMenu.dataset;
  await fecharMenu({ foco: true });
  await ACOES[tipo][acao](nome);
});
menu.addEventListener("keydown", (evento) => {
  const acoes = [...menu.querySelectorAll(".acao:not([hidden])")];
  const i = acoes.indexOf(document.activeElement);
  if (evento.key === "ArrowDown" || evento.key === "ArrowUp") {
    evento.preventDefault();
    acoes[(i + (evento.key === "ArrowDown" ? 1 : -1) + acoes.length) % acoes.length].focus();
  } else if (evento.key === "Tab") {
    evento.preventDefault();
    fecharMenu({ foco: true });
  }
});
addEventListener("keydown", (evento) => {
  if (evento.key === "Escape" && itemDoMenu) {
    evento.preventDefault();
    fecharMenu({ foco: true });
  }
});
document.addEventListener("pointerdown", (evento) => {
  if (itemDoMenu && !evento.target.closest("#menu, .engrenagem")) fecharMenu();
}, true);
addEventListener("resize", () => fecharMenu());

function formatarDuracao(segundos) {
  const total = Math.round(segundos);
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

/** Marca o tile de `nome` em `lista`; sem nome, desmarca todos. A seleção é uma só: marque as duas listas. */
function marcarSelecionada(lista, nome) {
  for (const item of document.querySelectorAll(`${lista} .gravacao`)) {
    item.querySelector(".selecionar").setAttribute("aria-pressed", item.dataset.nome === nome);
  }
}

const semMovimento = matchMedia("(prefers-reduced-motion: reduce)");
const ms = (duracao) => (semMovimento.matches ? 0 : duracao);

const porNome = (item) => item.dataset.nome;
const porElemento = (item) => item; // itens do fluxo podem repetir o nome

/** Os itens de uma lista: nas das abas (#lista) os tiles ficam dentro das seções das partições. */
const itensDe = (lista) => [...lista.querySelectorAll(lista.dataset.itens ?? ":scope > *")];

const posicoes = (lista, chave = porNome) => new Map(itensDe(lista).map((item) => [chave(item), item.getBoundingClientRect()]));

/** FLIP: cada item parte de onde estava (`antes`, por `chave`) e desliza até o lugar novo. Quem está sendo arrastado fica de fora. */
function deslizar(lista, antes, chave = porNome) {
  for (const item of itensDe(lista)) {
    const velho = antes.get(chave(item));
    if (!velho || item.matches(".arrastando")) continue;
    const novo = item.getBoundingClientRect();
    const dx = velho.left - novo.left, dy = velho.top - novo.top;
    if (dx || dy) {
      item.animate(
        { translate: [`${dx}px ${dy}px`, "0 0"] },
        { duration: ms(500), easing: "cubic-bezier(0.22, 1, 0.36, 1)" },
      );
    }
  }
}

/** Com `antes` (de posicoes()), a lista não entra de novo: os itens só deslizam. */
async function carregar(antes) {
  const { gravacoes, danificadas, selecionada, particoes } = await api().listar();
  $("#vazio").hidden = gravacoes.length > 0;
  montarTiles("gravacao", $("#lista"), gravacoes.map(({ nome, duracao, etapas, icone, particao }) => ({
    nome, icone, particao,
    detalhes: `${formatarDuracao(duracao)} · ${etapas} ${etapas === 1 ? "etapa" : "etapas"}`,
    aoSelecionar: async () => {
      await api().selecionar(nome);
      marcarSelecionada("#lista", nome);
      marcarSelecionada("#lista-fluxos", null);
    },
  })), particoes, antes);
  marcarSelecionada("#lista", selecionada);
  return danificadas;
}

/** Monta os tiles de uma lista: os sem partição primeiro, depois uma seção por partição (as vazias, minimizadas, no fim).
 * Com `antes`, quem já existia não entra de novo: só desliza. */
function montarTiles(tipo, lista, descricoes, particoes, antes) {
  particoesDe[tipo] = particoes;
  const tiles = descricoes.map(({ nome, icone, particao, detalhes, aoSelecionar }, i) => {
    const item = $("#modelo-gravacao").content.cloneNode(true).firstElementChild;
    item.dataset.nome = nome;
    item.dataset.tipo = tipo;
    item.dataset.icone = icone;
    item.dataset.particao = particao ?? "";
    item.style.setProperty("--i", i);
    item.querySelector(".nome").textContent = nome;
    item.querySelector(".face .icone").textContent = icone;
    item.querySelector(".detalhes").textContent = detalhes;
    if (antes?.has(nome)) item.style.animation = "none";
    prepararMenu(item);
    item.querySelector(".selecionar").onclick = () => {
      if (pressaoLonga) return void (pressaoLonga = false);
      return aoSelecionar(item);
    };
    return item;
  });
  const dentro = (nome) => tiles.filter((t) => t.dataset.particao === nome);
  const avulsos = dentro("");
  const ordem = [...particoes.filter((p) => dentro(p).length), ...particoes.filter((p) => !dentro(p).length)];
  const secoes = ordem.map((nome) => criarSecao(tipo, nome, dentro(nome)));
  const partes = avulsos.length || !particoes.length ? [Object.assign(document.createElement("div"), { className: "itens" })] : [];
  partes[0]?.append(...avulsos);
  lista.replaceChildren(...partes, ...secoes);
  montarTrilha(lista.parentElement.querySelector(".trilha"), secoes);
  if (antes) deslizar(lista, antes);
}

function criarSecao(tipo, nome, tiles) {
  const secao = $("#modelo-particao").content.cloneNode(true).firstElementChild;
  const renomear = secao.querySelector(".renomear-particao"), lixeira = secao.querySelector(".excluir-particao");
  secao.dataset.particao = nome;
  secao.classList.toggle("vazia", !tiles.length);
  secao.querySelector(".texto").textContent = nome;
  renomear.setAttribute("aria-label", `Renomear partição ${nome}`);
  renomear.onclick = () => renomearParticao(tipo, nome);
  if (tiles.length) {
    secao.querySelector(".itens").append(...tiles);
    secao.querySelector(".convite-particao").remove();
    lixeira.remove();
  } else {
    secao.querySelector(".itens").remove();
    lixeira.setAttribute("aria-label", `Excluir partição ${nome}`);
    lixeira.onclick = () => excluir(nome, tipo === "gravacao" ? "particaoGravacao" : "particaoFluxo");
  }
  return secao;
}

/* trilha das partições (DESIGN.md §2.13): pílula de vidro, a seção atual em face cheia; se estoura, fade nas pontas
   e setas com o contador de quantas ficaram para fora */
const trilhas = new ResizeObserver((entradas) => entradas.forEach(({ target }) => atualizarTrilha(target)));
const FOLGA_DA_SETA = 40;

function montarTrilha(trilha, secoes) {
  trilha.hidden = !secoes.length;
  trilha.secoes = secoes;
  trilha.escolhida = trilha.atual = null;
  const rolagem = Object.assign(document.createElement("div"), { className: "trilha-rolagem" });
  rolagem.append(...secoes.map((secao) => {
    const pilula = document.createElement("button");
    pilula.type = "button";
    pilula.textContent = secao.dataset.particao;
    pilula.classList.toggle("vazia", secao.classList.contains("vazia"));
    pilula.onclick = () => {
      trilha.escolhida = secao; // as últimas seções, curtas, nem sempre chegam ao topo: vale a que foi pedida até a próxima rolagem
      secao.scrollIntoView({ behavior: semMovimento.matches ? "auto" : "smooth", block: "start" });
      atualizarTrilha(trilha);
    };
    return pilula;
  }));
  const seta = (sentido, icone, rotulo) => {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = `seta ${sentido}`;
    botao.setAttribute("aria-label", rotulo);
    botao.innerHTML = `<span class="icone" aria-hidden="true">${icone}</span><span class="contador" aria-hidden="true"></span>`;
    botao.onclick = () => {
      const pilulas = [...rolagem.children];
      const vizinha = sentido === "esq"
        ? pilulas.findLast((p) => p.offsetLeft < rolagem.scrollLeft + FOLGA_DA_SETA - 2)
        : pilulas.find((p) => p.offsetLeft + p.offsetWidth > rolagem.scrollLeft + rolagem.clientWidth - FOLGA_DA_SETA + 2);
      if (!vizinha) return;
      const left = sentido === "esq" ? vizinha.offsetLeft - FOLGA_DA_SETA : vizinha.offsetLeft + vizinha.offsetWidth - rolagem.clientWidth + FOLGA_DA_SETA;
      rolagem.scrollTo({ left, behavior: semMovimento.matches ? "auto" : "smooth" });
    };
    return botao;
  };
  trilha.replaceChildren(seta("esq", "chevron_left", "Partições anteriores"), rolagem, seta("dir", "chevron_right", "Próximas partições"));
  rolagem.onscroll = () => atualizarTrilha(trilha);
  trilhas.observe(trilha);
  atualizarTrilha(trilha);
}

function atualizarTrilha(trilha) {
  if (!trilha || trilha.hidden || !trilha.offsetWidth) return;
  const rolagem = trilha.querySelector(".trilha-rolagem"), pilulas = [...rolagem.children];
  // a seção atual é a última que já passou da trilha (80px: a margem que as seções têm acima)
  const corte = trilha.getBoundingClientRect().bottom + 80;
  const atual = trilha.escolhida ?? trilha.secoes.findLast((secao) => secao.getBoundingClientRect().top <= corte);
  pilulas.forEach((pilula, i) => {
    if (trilha.secoes[i] === atual) pilula.setAttribute("aria-current", "true");
    else pilula.removeAttribute("aria-current");
  });
  const pilula = pilulas[trilha.secoes.indexOf(atual)];
  if (pilula && trilha.atual !== atual) { // a pílula atual acompanha a rolagem da página
    trilha.atual = atual;
    const { scrollLeft: a, clientWidth: largura } = rolagem;
    if (pilula.offsetLeft < a + FOLGA_DA_SETA) rolagem.scrollTo({ left: pilula.offsetLeft - FOLGA_DA_SETA, behavior: semMovimento.matches ? "auto" : "smooth" });
    else if (pilula.offsetLeft + pilula.offsetWidth > a + largura - FOLGA_DA_SETA) {
      rolagem.scrollTo({ left: pilula.offsetLeft + pilula.offsetWidth - largura + FOLGA_DA_SETA, behavior: semMovimento.matches ? "auto" : "smooth" });
    }
  }
  const { scrollLeft: a, clientWidth: largura, scrollWidth } = rolagem;
  const esq = a > 1 ? pilulas.filter((p) => p.offsetLeft < a + FOLGA_DA_SETA - 2) : [];
  const dir = a < scrollWidth - largura - 1 ? pilulas.filter((p) => p.offsetLeft + p.offsetWidth > a + largura - FOLGA_DA_SETA + 2) : [];
  for (const [sentido, fora] of [["esq", esq], ["dir", dir]]) {
    const botao = trilha.querySelector(`.seta.${sentido}`);
    botao.classList.toggle("vista", fora.length > 0);
    botao.querySelector(".contador").textContent = fora.length;
    trilha.classList.toggle(`estoura-${sentido}`, fora.length > 0);
  }
}

for (const tipo of ["wheel", "touchmove", "keydown"]) {
  addEventListener(tipo, () => document.querySelectorAll(".trilha").forEach((t) => (t.escolhida = null)), { passive: true });
}

/** Pede o nome ou a substituição da gravação que acabou de ser feita; cancelar só descarta depois de confirmar. */
async function concluirGravacao(modal) {
  while (await abrir(modal) !== "ok") {
    if (await abrir($("#descartar")) === "ok") return api().descartar();
  }
  if (modalFluxo.open) await mostrarSalvas(); // montando um fluxo: a gravação aparece na janela
  else trocarAba("gravacoes"); // salvar leva à lista, onde a gravação aparece
  carregar();
  marcarSelecionada("#lista-fluxos", null); // a gravação ficou selecionada no lugar do fluxo
}

function nomear() {
  $("#nomear input").value = "";
  return concluirGravacao($("#nomear"));
}

async function regravar(nome) {
  const motivo = await api().regravar(nome);
  if (motivo) avisar(motivo, true);
}

function substituir(nome) {
  $("#substituir .alvo").textContent = nome;
  return concluirGravacao($("#substituir"));
}

$("#substituir form").onsubmit = async (evento) => {
  evento.preventDefault();
  const modal = $("#substituir");
  const motivo = await api().substituir();
  if (motivo) recusar(modal, motivo);
  else modal.close("ok");
};

$("#nomear form").onsubmit = async (evento) => {
  evento.preventDefault();
  const modal = $("#nomear");
  const motivo = await api().salvar(evento.target.nome.value);
  if (motivo) recusar(modal, motivo);
  else modal.close("ok");
};

const modalEditar = $("#editar"), formEditar = $("#editar form");

async function editarGravacao(nome) {
  const campo = formEditar.nome;
  modalEditar.dataset.nome = nome;
  campo.value = nome;
  const { icone, particao } = $(`#lista .gravacao[data-nome="${CSS.escape(nome)}"]`).dataset;
  seletorEditar.definir(icone);
  particaoEditar.definir("gravacao", particao || null);
  const fechou = abrir(modalEditar);
  campo.select();
  const resultado = await fechou;
  if (resultado === "regravar") return regravar(nome); // o que foi mudado na janela fica de fora
  if (resultado !== "ok") return;
  const antes = posicoes($("#lista")), novo = modalEditar.dataset.novo;
  antes.set(novo, antes.get(nome));
  if (novo !== nome) antes.delete(nome);
  await carregar(antes);
  carregarFluxos(posicoes($("#lista-fluxos"))); // os fluxos que a usam têm o nome novo
  $(`#lista .gravacao[data-nome="${CSS.escape(novo)}"] .selecionar`)?.focus({ preventScroll: true });
}

formEditar.onsubmit = async (evento) => {
  evento.preventDefault();
  const novo = formEditar.nome.value.trim();
  const motivo = await api().renomear(modalEditar.dataset.nome, novo, seletorEditar.valor, particaoEditar.valor);
  if (motivo) recusar(modalEditar, motivo);
  else {
    modalEditar.dataset.novo = novo;
    modalEditar.close("ok");
  }
};
modalEditar.querySelector(".regravar").onclick = () => modalEditar.close("regravar");

const modalParticao = $("#renomear-particao"), formParticao = $("#renomear-particao form");

/** Clicar no título de uma partição: pede o nome novo e renomeia para todos os itens dela. */
async function renomearParticao(tipo, nome) {
  modalParticao.dataset.tipo = tipo;
  modalParticao.dataset.nome = nome;
  formParticao.nome.value = nome;
  const fechou = abrir(modalParticao);
  formParticao.nome.select();
  if (await fechou !== "ok") return;
  const lista = tipo === "gravacao" ? "#lista" : "#lista-fluxos";
  await (tipo === "gravacao" ? carregar : carregarFluxos)(posicoes($(lista)));
  $(`${lista} .particao[data-particao="${CSS.escape(modalParticao.dataset.novo)}"] .renomear-particao`)?.focus({ preventScroll: true });
}

formParticao.onsubmit = async (evento) => {
  evento.preventDefault();
  const { tipo, nome } = modalParticao.dataset, novo = formParticao.nome.value.trim();
  const motivo = await api().renomear_particao(tipo, nome, novo);
  if (motivo) recusar(modalParticao, motivo);
  else {
    modalParticao.dataset.novo = novo;
    modalParticao.close("ok");
  }
};

const EXCLUIR = {
  gravacao: {
    lista: "#lista", recarregar: carregar, excluir: (nome) => api().excluir(nome), titulo: "Excluir gravação",
    antes: "A gravação ", depois: " será excluída e não poderá ser recuperada.", nota: "",
    elemento: (nome) => `#lista .gravacao[data-nome="${CSS.escape(nome)}"]`,
  },
  fluxo: {
    lista: "#lista-fluxos", recarregar: carregarFluxos, excluir: (nome) => api().excluir_fluxo(nome), titulo: "Excluir fluxo",
    antes: "O fluxo ", depois: " será excluído e não poderá ser recuperado.", nota: "As gravações dele continuam salvas.",
    elemento: (nome) => `#lista-fluxos .gravacao[data-nome="${CSS.escape(nome)}"]`,
  },
  particaoGravacao: {
    lista: "#lista", recarregar: carregar, excluir: (nome) => api().excluir_particao("gravacao", nome), titulo: "Excluir partição",
    antes: "A partição ", depois: " será excluída.", nota: "Ela está vazia: as gravações continuam como estão.",
    elemento: (nome) => `#lista .particao[data-particao="${CSS.escape(nome)}"]`,
  },
  particaoFluxo: {
    lista: "#lista-fluxos", recarregar: carregarFluxos, excluir: (nome) => api().excluir_particao("fluxo", nome), titulo: "Excluir partição",
    antes: "A partição ", depois: " será excluída.", nota: "Ela está vazia: os fluxos continuam como estão.",
    elemento: (nome) => `#lista-fluxos .particao[data-particao="${CSS.escape(nome)}"]`,
  },
};

async function excluir(nome, tipo = "gravacao") {
  const modal = $("#excluir"), alvo = EXCLUIR[tipo];
  modal.dataset.nome = nome;
  modal.dataset.tipo = tipo;
  $("#titulo-excluir").textContent = alvo.titulo;
  modal.querySelector(".antes").textContent = alvo.antes;
  modal.querySelector(".depois").textContent = alvo.depois;
  let nota = alvo.nota;
  if (tipo === "gravacao") {
    const usam = (await api().listar_fluxos()).fluxos.filter((f) => f.gravacoes.some((g) => g.nome === nome));
    if (usam.length) nota = `Ela também sai destes fluxos: ${usam.map((f) => f.nome).join(", ")}.`;
  }
  modal.querySelector(".nota-excluir").textContent = nota;
  modal.querySelector(".nota-excluir").hidden = !nota;
  modal.querySelector(".alvo").textContent = nome;
  const item = $(alvo.elemento(nome));
  delete modal.dataset.falhou;
  const confirmado = await abrir(modal) === "ok";
  if (!confirmado && !modal.dataset.falhou) return;
  const antes = posicoes($(alvo.lista));
  if (confirmado && item) {
    await item.animate(
      { opacity: [1, 0], transform: ["none", "scale(.8)"] },
      { duration: ms(250), easing: "ease-in-out", fill: "forwards" },
    ).finished;
  }
  await alvo.recarregar(antes);
  if (tipo === "gravacao") carregarFluxos(posicoes($("#lista-fluxos")));
}

$("#excluir form").onsubmit = async (evento) => {
  evento.preventDefault();
  const modal = $("#excluir");
  const motivo = await EXCLUIR[modal.dataset.tipo].excluir(modal.dataset.nome);
  if (motivo) {
    modal.dataset.falhou = true;
    recusar(modal, motivo);
  } else modal.close("ok");
};

$("#gravar").onclick = () => api().gravar();

const PADRAO = { velocidade: 1, ciclos: null };
let repeticaoDeFluxo = false; // o popup está aberto para um fluxo: só a repetição

function mostrarVelocidade() {
  const campo = $("#velocidade");
  const { min, max } = campo;
  campo.style.setProperty("--p", `${(campo.value - min) / (max - min) * 100}%`);
  $("#ajustes output").textContent = `${String(Number(campo.value)).replace(".", ",")}×`;
}

const formulario = $("#ajustes form");

function preencher({ velocidade, ciclos }) {
  formulario.velocidade.value = velocidade ?? 1;
  formulario.ciclos.value = ciclos ?? "";
  formulario.modo.value = ciclos === null ? "parar" : "numero";
  mostrarVelocidade();
  $("#ajustes .ciclos").inert = ciclos === null;
}

$("#velocidade").oninput = mostrarVelocidade;
for (const radio of formulario.modo) {
  radio.onchange = () => {
    $("#ajustes .ciclos").inert = radio.value === "parar";
    if (!formulario.ciclos.value) formulario.ciclos.value = 1;
  };
}
$("#ajustes .restaurar").onclick = () => preencher(repeticaoDeFluxo ? { ciclos: 1 } : PADRAO);

formulario.onsubmit = async (evento) => {
  evento.preventDefault();
  const modal = $("#ajustes");
  const ciclos = formulario.modo.value === "parar" ? null : Number(formulario.ciclos.value);
  const motivo = await (repeticaoDeFluxo ? api().salvar_repeticao(ciclos) : api().salvar_ajustes(Number(formulario.velocidade.value), ciclos));
  if (motivo) recusar(modal, motivo);
  else modal.close("ok");
};

async function executar() {
  const ajustes = await api().ajustes();
  // Sem ajustes (nada selecionado, gravando ou executando), o App avisa ou para.
  if (!ajustes) return api().executar();
  repeticaoDeFluxo = "repeticao" in ajustes;
  const modal = $("#ajustes");
  modal.querySelector(".verbo").textContent = repeticaoDeFluxo ? "Executar fluxo" : "Executar gravação";
  Object.assign(modal.querySelector(".alvo-titulo"), { textContent: ajustes.nome, title: ajustes.nome }); // a reticência esconde o resto
  modal.querySelector(".rotulo-ciclos").textContent = repeticaoDeFluxo ? "Quantidade de repetições" : "Quantidade de ciclos";
  modal.querySelector(".linha").hidden = $("#velocidade").hidden = repeticaoDeFluxo;
  preencher(repeticaoDeFluxo ? { ciclos: ajustes.repeticao } : ajustes);
  if (await abrir($("#ajustes")) === "ok") api().executar();
}

$("#executar").onclick = executar;

/* escolher os atalhos */
const modalAtalhos = $("#atalhos");
let atuais = null; // atalhos em vigor, como o App os devolveu
let escolhendo = null; // botão da linha que espera a tecla

function mostrarAtalhos(atalhos = atuais) {
  atuais = atalhos;
  escolhendo = null;
  for (const botao of modalAtalhos.querySelectorAll(".escolha")) {
    botao.textContent = atalhos[botao.dataset.qual].nome;
    botao.classList.remove("capturando");
  }
  $("#gravar .tecla").textContent = atalhos.gravar.nome;
  $("#executar .tecla").textContent = atalhos.executar.nome;
}

function cancelarEscolha() {
  if (!escolhendo) return;
  mostrarAtalhos();
  api().cancelar_escolha();
}

for (const botao of modalAtalhos.querySelectorAll(".escolha")) {
  botao.onclick = async () => {
    if (escolhendo === botao) return;
    mostrarAtalhos(); // trocar de linha desfaz a anterior; o App troca a espera
    modalAtalhos.querySelector(".erro").hidden = true;
    escolhendo = botao;
    botao.textContent = "Pressione o novo atalho…";
    botao.classList.add("capturando");
    const motivo = await api().escolher_atalho(botao.dataset.qual);
    if (motivo) {
      mostrarAtalhos();
      recusar(modalAtalhos, motivo);
    }
  };
}
$("#abrir-atalhos").onclick = () => abrir(modalAtalhos);
modalAtalhos.addEventListener("close", cancelarEscolha);
addEventListener("blur", cancelarEscolha);

/* atualizar o app */
const modalAtualizacao = $("#atualizacao");
function mostrarAtualizacao({ versao, progresso, erro }) {
  const barra = modalAtualizacao.querySelector("progress"), botao = modalAtualizacao.querySelector(".principal");
  if (versao) {
    modalAtualizacao.querySelector(".alvo").textContent = versao;
    $("#abrir-atualizacao").hidden = false;
  }
  if (progresso !== undefined) {
    barra.hidden = false;
    barra.value = progresso;
    botao.textContent = progresso < 100 ? `Baixando ${progresso}%` : "Instalando…";
    botao.disabled = true;
  }
  if (!erro) return;
  barra.hidden = true;
  botao.textContent = "Atualizar";
  botao.disabled = false;
  if (modalAtualizacao.open) recusar(modalAtualizacao, erro);
  else avisar(erro, true);
}
$("#abrir-atualizacao").onclick = () => abrir(modalAtualizacao);
modalAtualizacao.querySelector("form").onsubmit = async (evento) => {
  evento.preventDefault();
  modalAtualizacao.querySelector(".erro").hidden = true;
  const motivo = await api().atualizar();
  if (motivo) recusar(modalAtualizacao, motivo);
};

/* abas */
const abas = [...document.querySelectorAll(".aba")];
const painelDa = (nome) => document.getElementById(`aba-${nome}`);
const rolagemDasAbas = {}; // cada aba volta para onde parou
let abaAtual = "gravacoes";
let versaoDaAba = 0; // trocar de novo durante a saída cancela a troca anterior

async function trocarAba(nome) {
  if (nome === abaAtual) return;
  const versao = ++versaoDaAba, antiga = abaAtual;
  fecharMenu();
  rolagemDasAbas[antiga] = scrollY;
  abaAtual = nome;
  for (const botao of abas) {
    const atual = botao.dataset.aba === nome;
    botao.setAttribute("aria-selected", atual);
    botao.tabIndex = atual ? 0 : -1;
  }
  $("#flutuantes").dataset.aba = nome;
  const saindo = [...document.querySelectorAll("[role=tabpanel]:not([hidden])")].filter((p) => p !== painelDa(nome));
  await Promise.all(saindo.map((p) => p.animate(
    { opacity: [1, 0], transform: ["none", "translateY(10px) scale(.97)"] },
    { duration: ms(250), easing: "ease-in-out" },
  ).finished));
  if (versao !== versaoDaAba) return;
  for (const p of saindo) p.hidden = true;
  const entrando = painelDa(nome);
  entrando.hidden = false;
  scrollTo(0, rolagemDasAbas[nome] ?? 0);
  entrando.animate(
    { opacity: [0, 1], transform: ["translateY(14px) scale(.96)", "none"] },
    { duration: ms(500), easing: "cubic-bezier(0.34, 1.56, 0.64, 1)" },
  );
}

for (const botao of abas) {
  botao.onclick = () => trocarAba(botao.dataset.aba);
  botao.onkeydown = (evento) => {
    const passo = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[evento.key];
    const i = evento.key === "Home" ? 0 : evento.key === "End" ? abas.length - 1
      : passo ? (abas.indexOf(botao) + passo + abas.length) % abas.length : -1;
    if (i < 0) return;
    evento.preventDefault();
    abas[i].focus();
    trocarAba(abas[i].dataset.aba);
  };
}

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

const ACOES = {
  gravacao: { editar: editarGravacao, excluir },
  fluxo: { editar: (nome) => abrirFluxo(fluxos.find((f) => f.nome === nome)), excluir: (nome) => excluir(nome, "fluxo") },
};

/* temas */
const modalTemas = $("#temas"), formTemas = $("#temas form"), campoHex = formTemas.hex;
const sistemaClaro = matchMedia("(prefers-color-scheme: light)");
const TEMA_PADRAO = { modo: "sistema", cor: null };
let temaSalvo = TEMA_PADRAO; // o que o App guardou
let temaNaTela = null; // o salvo ou a prévia do modal; nulo até a primeira aplicação
let escolha = TEMA_PADRAO; // prévia do modal
let bases = null; // tokens de cada modo, lidos uma vez
let fimDaTransicao;

const rgbDe = (hex) => {
  if (hex.length === 4) hex = `#${[...hex.slice(1)].map((c) => c + c).join("")}`;
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
};
const hexDe = (rgb) => `#${rgb.map((c) => c.toString(16).padStart(2, "0")).join("")}`;
const luminancia = (rgb) => {
  const [r, g, b] = rgb.map((c) => (c /= 255) <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const razao = (a, b) => {
  const [claro, escuro] = [luminancia(a), luminancia(b)].sort((x, y) => y - x);
  return (claro + 0.05) / (escuro + 0.05);
};

function hslDe([r, g, b]) {
  [r, g, b] = [r / 255, g / 255, b / 255];
  const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min, l = (max + min) / 2;
  if (!d) return [0, 0, l];
  const h = max === r ? ((g - b) / d + 6) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [h * 60, d / (1 - Math.abs(2 * l - 1)), l];
}

function rgbDeHsl(h, s, l) {
  const f = (n) => {
    const k = (n + h / 30) % 12;
    return Math.round(255 * (l - s * Math.min(l, 1 - l) * Math.max(-1, Math.min(k - 3, 9 - k, 1))));
  };
  return [f(0), f(8), f(4)];
}

/** DESIGN.md §2.3: com menos de 3:1 contra o fundo, clareia (fundo escuro) ou escurece (claro) mantendo o matiz. */
function legivel(rgb, fundo, claro) {
  const [h, s, l0] = hslDe(rgb);
  for (let l = l0; razao(rgb, fundo) < 3 && l >= 0 && l <= 1;) {
    l = Math.max(0, Math.min(1, l + (claro ? -0.01 : 0.01)));
    rgb = rgbDeHsl(h, s, l);
  }
  return rgb;
}

/** Os valores dos tokens que o destaque precisa, de cada modo. Só roda na primeira aplicação, com a página ainda oculta. */
function lerBases() {
  const raiz = document.documentElement, antes = raiz.dataset.theme;
  const lido = {};
  for (const modo of ["dark", "light"]) {
    raiz.dataset.theme = modo;
    const css = getComputedStyle(raiz), token = (nome) => css.getPropertyValue(nome).trim();
    lido[modo] = {
      fundo: token("--background-dark-color"), texto: token("--text-color"),
      sobre: [token("--on-face-color"), token("--face-color")],
    };
  }
  if (antes) raiz.dataset.theme = antes;
  else delete raiz.dataset.theme;
  return lido;
}

/** Mostra o tema na tela. Devolve true se a cor de destaque precisou ser ajustada para ficar legível. */
function aplicar({ modo, cor }) {
  const raiz = document.documentElement;
  bases ??= lerBases();
  clearTimeout(fimDaTransicao);
  if (raiz.dataset.theme && !semMovimento.matches) { // a primeira aplicação não anima
    raiz.dataset.animando = "";
    fimDaTransicao = setTimeout(() => delete raiz.dataset.animando, 450);
  }
  const claro = modo === "claro" || (modo === "sistema" && sistemaClaro.matches);
  const base = bases[claro ? "light" : "dark"];
  raiz.dataset.theme = claro ? "light" : "dark";
  temaNaTela = { modo, cor };
  if (!cor) {
    delete raiz.dataset.accent;
    for (const nome of ["--accent", "--accent-rgb", "--accent-on", "--accent-default"]) raiz.style.removeProperty(nome);
    return false;
  }
  const escolhida = rgbDe(cor), usada = legivel(escolhida, rgbDe(base.fundo), claro);
  const sobre = base.sobre.find((c) => razao(rgbDe(c), usada) >= 3)
    ?? base.sobre.reduce((a, b) => razao(rgbDe(a), usada) >= razao(rgbDe(b), usada) ? a : b);
  raiz.dataset.accent = "";
  raiz.style.setProperty("--accent", hexDe(usada));
  raiz.style.setProperty("--accent-rgb", usada.join(", "));
  raiz.style.setProperty("--accent-on", sobre);
  raiz.style.setProperty("--accent-default", base.texto);
  return usada.some((c, i) => c !== escolhida[i]);
}

sistemaClaro.addEventListener("change", () => {
  if (temaNaTela) mostrarEscolha(modalTemas.open ? escolha : temaNaTela, { campo: false });
});

const hexValido = (texto) => /^#?[0-9a-f]{6}$/i.test(texto) && `#${texto.replace("#", "").toLowerCase()}`;

/** Aplica a escolha e põe os controles do modal de acordo. `campo`: reescrever o campo hexadecimal. */
function mostrarEscolha(nova, { campo = true } = {}) {
  escolha = nova;
  const ajustada = aplicar(nova);
  for (const radio of formTemas.modo) radio.checked = radio.value === nova.modo;
  for (const radio of formTemas.cor) radio.checked = radio.value === (nova.cor ?? "");
  if (campo) campoHex.value = nova.cor ?? "";
  const amostra = $("#temas .campo-hex .amostra");
  amostra.classList.toggle("padrao", !nova.cor);
  amostra.style.setProperty("--cor", nova.cor ?? "");
  const nota = $("#temas .nota");
  nota.hidden = !ajustada;
  if (ajustada) {
    const claro = document.documentElement.dataset.theme === "light";
    nota.textContent = `Esse tom ficou pouco legível no modo ${claro ? "claro" : "escuro"}; mostramos uma versão ajustada.`;
  }
  modalTemas.querySelector(".erro").hidden = true;
}

for (const radio of formTemas.modo) radio.onchange = () => mostrarEscolha({ ...escolha, modo: radio.value });
for (const radio of formTemas.cor) radio.onchange = () => mostrarEscolha({ ...escolha, cor: radio.value || null });
campoHex.oninput = () => {
  const texto = campoHex.value.trim(), cor = hexValido(texto);
  if (cor || !texto) mostrarEscolha({ ...escolha, cor: cor || null }, { campo: false });
};

formTemas.onsubmit = async (evento) => {
  evento.preventDefault();
  const texto = campoHex.value.trim(), cor = texto ? hexValido(texto) : null;
  if (cor === false) return recusar(modalTemas, "Use uma cor no formato #RRGGBB, como #3b7ef0.");
  const motivo = await api().salvar_tema(escolha.modo, cor);
  if (motivo) return recusar(modalTemas, motivo);
  temaSalvo = { modo: escolha.modo, cor };
  modalTemas.close("ok");
};

$("#abrir-temas").onclick = async () => {
  mostrarEscolha(temaSalvo);
  if (await abrir(modalTemas) !== "ok") aplicar(temaSalvo); // fechar sem salvar desfaz a prévia
};

/** Chamada pelo Python. Os eventos estão descritos em App. */
function aoNotificar(evento, dados) {
  if (evento === "inicio" && $("#ajustes").open) $("#ajustes").close(""); // a seleção pode mudar
  if (evento === "aviso") avisar(dados);
  if (evento === "fim" && dados.aviso) avisar(dados.aviso);
  if (evento === "fim" && dados.nomear) nomear();
  if (evento === "fim" && dados.substituir) substituir(dados.substituir);
  if (evento === "atualizacao") mostrarAtualizacao(dados);
  if (evento === "atalho") {
    mostrarAtalhos(dados.atalhos);
    if (dados.erro && modalAtalhos.open) recusar(modalAtalhos, dados.erro);
  }
}

async function iniciar() {
  // Até aqui a página não pinta nada. Se o tema não vier, ela aparece mesmo assim, seguindo o sistema.
  try { temaSalvo = await api().tema(); } catch { /* fica o padrão */ }
  mostrarEscolha(temaSalvo);
  mostrarAtalhos(await api().atalhos());
  const versao = await api().versao_nova();
  if (versao) mostrarAtualizacao({ versao });
  const [gravacoes, fluxos] = await Promise.all([carregar(), carregarFluxos()]);
  const avisos = [
    gravacoes.length && `Não foi possível ler: ${gravacoes.join(", ")}.`,
    fluxos.length && `Não foi possível ler os fluxos: ${fluxos.join(", ")}.`,
  ].filter(Boolean);
  if (avisos.length) avisar(avisos.join(" "), true); // um só: o segundo cobriria o primeiro
}

let fimDaRolagem;
addEventListener("scroll", () => {
  if (scrollY !== rolagemAoAbrir) fecharMenu();
  atualizarTrilha(painelDa(abaAtual).querySelector(".trilha"));
  const barra = $("#rolagem");
  const { scrollTop, scrollHeight, clientHeight } = document.documentElement;
  barra.style.height = `${clientHeight ** 2 / scrollHeight}px`;
  barra.style.transform = `translateY(${scrollTop * clientHeight / scrollHeight}px)`;
  barra.classList.add("visivel");
  clearTimeout(fimDaRolagem);
  fimDaRolagem = setTimeout(() => barra.classList.remove("visivel"), 900);
});

setTimeout(() => temaNaTela || aplicar(TEMA_PADRAO), 3000); // a ponte nunca chegou: mostra a página assim mesmo
if (window.pywebview?.api?.listar) iniciar();
else addEventListener("pywebviewready", iniciar);
