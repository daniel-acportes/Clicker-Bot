/* temas */
const modalTemas = $("#temas"), formTemas = $("#temas form"), campoHex = formTemas.hex;
let temaSalvo = TEMA_PADRAO; // o que o App guardou
let escolha = TEMA_PADRAO; // prévia do modal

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
