/* histórico: a lista das execuções e a janela que mostra as fotos uma a uma ou como vídeo */
const listaHistorico = $("#lista-historico");
const RESULTADOS = {
  terminou: { texto: "Terminou", icone: "check_circle" },
  interrompida: { texto: "Interrompida", icone: "stop_circle" },
  erro: { texto: "Erro", icone: "error" },
  "em andamento": { texto: "Em andamento", icone: "pending" },
};
let execucoes = []; // como o App as devolveu, da mais recente para a mais antiga
let idsDoHistorico = new Set(); // quem já entrou não entra de novo ao recarregar
let versaoDoHistorico = 0; // a leitura mais recente vale

const dataTexto = (iso) => {
  const d = new Date(iso);
  return `${dois(d.getDate())}/${dois(d.getMonth() + 1)}/${d.getFullYear()} · ${dois(d.getHours())}:${dois(d.getMinutes())}`;
};

/** "1:05", ou "1:02:05" de uma hora em diante; sem duração (em andamento, app fechado): "—". */
function duracaoTexto(segundos) {
  if (segundos === null) return "—";
  const total = Math.round(segundos), h = Math.floor(total / 3600), m = Math.floor(total % 3600 / 60);
  return `${h ? `${h}:${dois(m)}` : m}:${dois(total % 60)}`;
}

const fotosTexto = (n) => (n ? `${n} ${n === 1 ? "foto" : "fotos"}` : "Sem fotos");

function marcarResultado(raiz, resultado) {
  const { texto, icone } = RESULTADOS[resultado];
  raiz.dataset.resultado = resultado;
  raiz.querySelector(".resultado .icone").textContent = icone;
  raiz.querySelector(".resultado .texto").textContent = texto;
}

function mostrarMotivo(alvo, e) {
  alvo.textContent = e.motivo ?? "";
  alvo.hidden = !e.motivo;
}

/** Com `antes` (de posicoes()), os cartões não entram de novo: só deslizam. */
async function carregarHistorico(antes) {
  const minha = ++versaoDoHistorico;
  const lidas = await api().historico();
  if (minha !== versaoDoHistorico) return;
  execucoes = lidas;
  $("#vazio-historico").hidden = lidas.length > 0;
  $("#apagar-historico").hidden = lidas.length === 0;
  listaHistorico.replaceChildren(...lidas.map(criarExecucao));
  idsDoHistorico = new Set(lidas.map((e) => e.id));
  if (antes) deslizar(listaHistorico, antes);
}

function criarExecucao(e, i) {
  const cartao = $("#modelo-execucao").content.cloneNode(true).firstElementChild;
  cartao.dataset.nome = e.id; // o nome serve ao FLIP (posicoes)
  cartao.style.setProperty("--i", i);
  if (idsDoHistorico.has(e.id)) cartao.style.animation = "none";
  marcarResultado(cartao, e.resultado);
  cartao.querySelector(".alvo-tile .icone").textContent = e.tipo === "fluxo" ? "account_tree" : "ads_click";
  cartao.querySelector(".alvo-nome").textContent = e.nome;
  cartao.querySelector(".quando-execucao").textContent = [dataTexto(e.inicio), duracaoTexto(e.duracao), e.agendado && "agendada"].filter(Boolean).join(" · ");
  mostrarMotivo(cartao.querySelector(".motivo-execucao"), e);
  cartao.querySelector(".fotos-n").textContent = fotosTexto(e.fotos);
  cartao.onclick = () => abrirExecucao(e);
  return cartao;
}

/* a chave das fotos */
const chaveDasFotos = $("#chave-das-fotos");

function mostrarFotosLigadas(ligadas) {
  chaveDasFotos.checked = ligadas;
  $(".painel-fotos .estado").textContent = ligadas ? "Ligadas" : "Desligadas";
}

chaveDasFotos.onchange = async () => {
  const ligadas = chaveDasFotos.checked;
  mostrarFotosLigadas(ligadas);
  const motivo = await api().ligar_fotos(ligadas);
  if (motivo) {
    mostrarFotosLigadas(!ligadas);
    avisar(motivo, true);
  }
};

/* apagar o histórico */
const modalApagar = $("#apagar");
$("#apagar-historico").onclick = async () => {
  if (await abrir(modalApagar) === "ok") await carregarHistorico();
};
$("#apagar form").onsubmit = async (evento) => {
  evento.preventDefault();
  const motivo = await api().apagar_historico();
  if (motivo) recusar(modalApagar, motivo);
  else modalApagar.close("ok");
};

/* a execução aberta. As fotos vêm uma a uma do App e ficam num cache pequeno (as 40 mais recentes);
   a lista só tem os dados (instante, área, cliques), então 10.000 fotos custam um elemento só: o da foto à mostra. */
const modalExecucao = $("#ver-execucao");
const quadro = modalExecucao.querySelector(".quadro"), imagem = quadro.querySelector("img");
const botaoTocar = modalExecucao.querySelector(".tocar"), barraDeTempo = modalExecucao.querySelector(".tempo");
const telaDeMarcas = modalExecucao.querySelector("canvas.marcas");
const FOTOS_NO_CACHE = 40;
const FOLGA_DO_INDICE = 0.0005; // o relógio chega à foto com erro de arredondamento
const cacheDeFotos = new Map(); // "execução/arquivo" -> Promise do data URL (ou null), da menos à mais recente
const video = { id: null, fotos: [], i: 0, t: 0, vel: 1, tocando: false, marca: 0, timer: 0, versaoDaFoto: 0, aberta: false };

function carregarFoto(arquivo) {
  const chave = `${video.id}/${arquivo}`;
  let foto = cacheDeFotos.get(chave);
  if (foto) cacheDeFotos.delete(chave); // reinserir: passa a ser a mais recente
  else foto = Promise.resolve(api().foto(video.id, arquivo)).catch(() => null);
  cacheDeFotos.set(chave, foto);
  while (cacheDeFotos.size > FOTOS_NO_CACHE) cacheDeFotos.delete(cacheDeFotos.keys().next().value);
  return foto;
}

/** A última foto cujo instante já passou; busca binária, porque são milhares. */
function indiceEm(t) {
  let a = 0, b = video.fotos.length - 1;
  while (a < b) {
    const meio = (a + b + 1) >> 1;
    if (video.fotos[meio].tempo <= t + FOLGA_DO_INDICE) a = meio;
    else b = meio - 1;
  }
  return a;
}

const instanteDoVideo = () => video.t + (video.tocando ? (performance.now() - video.marca) / 1000 * video.vel : 0);

function marcarBarra(valor) {
  const { min, max } = barraDeTempo;
  barraDeTempo.value = valor;
  barraDeTempo.style.setProperty("--p", `${max > min ? (valor - min) / (max - min) * 100 : 0}%`);
}

/** As marcas dos cliques da foto: o ponto fica onde o clique foi dado, em proporção da área fotografada. */
function desenharCliques(foto) {
  const [x0, y0, largura, altura] = foto.area;
  quadro.style.setProperty("--ar", largura / altura);
  quadro.querySelectorAll(".marca").forEach((m) => m.remove());
  for (const [x, y] of foto.cliques) {
    const px = (x - x0) / largura, py = (y - y0) / altura;
    if (px < 0 || px > 1 || py < 0 || py > 1) continue; // o clique foi em outro monitor
    const marca = document.createElement("i");
    marca.className = "marca";
    marca.style.left = `${px * 100}%`;
    marca.style.top = `${py * 100}%`;
    quadro.append(marca);
  }
}

function mostrarFoto(i, { mover = true } = {}) {
  const foto = video.fotos[i], minha = ++video.versaoDaFoto;
  video.i = i;
  const cliques = foto.cliques.length;
  modalExecucao.querySelector(".legenda").textContent = [
    `Foto ${i + 1} de ${video.fotos.length}`, duracaoTexto(foto.tempo),
    cliques && `${cliques} ${cliques === 1 ? "clique" : "cliques"}`,
  ].filter(Boolean).join(" · ");
  if (mover) marcarBarra(foto.tempo);
  desenharCliques(foto);
  carregarFoto(foto.arquivo).then((url) => {
    if (minha !== video.versaoDaFoto) return; // já mostra outra: essa chegou tarde
    quadro.querySelector(".foto-falta").hidden = url !== null;
    imagem.hidden = url === null;
    if (url) imagem.src = url;
  });
  const adiante = video.tocando ? Math.min(24, 3 + 2 * video.vel) : 2; // no vídeo, as próximas já vêm a caminho
  for (let k = 1; k <= adiante && i + k < video.fotos.length; k++) carregarFoto(video.fotos[i + k].arquivo);
  if (i > 0 && !video.tocando) carregarFoto(video.fotos[i - 1].arquivo);
}

function desenharMarcas() {
  const { min, max } = barraDeTempo, dpr = devicePixelRatio || 1;
  const largura = telaDeMarcas.clientWidth, comCliques = video.fotos.filter((f) => f.cliques.length);
  telaDeMarcas.width = Math.round(largura * dpr);
  telaDeMarcas.height = Math.round(telaDeMarcas.clientHeight * dpr);
  telaDeMarcas.dataset.marcas = comCliques.length;
  const c = telaDeMarcas.getContext("2d");
  c.scale(dpr, dpr);
  c.fillStyle = getComputedStyle(document.documentElement).getPropertyValue("--primary-color").trim();
  for (const f of comCliques) { // 12px: o meio do botão da barra nas pontas
    const x = 12 + (max > min ? (f.tempo - min) / (max - min) : 0) * (largura - 24);
    c.fillRect(Math.round(x - 1), 0, 2, telaDeMarcas.clientHeight);
  }
}

function mostrarBotaoTocar() {
  botaoTocar.setAttribute("aria-label", video.tocando ? "Pausar" : "Reproduzir");
  botaoTocar.querySelector(".icone").textContent = video.tocando ? "pause" : "play_arrow";
}

function parar() {
  if (video.tocando) video.t = instanteDoVideo();
  video.tocando = false;
  clearTimeout(video.timer);
  mostrarBotaoTocar();
}

/** Mostra a foto do instante e espera o instante da próxima: o ritmo é o do tempo real de cada foto, dividido pela velocidade. */
function seguir() {
  clearTimeout(video.timer);
  if (!video.tocando) return;
  const t = instanteDoVideo(), i = indiceEm(t);
  if (i !== video.i) mostrarFoto(i);
  if (i >= video.fotos.length - 1) {
    video.t = video.fotos[i].tempo;
    return parar();
  }
  video.timer = setTimeout(seguir, Math.max((video.fotos[i + 1].tempo - t) / video.vel * 1000, 0));
}

function tocar() {
  if (video.i >= video.fotos.length - 1) { // no fim: recomeça
    video.t = video.fotos[0].tempo;
    mostrarFoto(0);
  }
  video.tocando = true;
  video.marca = performance.now();
  mostrarBotaoTocar();
  seguir();
}

/** Vai ao instante `t` sem parar o vídeo, se ele estiver tocando. */
function irAoInstante(t, { mover = true } = {}) {
  video.t = t;
  video.marca = performance.now();
  const i = indiceEm(t);
  if (i !== video.i) mostrarFoto(i, { mover });
  if (!mover) barraDeTempo.style.setProperty("--p", `${(t - barraDeTempo.min) / (barraDeTempo.max - barraDeTempo.min) * 100}%`);
  seguir();
}

function irParaFoto(i) {
  parar();
  const alvo = Math.max(0, Math.min(i, video.fotos.length - 1));
  video.t = video.fotos[alvo].tempo;
  mostrarFoto(alvo);
}

botaoTocar.onclick = () => (video.tocando ? parar() : tocar());
for (const radio of modalExecucao.querySelectorAll(".velocidades input")) {
  radio.onchange = () => {
    if (video.tocando) { // a velocidade nova vale daqui para a frente, sem voltar ao começo
      video.t = instanteDoVideo();
      video.marca = performance.now();
    }
    video.vel = Number(radio.value);
    seguir();
  };
}
barraDeTempo.oninput = () => irAoInstante(Number(barraDeTempo.value), { mover: false });
modalExecucao.addEventListener("keydown", (evento) => {
  if (!video.fotos.length || evento.ctrlKey || evento.altKey || evento.metaKey || evento.target.matches("input[type=radio]")) return;
  const destino = {
    ArrowRight: video.i + 1, ArrowLeft: video.i - 1, Home: 0, End: video.fotos.length - 1,
  }[evento.key];
  if (destino === undefined) return;
  evento.preventDefault();
  irParaFoto(destino);
});
modalExecucao.addEventListener("close", () => {
  parar();
  video.versaoDaFoto++; // o que ainda estiver a caminho não aparece
  cacheDeFotos.clear();
  imagem.removeAttribute("src");
  video.fotos = [];
});
new ResizeObserver(() => modalExecucao.open && video.fotos.length && desenharMarcas()).observe(telaDeMarcas);

/** Fotos que sumiram deixam buracos: no começo (apagadas para liberar espaço), no meio ou no fim. */
function faltamFotos(fotos, duracao) {
  if (!fotos.length) return false;
  const buraco = fotos.some((f, i) => i && f.tempo - fotos[i - 1].tempo > 3);
  return buraco || fotos[0].tempo > 2 || (duracao !== null && duracao - fotos.at(-1).tempo > 3); // shortcut: heurística, a lista não diz quantas sumiram
}

/** As decisões, os laços e os fluxos de dentro da execução, com o instante de cada um (ícone pelo ramo: ENTÃO, SENÃO, laço ou fluxo). */
function mostrarLinhas(linhas) {
  const lista = modalExecucao.querySelector(".linhas-execucao");
  lista.hidden = !linhas.length;
  lista.replaceChildren(...linhas.map((l) => {
    const item = document.createElement("li");
    item.dataset.ramo = l.ramo ?? "laco";
    item.style.setProperty("--recuo", l.recuo ?? 0); // as linhas de um fluxo de dentro ficam recuadas
    item.innerHTML = '<span class="icone" aria-hidden="true"></span><span class="tempo-linha"></span><span class="texto-linha"></span>';
    item.querySelector(".icone").textContent = { entao: "check", senao: "close", laco: "repeat", fluxo: "account_tree", calculo: "calculate", transcricao: "document_scanner", clicar_em: "touch_app", respondeu: "neurology", duvida: "help" }[item.dataset.ramo] ?? "repeat";
    item.querySelector(".tempo-linha").textContent = duracaoTexto(l.tempo ?? 0);
    item.querySelector(".texto-linha").textContent = l.texto;
    return item;
  }));
}

let abrindoExecucao = false;
async function abrirExecucao(e) {
  if (abrindoExecucao) return;
  abrindoExecucao = true;
  try {
    const [fotos, linhas] = await Promise.all([api().fotos_da_execucao(e.id), api().linhas_da_execucao(e.id)]);
    video.id = e.id;
    video.fotos = fotos;
    video.i = 0;
    video.t = fotos[0]?.tempo ?? 0;
    video.vel = 1;
    video.tocando = false;
    modalExecucao.querySelector("input[name=video][value='1']").checked = true;
    modalExecucao.querySelector("h2").textContent = e.nome;
    modalExecucao.querySelector("h2").title = e.nome;
    modalExecucao.querySelector(".sub-execucao").textContent = [dataTexto(e.inicio), duracaoTexto(e.duracao), e.agendado && "agendada"].filter(Boolean).join(" · ");
    modalExecucao.querySelector(".caixa").textContent = e.tipo === "fluxo" ? "account_tree" : "ads_click";
    marcarResultado(modalExecucao, e.resultado);
    mostrarMotivo(modalExecucao.querySelector(".motivo-execucao"), e);
    const comFotos = fotos.length > 0;
    quadro.hidden = !comFotos;
    modalExecucao.querySelector(".sem-fotos").hidden = comFotos;
    modalExecucao.querySelector(".controle").hidden = !comFotos;
    modalExecucao.querySelector(".faltam-fotos").hidden = !faltamFotos(fotos, e.duracao);
    mostrarLinhas(linhas);
    imagem.hidden = true;
    quadro.querySelector(".foto-falta").hidden = true;
    mostrarBotaoTocar();
    abrir(modalExecucao);
    if (comFotos) {
      barraDeTempo.min = fotos[0].tempo;
      barraDeTempo.max = fotos.at(-1).tempo;
      barraDeTempo.disabled = fotos.length < 2;
      desenharMarcas();
      mostrarFoto(0);
    }
  } finally {
    abrindoExecucao = false;
  }
}
