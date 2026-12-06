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

/* busca por nome e filtro de partição das listas de opções (montador de fluxo e exportação): só escondem opções */
const SEM_PARTICAO = " sem"; // nenhum nome de partição começa com espaço
/** Mostra só as `ofertas` ({ opcao, nome (sem acento), particao }) que servem à busca e à partição; devolve se sobrou alguma. */
function filtrarOfertas(ofertas, busca, particao) {
  const q = semAcento(busca.trim());
  let achou = false;
  for (const o of ofertas) {
    o.opcao.hidden = !(o.nome.includes(q) && (!particao || (particao === SEM_PARTICAO ? !o.particao : o.particao === particao)));
    achou ||= !o.opcao.hidden;
  }
  return achou;
}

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

/** Tempo de execução: os campos horas, minutos e segundos de `form` em segundos. Vazio, quebrado ou fora do limite vira 0, que o App recusa. */
function tempoDe({ horas, minutos, segundos }) {
  const [h, m, s] = [horas, minutos, segundos].map((campo) => (campo.value === "" ? NaN : Number(campo.value)));
  const dentro = (n, maximo) => Number.isInteger(n) && n >= 0 && n <= maximo;
  return dentro(h, 23) && dentro(m, 59) && dentro(s, 59) ? h * 3600 + m * 60 + s : 0;
}

function mostrarTempo({ horas, minutos, segundos }, total) {
  [horas.value, minutos.value, segundos.value] = [Math.floor(total / 3600), Math.floor(total / 60) % 60, total % 60];
}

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
    prepararArrasto(item, item.querySelector(".selecionar"), tipo, "item");
    item.querySelector(".selecionar").onclick = () => {
      if (pressaoLonga) return void (pressaoLonga = false);
      if (arrastouAgora()) return;
      return aoSelecionar(item);
    };
    return item;
  });
  const dentro = (nome) => tiles.filter((t) => t.dataset.particao === nome);
  const avulsos = dentro("");
  const ordem = [...particoes.filter((p) => dentro(p).length), ...particoes.filter((p) => !dentro(p).length)];
  const secoes = ordem.map((nome) => criarSecao(tipo, nome, dentro(nome)));
  // com partições, a zona dos sem partição existe mesmo vazia: é onde se solta um item para tirá-lo de uma partição
  const partes = [Object.assign(document.createElement("div"), { className: "itens sem-particao" })];
  partes[0]?.append(...avulsos);
  lista.replaceChildren(...partes, ...secoes);
  const mais = lista.nextElementSibling; // uma partição em criação some com a lista remontada: o "+" volta
  if (mais?.classList.contains("mais-particao")) mais.hidden = false;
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
  renomear.onclick = () => arrastouAgora() || renomearParticao(tipo, nome);
  prepararArrasto(secao, renomear, tipo, "particao");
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

/** O "+" das abas: uma partição aberta logo abaixo das outras, com o nome em edição. Sem nome, é descartada. */
for (const botao of document.querySelectorAll(".mais-particao")) botao.onclick = () => novaParticao(botao);

function novaParticao(botao) {
  const tipo = botao.dataset.tipo, lista = botao.previousElementSibling;
  const secao = Object.assign(document.createElement("section"), { className: "particao criando" });
  secao.innerHTML = `<h2 class="titulo-particao"><input class="nome-particao" maxlength="40" autocomplete="off"
    aria-label="Nome da nova partição" placeholder="Nome da partição"></h2><p class="erro" role="alert" hidden></p>`;
  const campo = secao.querySelector("input"), erro = secao.querySelector(".erro");
  let ocupado = false;
  const fechar = async (focar) => {
    botao.hidden = false;
    await sumir(secao);
    if (focar) botao.focus({ preventScroll: true });
  };
  const confirmar = async () => {
    if (ocupado || !secao.isConnected) return;
    const nome = campo.value.trim();
    if (!nome) return fechar(document.activeElement === campo);
    ocupado = true;
    const motivo = await api().criar_particao(tipo, nome);
    ocupado = false;
    if (motivo) {
      erro.textContent = motivo;
      erro.hidden = false;
      secao.animate({ translate: ["0", "-9px", "8px", "-5px", "3px", "0"] }, { duration: semMovimento.matches ? 0 : 400 });
      campo.focus();
      campo.select();
      secao.scrollIntoView({ block: "center" });
      return;
    }
    secao.remove();
    botao.hidden = false;
    await (tipo === "gravacao" ? carregar : carregarFluxos)(posicoes(lista));
    lista.querySelector(`.particao[data-particao="${CSS.escape(nome)}"] .renomear-particao`)?.focus({ preventScroll: true });
  };
  campo.onkeydown = (evento) => {
    if (evento.key === "Enter") { evento.preventDefault(); confirmar(); }
    else if (evento.key === "Escape") { evento.preventDefault(); campo.value = ""; fechar(true); }
  };
  campo.oninput = () => (erro.hidden = true);
  campo.onblur = () => setTimeout(() => { if (document.activeElement !== campo) confirmar(); });
  botao.hidden = true;
  lista.append(secao);
  campo.focus();
  secao.scrollIntoView({ block: "center" });
}

/** Anima a saída de um elemento antes de tirá-lo (DESIGN.md §2: tudo que entra anima a saída). */
async function sumir(elemento) {
  if (!semMovimento.matches) {
    await elemento.animate({ opacity: [1, 0], transform: ["none", "translateY(10px) scale(.96)"] }, { duration: 220, easing: "ease-in" }).finished.catch(() => {});
  }
  elemento.remove();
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
