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
/* gravar em outra resolução */
const campoGravarEm = modalAtalhos.querySelector("[name=gravar-em]");
const valorDoModo = (modo) => modo.join("x");

async function mostrarGravarEm() {
  const { escolha, modos } = await api().gravar_em();
  campoGravarEm.replaceChildren(new Option("Resolução atual", ""), ...modos.map((m) => new Option(`${m[0]}×${m[1]}`, valorDoModo(m))));
  campoGravarEm.value = escolha ? valorDoModo(escolha) : "";
  campoGravarEm.disabled = !modos.length;
}

campoGravarEm.onchange = async () => {
  const modo = campoGravarEm.value ? campoGravarEm.value.split("x").map(Number) : null;
  const motivo = await api().salvar_gravar_em(modo);
  if (motivo) recusar(modalAtalhos, motivo);
  mostrarGravarEm();
};

$("#abrir-atalhos").onclick = async () => {
  await mostrarGravarEm(); // os modos podem ter mudado desde a última vez
  abrir(modalAtalhos);
};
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
  limparSelecao();
  ligarRelogioDaAgenda(nome === "agendamentos");
  if (nome === "agendamentos") { // a lista é lida de novo e os cartões entram em cascata
    idsVistos.clear();
    carregarAgendamentos();
  }
  if (nome === "ia") carregarModelos();
  if (nome === "historico") { // a lista é lida de novo e os cartões entram em cascata
    idsDoHistorico.clear();
    carregarHistorico();
  }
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

const EXCLUIR = {
  gravacao: {
    lista: "#lista", recarregar: carregar, excluir: (nome) => api().excluir(nome), titulo: "Excluir gravação",
    antes: "A gravação ", depois: " será excluída e não poderá ser recuperada.", nota: "",
    elemento: (nome) => `#lista .gravacao[data-nome="${CSS.escape(nome)}"]`,
    lote: { titulo: "Excluir gravações", antes: "As ", nome: "gravações", depois: " selecionadas serão excluídas e não poderão ser recuperadas.", nota: "" },
  },
  fluxo: {
    lista: "#lista-fluxos", recarregar: carregarFluxos, excluir: (nome) => api().excluir_fluxo(nome), titulo: "Excluir fluxo",
    antes: "O fluxo ", depois: " será excluído e não poderá ser recuperado.", nota: "As gravações dele continuam salvas.",
    elemento: (nome) => `#lista-fluxos .gravacao[data-nome="${CSS.escape(nome)}"]`,
    lote: { titulo: "Excluir fluxos", antes: "Os ", nome: "fluxos", depois: " selecionados serão excluídos e não poderão ser recuperados.", nota: "As gravações deles continuam salvas." },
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
  agendamento: { // a chave é o id
    lista: "#lista-agendamentos", recarregar: carregarAgendamentos, excluir: (id) => api().excluir_agendamento(id), titulo: "Excluir agendamento",
    antes: "O agendamento ", depois: " será excluído e não poderá ser recuperado.", nota: "",
    mostrar: (id) => { const a = agendas.find((x) => x.id === id); return `${a.nome} (${a.hora})`; },
    elemento: (id) => `#lista-agendamentos .agendamento[data-id="${id}"]`,
  },
};

/** `nome` pode ser a lista da Seleção (gravações ou fluxos): uma confirmação só, com a contagem e os avisos de todos. */
async function excluir(nome, tipo = "gravacao") {
  const modal = $("#excluir"), nomes = [nome].flat(), lote = nomes.length > 1, alvo = EXCLUIR[tipo], textos = lote ? alvo.lote : alvo;
  const baixos = new Set(nomes.map((n) => String(n).toLowerCase()));
  modal.nomes = nomes.map(String);
  modal.dataset.tipo = tipo;
  $("#titulo-excluir").textContent = textos.titulo;
  modal.querySelector(".antes").textContent = textos.antes;
  modal.querySelector(".depois").textContent = textos.depois;
  let nota = textos.nota;
  if (tipo === "gravacao") {
    const usam = (await api().listar_fluxos()).fluxos.filter((f) => f.gravacoes.some((g) => nomes.includes(g.nome)));
    if (usam.length) nota = `${lote ? "Elas também saem" : "Ela também sai"} destes fluxos: ${usam.map((f) => f.nome).join(", ")}.`;
  }
  if (tipo === "fluxo") {
    const usam = (await api().listar_fluxos()).fluxos.filter((f) => !baixos.has(f.nome.toLowerCase()) && f.fluxos.some((n) => baixos.has(n.toLowerCase())));
    if (usam.length) nota = `${nota} O bloco Fluxo ${lote ? "deles" : "dele"} também sai destes fluxos: ${usam.map((f) => f.nome).join(", ")}.`;
  }
  if (tipo === "gravacao" || tipo === "fluxo") {
    const saem = (await api().agendamentos()).filter((a) => a.tipo === tipo && baixos.has(a.nome.toLowerCase()));
    if (saem.length) {
      const lista = saem.map((a) => `${a.hora} (${textoDias(a)})`).join(", ");
      nota = [nota, `${saem.length === 1 ? "Sai junto o agendamento" : "Saem junto os agendamentos"}: ${lista}.`].filter(Boolean).join(" ");
    }
  }
  modal.querySelector(".nota-excluir").textContent = nota;
  modal.querySelector(".nota-excluir").hidden = !nota;
  modal.querySelector(".alvo").textContent = lote ? `${nomes.length} ${textos.nome}` : alvo.mostrar?.(nome) ?? nome;
  const itens = nomes.map((n) => $(alvo.elemento(n))).filter(Boolean);
  delete modal.dataset.falhou;
  const confirmado = await abrir(modal) === "ok";
  if (!confirmado && !modal.dataset.falhou) return;
  const antes = posicoes($(alvo.lista));
  if (confirmado) {
    await Promise.all(itens.map((item) => item.animate(
      { opacity: [1, 0], transform: ["none", "scale(.8)"] },
      { duration: ms(250), easing: "ease-in-out", fill: "forwards" },
    ).finished));
  }
  await alvo.recarregar(antes);
  if (tipo === "gravacao") carregarFluxos(posicoes($("#lista-fluxos")));
  if (tipo === "gravacao" || tipo === "fluxo") carregarAgendamentos(posicoes($("#lista-agendamentos"))); // os agendados dela saíram junto
}

$("#excluir form").onsubmit = async (evento) => {
  evento.preventDefault();
  const modal = $("#excluir");
  while (modal.nomes.length) { // em lote, um por um; o que falhar para e avisa (tentar de novo segue dele), e a lista é relida ao fechar
    const motivo = await EXCLUIR[modal.dataset.tipo].excluir(modal.nomes[0]);
    if (motivo) {
      modal.dataset.falhou = true;
      return recusar(modal, motivo);
    }
    modal.nomes.shift();
  }
  modal.close("ok");
};

const ACOES = {
  gravacao: { editar: editarGravacao, excluir },
  fluxo: { editar: abrirEditor, ajustar: abrirAjuste, excluir: (nome) => excluir(nome, "fluxo") },
};

/** O usuário clicou no aviso do Windows: mostra o que vai rodar e deixa não rodar aquela ocorrência. */
async function mostrarAviso({ id, ocorrencia, nome }) {
  const modal = $("#aviso-agendamento");
  const [a] = await Promise.all([api().agendamentos().then((lista) => lista.find((x) => x.id === id)), trocarAba("agendamentos")]);
  if (modal.open) modal.close("");
  modal.querySelector(".pergunta").textContent = `Vai rodar ${a?.tipo === "fluxo" ? "o fluxo" : "a gravação"} "${nome}" (${quando(ocorrencia)}).`;
  modal.querySelector(".nao-rodar").onclick = async () => {
    const motivo = await api().nao_rodar(id, ocorrencia);
    if (motivo) return recusar(modal, motivo);
    modal.close("");
    carregarAgendamentos(posicoes(listaAgenda));
  };
  abrir(modal);
}

/** Chamada pelo Python. Os eventos estão descritos em App. */
function aoNotificar(evento, dados) {
  if (evento === "agendamento") mostrarAviso(dados);
  if (evento === "inicio" && $("#ajustes").open) $("#ajustes").close(""); // a seleção pode mudar
  if (evento === "aviso") avisar(dados);
  if (evento === "ponto") perguntarPonto(dados);
  if (evento === "fim" && dados.aviso) avisar(dados.aviso);
  if (evento === "fim" && abaAtual === "historico") carregarHistorico(posicoes(listaHistorico));
  if (evento === "fim" && dados.agendado) carregarAgendamentos(posicoes($("#lista-agendamentos")));
  if (evento === "fim" && dados.nomear) nomear();
  if (evento === "fim" && dados.substituir) substituir(dados.substituir);
  if (evento === "atualizacao") mostrarAtualizacao(dados);
  if (evento === "modelos") mostrarModelos(dados);
  if (evento === "abrir_ia") trocarAba("ia");
  if (evento === "fluxos") carregarFluxos(posicoes($("#lista-fluxos"))); // o editor salvou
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
  carregarAgendamentos().catch(() => { /* a aba tenta de novo ao abrir */ });
  api().fotos_ligadas().then(mostrarFotosLigadas).catch(() => { /* a chave fica desligada até a ponte responder */ });
  api().pausa().then(mostrarPausa).catch(() => { /* o campo fica vazio até a ponte responder */ });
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
