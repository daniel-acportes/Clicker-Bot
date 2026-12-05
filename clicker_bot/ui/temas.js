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
