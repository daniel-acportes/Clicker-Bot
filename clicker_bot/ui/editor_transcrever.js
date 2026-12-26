/* o Transcrever: o que ler (a tela, uma área ou um print temporário), o destino, o prazo e o aviso de quando o transcritor ainda não foi baixado */
const destinoTranscricao = $("#destino-transcrever"), prazoTranscricao = $("#prazo-transcrever"), modalSemTranscritor = $("#sem-transcritor");

function mostrarTranscrever(b) {
  const nomes = estado.variaveis.filter((v) => v.regra === "fixo" && v.tipo === "string").map((v) => v.nome);
  if (b.variavel && !nomes.includes(b.variavel)) nomes.push(b.variavel); // o App recusa ao salvar, dizendo por quê
  destinoTranscricao.replaceChildren(new Option("Escolha a variável", ""), ...nomes.map((n) => new Option(n, n)));
  destinoTranscricao.value = b.variavel ?? "";
  prazoTranscricao.value = b.prazo / 60;
  for (const r of painel.querySelectorAll("[name=onde-transcrever]")) r.checked = r.value === b.onde;
  const doPrint = b.onde === "print", comArea = b.x !== undefined;
  $("#print-transcrever").hidden = !doPrint;
  $("#area-de-leitura").hidden = !comArea;
  $("#parte-do-print").checked = doPrint && comArea;
  $("#area-transcrever").textContent = comArea && b.x !== null ? `X ${b.x} · Y ${b.y} · ${b.largura}×${b.altura}` : "Nenhuma área marcada";
  const prints = [...new Set(percorrer().filter((o) => o.tipo === "print" && o.temporario).map((o) => o.temporario))];
  if (b.temporario && !prints.includes(b.temporario)) prints.push(b.temporario); // o App recusa ao salvar
  $("#temporario-transcrever").replaceChildren(new Option("Escolha o print", ""), ...prints.map((n) => new Option(n, n)));
  $("#temporario-transcrever").value = b.temporario ?? "";
}

/** Põe no bloco uma área ainda por marcar, ou a tira dele. */
function trocarAreaDaLeitura(b, com) {
  if (com) Object.assign(b, { x: null, y: null, largura: null, altura: null });
  else delete b.x, delete b.y, delete b.largura, delete b.altura;
}
for (const r of painel.querySelectorAll("[name=onde-transcrever]")) r.onchange = () => {
  const b = bloco(selecionado);
  if (b?.tipo !== "transcrever" || b.onde === r.value) return;
  delete b.temporario;
  trocarAreaDaLeitura(b, r.value === "area");
  ajustar({ onde: r.value, ...(r.value === "print" ? { temporario: null } : {}) });
  mostrarTranscrever(b);
};
$("#temporario-transcrever").onchange = () => ajustar({ temporario: $("#temporario-transcrever").value || null });
$("#parte-do-print").onchange = () => {
  const b = bloco(selecionado);
  if (b?.onde !== "print") return;
  trocarAreaDaLeitura(b, $("#parte-do-print").checked);
  ajustar({});
  mostrarTranscrever(b);
};
$("#marcar-area-transcrever").onclick = () => marcarNaTela(false, (marcado) => {
  const alvo = bloco(selecionado);
  if (alvo?.tipo !== "transcrever" || alvo.x === undefined) return;
  if (!marcado.area) return avisar("Arraste para marcar uma área.", true);
  [alvo.x, alvo.y, alvo.largura, alvo.altura] = marcado.area;
  atualizarCartao(cartaoDe(alvo.id), alvo);
  mostrarTranscrever(alvo);
});
destinoTranscricao.onchange = () => ajustar({ variavel: destinoTranscricao.value || null });
prazoTranscricao.oninput = () => {
  const n = Math.round(Number(prazoTranscricao.value));
  if (dentro(prazoTranscricao, n)) ajustar({ prazo: n * 60 });
};
prazoTranscricao.onblur = () => {
  const b = bloco(selecionado);
  if (b?.tipo === "transcrever") prazoTranscricao.value = b.prazo / 60;
};

/** Falta baixar o modelo do bloco (do `tipo` "transcrever" ou "ai")? Se falta, avisa e oferece o download, que é na outra janela, com o editor aberto.
 * `paraTestar`: quem precisa dele é o teste do bloco AI, e não o bloco que acabou de entrar no fluxo. */
/** `para`: o que o usuário ia fazer ("testar" ou "sugerir"); sem ele, acabou de pôr o bloco no fluxo. */
async function avisarSemModelo(tipo, para = "") {
  const { transcritor, modelos } = await api().inteligencia_artificial(), ai = tipo === "ai";
  if ((ai ? modelos : [transcritor]).some((m) => m.estado === "pronto")) return false;
  modalSemTranscritor.querySelector("h2").textContent = ai ? "Falta um modelo" : "Falta o transcritor";
  modalSemTranscritor.querySelector("p").textContent = para
    ? `Para ${para}${ai ? "" : " com uma área da tela"}, baixe antes ${ai ? "um modelo" : "o transcritor, que lê o que está nela"}. O download fica na janela principal, e este editor continua aberto.`
    : ai
    ? "O bloco já está no fluxo, mas ele só roda depois de escolher e baixar um modelo. O download fica na janela principal, e este editor continua aberto."
    : "A ação já está no fluxo, mas ele só roda depois de baixar o transcritor. O download fica na janela principal, e este editor continua aberto.";
  if (await abrir(modalSemTranscritor) === "ok") api().abrir_inteligencia_artificial();
  return true;
}
modalSemTranscritor.querySelector("form").onsubmit = (evento) => { evento.preventDefault(); modalSemTranscritor.close("ok"); };
