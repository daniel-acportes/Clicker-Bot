/* o Transcrever: o destino, o prazo e o aviso de quando o transcritor ainda não foi baixado */
const destinoTranscricao = $("#destino-transcrever"), prazoTranscricao = $("#prazo-transcrever"), modalSemTranscritor = $("#sem-transcritor");

function mostrarTranscrever(b) {
  const nomes = estado.variaveis.filter((v) => v.regra === "fixo" && v.tipo === "string").map((v) => v.nome);
  if (b.variavel && !nomes.includes(b.variavel)) nomes.push(b.variavel); // o App recusa ao salvar, dizendo por quê
  destinoTranscricao.replaceChildren(new Option("Escolha a variável", ""), ...nomes.map((n) => new Option(n, n)));
  destinoTranscricao.value = b.variavel ?? "";
  prazoTranscricao.value = b.prazo / 60;
}
destinoTranscricao.onchange = () => ajustar({ variavel: destinoTranscricao.value || null });
prazoTranscricao.oninput = () => {
  const n = Math.round(Number(prazoTranscricao.value));
  if (dentro(prazoTranscricao, n)) ajustar({ prazo: n * 60 });
};
prazoTranscricao.onblur = () => {
  const b = bloco(selecionado);
  if (b?.tipo === "transcrever") prazoTranscricao.value = b.prazo / 60;
};

/** O bloco já entrou no fluxo: falta só o transcritor, que se baixa na outra janela com o editor aberto. */
async function avisarSemTranscritor() {
  if ((await api().inteligencia_artificial()).estado === "pronto") return;
  if (await abrir(modalSemTranscritor) === "ok") api().abrir_inteligencia_artificial();
}
modalSemTranscritor.querySelector("form").onsubmit = (evento) => { evento.preventDefault(); modalSemTranscritor.close("ok"); };
