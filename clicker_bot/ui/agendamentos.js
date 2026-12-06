/* agendamentos */
const NOMES_DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]; // 0 = segunda, como no App
const dois = (n) => String(n).padStart(2, "0");
const horaMinutoSegundo = (t) => [Math.floor(t / 3600), Math.floor(t / 60) % 60, t % 60].map(dois).join(":");
const inicioDoDia = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
const diaIso = (d) => `${d.getFullYear()}-${dois(d.getMonth() + 1)}-${dois(d.getDate())}`;
const dataDe = (iso) => { const [a, m, d] = iso.split("-").map(Number); return new Date(a, m - 1, d); };
const semana = (d) => (d.getDay() + 6) % 7;

/** "segunda, 8:00"; com 7 dias ou mais de distância, a data junto: "sexta (11/12), 8:00". */
function quando(iso) {
  const d = new Date(iso), dias = Math.round((inicioDoDia(d) - inicioDoDia(new Date())) / 864e5);
  return `${NOMES_DIAS[semana(d)]}${dias >= 7 ? ` (${dois(d.getDate())}/${dois(d.getMonth() + 1)})` : ""}, ${d.getHours()}:${dois(d.getMinutes())}`;
}

/** "agora", "em 20 min", "em 3 h 20 min", "em 2 d 3 h": de um dia em diante os minutos não importam. */
function emTexto(ms) {
  const min = Math.ceil(ms / 60000);
  if (min <= 0) return "agora";
  const d = Math.floor(min / 1440), h = Math.floor(min % 1440 / 60), m = min % 60;
  return `em ${[d && `${d} d`, h && `${h} h`, m && !d && `${m} min`].filter(Boolean).join(" ")}`;
}

function textoDias(a) {
  if (a.data) {
    const d = dataDe(a.data), opcoes = { weekday: "short", day: "numeric", month: "short" };
    return d.toLocaleDateString("pt-BR", d.getFullYear() === new Date().getFullYear() ? opcoes : { ...opcoes, year: "numeric" });
  }
  const dias = [...a.dias].sort().join("");
  return dias === "0123456" ? "Todos os dias" : dias === "01234" ? "Dias úteis" : dias === "56" ? "Fins de semana"
    : [...a.dias].sort().map((d) => NOMES_DIAS[d].slice(0, 1).toUpperCase() + NOMES_DIAS[d].slice(1, 3)).join(" · ");
}

let agendas = []; // como o App as devolveu, por horário
let idsVistos = new Set(); // quem já entrou não entra de novo ao recarregar
let versaoDaAgenda = 0; // a leitura mais recente vale
let alvosDeAgenda = { gravacao: [], fluxo: [] }; // { nome, icone }
const listaAgenda = $("#lista-agendamentos");

async function carregarAlvos() {
  const [{ gravacoes }, { fluxos: lidos }] = await Promise.all([api().listar(), api().listar_fluxos()]);
  alvosDeAgenda = {
    gravacao: gravacoes.map(({ nome, icone }) => ({ nome, icone })),
    fluxo: lidos.map(({ nome, icone }) => ({ nome, icone })),
  };
}

/** Com `antes` (de posicoes()), os cartões não entram de novo: só deslizam. */
async function carregarAgendamentos(antes) {
  const minha = ++versaoDaAgenda;
  const [lidos] = await Promise.all([api().agendamentos(), carregarAlvos()]);
  if (minha !== versaoDaAgenda) return;
  agendas = lidos.sort((a, b) => a.hora.localeCompare(b.hora));
  $("#vazio-agendamentos").hidden = agendas.length > 0;
  listaAgenda.replaceChildren(...agendas.map(criarCartao));
  idsVistos = new Set(agendas.map((a) => a.id));
  if (antes) deslizar(listaAgenda, antes);
  atualizarFalta();
}

function criarCartao(a, i) {
  const cartao = $("#modelo-agendamento").content.cloneNode(true).firstElementChild;
  const alvo = alvosDeAgenda[a.tipo].find((x) => x.nome.toLowerCase() === a.nome.toLowerCase());
  const pausado = a.ligado && a.proxima !== a.seguinte; // só a próxima vez fica de fora
  const [abrirBotao, chave, religar] = cartao.querySelectorAll(".abrir, .chave input, .religar");
  cartao.dataset.id = cartao.dataset.nome = a.id; // o nome serve ao FLIP (posicoes)
  cartao.style.setProperty("--i", i);
  cartao.classList.toggle("desligado", !a.ligado);
  if (idsVistos.has(a.id)) cartao.style.animation = "none";
  cartao.querySelector(".hora").textContent = a.hora;
  cartao.querySelector(".dias").textContent = textoDias(a);
  cartao.querySelector(".alvo-tile .icone").textContent = alvo?.icone || (a.tipo === "fluxo" ? "account_tree" : "ads_click");
  cartao.querySelector(".alvo-nome").textContent = a.nome;
  cartao.querySelector(".falta").hidden = !(a.ligado && a.proxima && !pausado);
  cartao.querySelector(".mais").textContent = [
    a.tipo === "fluxo" ? "Fluxo" : "Gravação",
    a.tempo ? `${horaMinutoSegundo(a.tempo)} de execução` : `${a.repeticoes} ${a.repeticoes === 1 ? "repetição" : "repetições"}`,
    a.antecedencia ? `aviso ${a.antecedencia} min antes` : "sem aviso",
  ].join(" · ");
  const pausa = cartao.querySelector(".pausa");
  pausa.hidden = !pausado;
  if (pausado) pausa.querySelector(".texto").textContent = a.proxima ? `Pausado só desta vez · volta ${quando(a.proxima)}` : "Não vai rodar";
  abrirBotao.setAttribute("aria-label", `Editar o agendamento de ${a.nome} às ${a.hora}`);
  abrirBotao.onclick = () => abrirAgendamento(a);
  chave.checked = a.ligado;
  chave.setAttribute("aria-label", `Agendamento de ${a.nome} às ${a.hora}`);
  chave.onchange = () => mudarChave(a, chave);
  religar.onclick = () => responderAgenda(a, api().pular_agendamento(a.id, false));
  return cartao;
}

/** Espera o App, mostra o motivo se ele recusou e lê a lista de novo. */
async function responderAgenda(a, resposta) {
  const motivo = await resposta;
  if (motivo) avisar(motivo, true);
  await carregarAgendamentos(posicoes(listaAgenda));
  listaAgenda.querySelector(`[data-id="${a.id}"] .chave input`)?.focus({ preventScroll: true });
}

/** Desligar um semanal que ainda vai rodar pergunta se é só dessa vez; fechar a pergunta devolve a chave. */
async function mudarChave(a, chave) {
  if (chave.checked || !a.ligado || !a.dias || a.proxima !== a.seguinte || !a.seguinte) {
    return responderAgenda(a, api().ligar_agendamento(a.id, chave.checked));
  }
  const hoje = a.seguinte.slice(0, 10) === diaIso(new Date());
  $("#desligar .pergunta").textContent = hoje ? "Desabilitar só por hoje?" : `Só na próxima vez (${quando(a.seguinte)})?`;
  const resposta = await abrir($("#desligar"));
  if (!resposta) return void (chave.checked = true);
  return responderAgenda(a, resposta === "sim" ? api().pular_agendamento(a.id, true) : api().ligar_agendamento(a.id, false));
}

/** Atualiza "falta quanto" com a hora de agora. Devolve true se algum horário já chegou (a lista está velha). */
function atualizarFalta() {
  const agora = Date.now();
  let menor = null;
  for (const a of agendas) {
    if (!a.proxima) continue;
    const falta = new Date(a.proxima) - agora;
    const texto = emTexto(falta);
    const alvo = listaAgenda.querySelector(`[data-id="${a.id}"] .falta`);
    if (alvo) alvo.textContent = texto[0].toUpperCase() + texto.slice(1);
    if (menor === null || falta < menor) menor = falta;
  }
  const proximo = $("#proximo");
  proximo.hidden = menor === null;
  if (menor !== null) proximo.querySelector(".texto").textContent = `Próximo ${emTexto(menor)}`;
  return menor !== null && menor <= 0;
}

let relogioDaAgenda = null;
function ligarRelogioDaAgenda(ligar) {
  clearInterval(relogioDaAgenda);
  relogioDaAgenda = ligar ? setInterval(() => atualizarFalta() && carregarAgendamentos(posicoes(listaAgenda)), 15000) : null;
}

/* a hora em colunas que giram: roda do mouse, arrastar, clique num vizinho, setas e dígitos */
const ALTURA_DA_RODA = 38; // a mesma de --alt no CSS

function criarRoda(raiz, total, aoCompletar) {
  const faixa = raiz.querySelector(".faixa");
  const itens = [-2, -1, 0, 1, 2].map((o) => {
    const n = Object.assign(document.createElement("span"), { className: "n" });
    n.dataset.o = o; // distância do valor escolhido
    return n;
  });
  faixa.append(...itens);
  let valor = 0, digitos = "", rolado = 0, acumulado = 0, pegada = null, fimDosDigitos;

  function mostrar() {
    for (const n of itens) n.textContent = dois((((valor + Number(n.dataset.o)) % total) + total) % total);
    raiz.setAttribute("aria-valuenow", valor);
    raiz.setAttribute("aria-valuetext", dois(valor));
  }
  function passo(n, animar = true) {
    if (!n) return;
    valor = (((valor + n) % total) + total) % total;
    mostrar();
    if (animar) { // a lista parte de onde estava e assenta com a mola
      faixa.animate(
        { transform: [`translateY(${Math.sign(n) * Math.min(Math.abs(n), 2) * ALTURA_DA_RODA}px)`, "none"] },
        { duration: ms(400), easing: "cubic-bezier(0.34, 1.56, 0.64, 1)" },
      );
    }
  }
  function digitar(d) {
    digitos = digitos.length < 2 ? digitos + d : d;
    if (Number(digitos) >= total) digitos = d;
    valor = Number(digitos);
    mostrar();
    clearTimeout(fimDosDigitos);
    fimDosDigitos = setTimeout(() => (digitos = ""), 1500);
    if (digitos.length === 2 || Number(digitos) * 10 >= total) { // não cabe outro dígito
      digitos = "";
      aoCompletar?.();
    }
  }

  raiz.addEventListener("wheel", (evento) => {
    evento.preventDefault();
    rolado += evento.deltaY;
    const n = Math.trunc(rolado / 100); // um clique da roda = um valor; o toque fino acumula
    rolado -= n * 100;
    passo(n);
  }, { passive: false });
  raiz.addEventListener("pointerdown", (evento) => {
    if (evento.button !== 0) return;
    pegada = { y: evento.clientY, distancia: 0 };
    raiz.setPointerCapture(evento.pointerId);
  });
  raiz.addEventListener("pointermove", (evento) => {
    if (!pegada) return;
    const dy = pegada.y - evento.clientY; // para cima avança
    pegada.y = evento.clientY;
    pegada.distancia += Math.abs(dy);
    acumulado += dy;
    const n = Math.trunc(acumulado / ALTURA_DA_RODA);
    acumulado -= n * ALTURA_DA_RODA;
    passo(n, false);
    faixa.style.translate = `0 ${-acumulado}px`;
  });
  const soltar = (evento) => {
    if (!pegada) return;
    const { distancia } = pegada, resto = faixa.style.translate;
    pegada = null;
    acumulado = 0;
    faixa.style.translate = "";
    if (resto) faixa.animate({ translate: [resto, "0 0"] }, { duration: ms(350), easing: "cubic-bezier(0.34, 1.56, 0.64, 1)" });
    if (distancia > 6 || evento.type !== "pointerup") return;
    // o ponteiro está capturado: o clique não chega ao vizinho, então ele é achado pelo ponto
    const vizinho = document.elementFromPoint(evento.clientX, evento.clientY)?.closest(".n");
    if (vizinho) passo(Number(vizinho.dataset.o));
  };
  raiz.addEventListener("pointerup", soltar);
  raiz.addEventListener("pointercancel", soltar);
  raiz.addEventListener("blur", () => (digitos = ""));
  raiz.addEventListener("keydown", (evento) => {
    if (evento.ctrlKey || evento.altKey || evento.metaKey) return;
    const grande = total === 24 ? 6 : 10;
    const n = { ArrowDown: 1, ArrowUp: -1, PageDown: grande, PageUp: -grande }[evento.key];
    if (n) passo(n);
    else if (evento.key === "Home") passo(-valor);
    else if (evento.key === "End") passo(total - 1 - valor);
    else if (/^\d$/.test(evento.key)) digitar(evento.key);
    else return;
    evento.preventDefault();
  });
  mostrar();
  return {
    get valor() { return valor; },
    definir(novo) { valor = novo; digitos = ""; mostrar(); },
  };
}

/* o calendário: sem datas passadas nem a mais de um ano (o mesmo limite do App) */
const DIAS_A_FRENTE = 365;

function criarCalendario(raiz) {
  raiz.innerHTML = `<div class="cabeca">
      <button type="button" class="mes-anterior icone" aria-label="Mês anterior">chevron_left</button>
      <span class="mes-ano" aria-live="polite"></span>
      <button type="button" class="mes-proximo icone" aria-label="Próximo mês">chevron_right</button>
    </div>
    <div class="dias-da-semana" aria-hidden="true">${["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"].map((d) => `<span>${d[0]}</span>`).join("")}</div>
    <div class="grade-dias"></div>`;
  const grade = raiz.querySelector(".grade-dias"), anterior = raiz.querySelector(".mes-anterior"), proximo = raiz.querySelector(".mes-proximo");
  let mes = null, escolhida = null, parada = null; // mes: o dia 1 do mês à mostra; parada: onde o Tab chega (ISO)
  const hoje = () => inicioDoDia(new Date());
  const limite = () => { const h = hoje(); return new Date(h.getFullYear(), h.getMonth(), h.getDate() + DIAS_A_FRENTE); };
  const primeiroDe = (d) => new Date(d.getFullYear(), d.getMonth(), 1);

  function marcar() {
    for (const dia of grade.children) dia.setAttribute("aria-pressed", dia.dataset.data === escolhida);
  }

  function desenhar(sentido = 0) {
    const h = hoje(), max = limite(), ano = mes.getFullYear(), m = mes.getMonth();
    raiz.querySelector(".mes-ano").textContent = mes.toLocaleDateString("pt-BR", { month: "long", year: "numeric" });
    anterior.disabled = mes <= primeiroDe(h);
    proximo.disabled = new Date(ano, m + 1, 1) > max;
    const dias = Array.from({ length: new Date(ano, m + 1, 0).getDate() }, (_, i) => new Date(ano, m, i + 1));
    const vale = (d) => d >= h && d <= max;
    const ponto = dias.find((d) => diaIso(d) === parada && vale(d)) ?? dias.find(vale); // a única parada do Tab
    grade.replaceChildren(...Array.from({ length: semana(mes) }, () => document.createElement("span")), ...dias.map((d) => {
      const dia = document.createElement("button"), iso = diaIso(d);
      dia.type = "button";
      dia.className = "dia";
      dia.dataset.data = iso;
      dia.textContent = d.getDate();
      dia.setAttribute("aria-label", d.toLocaleDateString("pt-BR", { day: "numeric", month: "long", year: "numeric" }));
      dia.disabled = !vale(d);
      dia.classList.toggle("hoje", +d === +h);
      dia.tabIndex = ponto && iso === diaIso(ponto) ? 0 : -1;
      dia.onclick = () => {
        escolhida = parada = iso;
        marcar();
      };
      return dia;
    }));
    marcar();
    if (sentido) grade.animate(
      { opacity: [0, 1], transform: [`translateX(${sentido * 18}px)`, "none"] },
      { duration: ms(400), easing: "cubic-bezier(0.34, 1.56, 0.64, 1)" },
    );
  }

  function trocarMes(sentido) {
    mes = new Date(mes.getFullYear(), mes.getMonth() + sentido, 1);
    desenhar(sentido);
  }

  anterior.onclick = () => trocarMes(-1);
  proximo.onclick = () => trocarMes(1);
  grade.onkeydown = (evento) => {
    const atual = document.activeElement.dataset?.data;
    const passo = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 7, ArrowUp: -7 }[evento.key];
    const mudanca = evento.key === "PageDown" ? 1 : evento.key === "PageUp" ? -1 : 0;
    if (!atual || !(passo || mudanca)) return;
    evento.preventDefault();
    const base = dataDe(atual);
    let alvo = passo ? new Date(base.getFullYear(), base.getMonth(), base.getDate() + passo)
      : new Date(base.getFullYear(), base.getMonth() + mudanca, Math.min(base.getDate(), new Date(base.getFullYear(), base.getMonth() + mudanca + 1, 0).getDate()));
    alvo = new Date(Math.min(Math.max(+alvo, +hoje()), +limite()));
    const antigo = mes;
    mes = primeiroDe(alvo);
    parada = diaIso(alvo);
    desenhar(+mes === +antigo ? 0 : mes > antigo ? 1 : -1);
    grade.querySelector(`[data-data="${parada}"]`).focus();
  };
  return {
    get valor() { return escolhida; },
    /** `iso` nulo: sem data escolhida; o mês à mostra é o dela ou o de hoje (nunca um mês que já passou). */
    definir(iso) {
      escolhida = iso;
      const h = hoje(), base = iso ? dataDe(iso) : h;
      mes = primeiroDe(base < h ? h : base);
      parada = iso && !(dataDe(iso) < h) ? iso : null;
      desenhar();
    },
  };
}

const modalAgenda = $("#agendamento"), formAgenda = $("#agendamento form");
const rodas = {
  hora: criarRoda(modalAgenda.querySelector('[data-roda="hora"]'), 24, () => modalAgenda.querySelector('[data-roda="minuto"]').focus()),
  minuto: criarRoda(modalAgenda.querySelector('[data-roda="minuto"]'), 60),
};
const calendario = criarCalendario(modalAgenda.querySelector(".calendario"));
const caixaDosDias = modalAgenda.querySelector(".dias-semana"), caixaDoCalendario = modalAgenda.querySelector(".calendario");
let alvoDaAgenda = null; // nome da gravação ou do fluxo escolhido

async function mostrarModo() {
  const sai = formAgenda.modo.value === "data" ? caixaDosDias : caixaDoCalendario;
  if (!sai.hidden) {
    await sai.animate({ opacity: [1, 0], transform: ["none", "scale(.96)"] }, { duration: ms(200), easing: "ease-in-out" }).finished;
  }
  const data = formAgenda.modo.value === "data"; // pode ter mudado de novo durante a saída
  caixaDosDias.hidden = data;
  caixaDoCalendario.hidden = !data;
}

function mostrarAlvos() {
  const tipo = formAgenda.tipo.value, lista = alvosDeAgenda[tipo];
  const caixa = modalAgenda.querySelector(".alvos"), vazio = modalAgenda.querySelector(".sem-alvos");
  caixa.replaceChildren(...lista.map(({ nome, icone }) => {
    const opcao = document.createElement("button");
    opcao.type = "button";
    opcao.className = "opcao";
    opcao.innerHTML = '<span class="icone" aria-hidden="true"></span><span class="texto"></span>';
    opcao.querySelector(".icone").textContent = icone || (tipo === "fluxo" ? "account_tree" : "ads_click");
    opcao.querySelector(".texto").textContent = nome;
    opcao.setAttribute("aria-pressed", nome.toLowerCase() === alvoDaAgenda?.toLowerCase());
    opcao.onclick = () => {
      alvoDaAgenda = nome;
      for (const outra of caixa.children) outra.setAttribute("aria-pressed", outra === opcao);
    };
    return opcao;
  }));
  caixa.hidden = !lista.length;
  vazio.hidden = lista.length > 0;
  vazio.textContent = tipo === "fluxo" ? "Nenhum fluxo salvo ainda. Crie o primeiro na aba Fluxos." : "Nenhuma gravação salva ainda. Grave a primeira na aba Gravações.";
}

for (const radio of formAgenda.modo) radio.onchange = mostrarModo;

function mostrarMedida() {
  const tempo = formAgenda.medida.value === "tempo";
  modalAgenda.querySelector(".tempo-agenda").hidden = !tempo;
  modalAgenda.querySelector(".quantidade").hidden = tempo;
}
for (const radio of formAgenda.medida) radio.onchange = mostrarMedida;
for (const radio of formAgenda.tipo) radio.onchange = mostrarAlvos;

async function abrirAgendamento(a = null) {
  await carregarAlvos();
  const sugerida = new Date(Date.now() + 60 * 60 * 1000); // a próxima hora cheia, que pode ser amanhã
  const [h, m] = a ? a.hora.split(":").map(Number) : [sugerida.getHours(), 0];
  modalAgenda.dataset.id = a?.id ?? "";
  $("#titulo-agendamento").textContent = a ? "Editar agendamento" : "Novo agendamento";
  modalAgenda.querySelector(".caixa").textContent = a ? "alarm" : "alarm_add";
  rodas.hora.definir(h);
  rodas.minuto.definir(m);
  formAgenda.modo.value = a?.data ? "data" : "dias";
  for (const dia of formAgenda.dia) dia.checked = a ? Boolean(a.dias?.includes(Number(dia.value))) : Number(dia.value) === semana(sugerida);
  caixaDosDias.hidden = Boolean(a?.data);
  caixaDoCalendario.hidden = !a?.data;
  calendario.definir(a?.data ?? null);
  formAgenda.tipo.value = a?.tipo ?? "gravacao";
  alvoDaAgenda = a?.nome ?? null;
  mostrarAlvos();
  formAgenda.repeticoes.value = a?.repeticoes ?? 1;
  formAgenda.medida.value = a?.tempo ? "tempo" : "quantidade";
  mostrarTempo(formAgenda, a?.tempo ?? 60);
  mostrarMedida();
  formAgenda.antecedencia.value = a?.antecedencia ?? 5;
  modalAgenda.querySelector(".excluir-agendamento").hidden = !a;
  modalAgenda.querySelector(".corpo").scrollTop = 0;
  const resultado = await abrir(modalAgenda);
  if (resultado === "excluir") return excluir(a.id, "agendamento"); // o que foi mudado na janela fica de fora
  if (resultado !== "ok") return;
  const antes = posicoes(listaAgenda), conhecidos = new Set(agendas.map((x) => x.id));
  await carregarAgendamentos(antes);
  const id = a?.id ?? agendas.find((x) => !conhecidos.has(x.id))?.id; // o cartão salvo ou o novo
  listaAgenda.querySelector(`[data-id="${id}"] .abrir`)?.focus({ preventScroll: true });
}

formAgenda.onsubmit = async (evento) => {
  evento.preventDefault();
  const data = formAgenda.modo.value === "data";
  if (data && !calendario.valor) return recusar(modalAgenda, "Escolha a data no calendário.");
  const numero = (campo) => (campo.value === "" ? null : Number(campo.value)); // vazio: o App diz o limite
  const tempo = formAgenda.medida.value === "tempo";
  const motivo = await api().salvar_agendamento({
    hora: `${dois(rodas.hora.valor)}:${dois(rodas.minuto.valor)}`,
    dias: data ? null : [...formAgenda.dia].filter((dia) => dia.checked).map((dia) => Number(dia.value)),
    data: data ? calendario.valor : null,
    tipo: formAgenda.tipo.value,
    nome: alvoDaAgenda ?? "",
    repeticoes: tempo ? null : numero(formAgenda.repeticoes),
    tempo: tempo ? tempoDe(formAgenda) : null,
    antecedencia: numero(formAgenda.antecedencia),
    ligado: true, // como no despertador do celular: salvar liga
  }, modalAgenda.dataset.id || null);
  if (motivo) recusar(modalAgenda, motivo);
  else modalAgenda.close("ok");
};
modalAgenda.querySelector(".excluir-agendamento").onclick = () => modalAgenda.close("excluir");
$("#novo-agendamento").onclick = () => abrirAgendamento();
