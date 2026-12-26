/* o painel do bloco do fluxo de dentro: as variáveis editáveis dele e o valor próprio de cada uma (só o que mudou vai no bloco) */
const ROTULO_DO_CAMPO = { valor: "Valor", inicial: "Valor inicial", passo: "Passo", limite: "Limite (opcional)", minimo: "Mínimo", maximo: "Máximo", itens: "Itens" };
let vezDosValores = 0; // a resposta do App que chega depois de outro bloco ser aberto é descartada

async function mostrarValoresProprios(b) {
  const vez = ++vezDosValores, raiz = $("#valores-proprios");
  const [editaveis, lacos, imagens] = await Promise.all([api().variaveis_editaveis(b.nome), api().lacos_editaveis(b.nome), api().condicoes_editaveis(b.nome)]);
  if (vez !== vezDosValores) return;
  for (const [campo, lista] of [["valores", editaveis], ["lacos", lacos], ["imagens", imagens]]) {
    const nomes = new Set(lista.map((v) => v.nome.toLowerCase()));
    const sobraram = Object.keys(b[campo] ?? {}).filter((n) => !nomes.has(n.toLowerCase()));
    if (!sobraram.length) continue; // de editável que sumiu ou deixou de ser editável: o salvar os recusaria para sempre
    for (const n of sobraram) delete b[campo][n];
    if (!Object.keys(b[campo]).length) delete b[campo];
    atualizarCartao(cartaoDe(b.id), b);
  }
  if (!editaveis.length && !lacos.length && !imagens.length) {
    raiz.replaceChildren(Object.assign(document.createElement("p"), { className: "dica", textContent: "Esse fluxo não tem nada editável." }));
    return;
  }
  const antes = editaveis.length + lacos.length;
  raiz.replaceChildren(...editaveis.map((v, i) => secaoDoValorProprio(b, v, i)), ...lacos.map((l, i) => secaoDoLacoProprio(b, l, editaveis.length + i)),
    ...imagens.map((c, i) => secaoDaCondicaoPropria(b, c, antes + i)));
}

/** A condição editável do fluxo de dentro: o valor próprio é outra área, marcada na resolução do fluxo de dentro, com o print dela (ADR 0008). */
function secaoDaCondicaoPropria(b, c, indice) {
  const id = b.id, secao = document.createElement("section");
  secao.className = "valor-proprio";
  secao.innerHTML = `<span class="titulo-valor"></span><span class="resumo-valor"></span>
    <img class="miniatura-referencia" alt="Imagem de referência do fluxo" hidden>
    <div class="campo-ciclos">
      <label class="chip"><input type="radio" name="uso-${indice}" value="fluxo">Usar o do fluxo</label>
      <label class="chip"><input type="radio" name="uso-${indice}" value="proprio">Valor próprio</label>
    </div>
    <div class="campo-valor ponto-da-cor"><output class="campo ponto-clique ponto-cor"></output>
      <img class="miniatura-referencia propria" alt="Imagem de referência própria" hidden>
      <button type="button" class="botao escolher-teclas"><span class="icone" aria-hidden="true">crop</span><span class="rotulo-marcar"></span></button></div>`;
  secao.querySelector(".titulo-valor").textContent = c.nome;
  secao.querySelector(".resumo-valor").textContent = `Imagem · ${c.modo === "existe" ? "Existe na área" : "A área é igual"} em ${c.x}, ${c.y}`;
  const doFluxo = secao.querySelector(".miniatura-referencia");
  if (c.miniatura) Object.assign(doFluxo, { src: c.miniatura, hidden: false });
  const area = secao.querySelector(".campo-valor"), propria = secao.querySelector(".propria");
  const mostrar = () => {
    const p = bloco(id)?.imagens?.[c.nome];
    secao.querySelector(".ponto-cor").textContent = p ? `X ${p.x} · Y ${p.y} · ${p.largura}×${p.altura}` : "Nenhuma área marcada";
    secao.querySelector(".rotulo-marcar").textContent = p ? "Tirar outro print" : "Marcar a área e tirar o print";
    propria.hidden = true;
    if (p) api().imagem_da_referencia(p.referencia).then((url) => { if (url) Object.assign(propria, { src: url, hidden: false }); });
  };
  const guardar = (valor) => {
    const b = bloco(id);
    if (!b) return;
    const imagens = { ...b.imagens };
    if (valor) imagens[c.nome] = valor; else delete imagens[c.nome];
    if (Object.keys(imagens).length) b.imagens = imagens; else delete b.imagens;
    atualizarCartao(cartaoDe(b.id), b);
    mostrar();
  };
  const marcar = (valor) => { secao.querySelector(`[value=${valor}]`).checked = true; area.hidden = valor === "fluxo"; };
  marcar(b.imagens?.[c.nome] ? "proprio" : "fluxo");
  mostrar();
  for (const r of secao.querySelectorAll("[type=radio]")) r.onchange = () => { marcar(r.value); if (r.value === "fluxo") guardar(null); };
  secao.querySelector(".escolher-teclas").onclick = () => marcarNaTela(false, (marcado) => {
    if (!marcado.area) return avisar("Arraste para marcar uma área.", true);
    const [x, y, largura, altura] = marcado.area;
    guardar({ x, y, largura, altura, referencia: marcado.referencia });
  }, true, c.resolucao);
  return secao;
}

/** O laço editável do fluxo de dentro: só o número muda (vezes, ou voltas ou segundos do limite), nunca o tipo do limite. */
function secaoDoLacoProprio(b, l, indice) {
  const id = b.id, campo = l.tipo === "repetir" ? "vezes" : Object.keys(l.limite)[0];
  const doFluxo = l.tipo === "repetir" ? l.vezes : l.limite[campo], proprio = b.lacos?.[l.nome]?.[campo];
  const { rotulo, max: maximo } = LIMITES[campo];
  const secao = document.createElement("section");
  secao.className = "valor-proprio";
  secao.innerHTML = `<span class="titulo-valor"></span><span class="resumo-valor"></span>
    <div class="campo-ciclos">
      <label class="chip"><input type="radio" name="uso-${indice}" value="fluxo">Usar o do fluxo</label>
      <label class="chip"><input type="radio" name="uso-${indice}" value="proprio">Valor próprio</label>
    </div>
    <div class="campo-valor"><label class="rotulo-campo"></label></div>`;
  secao.querySelector(".titulo-valor").textContent = l.nome;
  secao.querySelector(".resumo-valor").textContent = `Laço · ${l.tipo === "repetir" ? RESUMOS.repetir(l) : `limite de ${doFluxo} ${unidadeDe(doFluxo, campo)}`}`;
  const area = secao.querySelector(".campo-valor");
  const entrada = Object.assign(document.createElement("input"), { type: "number", className: "campo", min: 1, max: maximo, step: 1, inputMode: "numeric", value: proprio ?? doFluxo });
  area.querySelector("label").append(rotulo, entrada);
  const guardar = (valor) => {
    const b = bloco(id);
    if (!b) return;
    const lacos = { ...b.lacos };
    if (valor === null || valor === doFluxo) delete lacos[l.nome]; // só o número alterado vai no bloco
    else lacos[l.nome] = { [campo]: valor };
    if (Object.keys(lacos).length) b.lacos = lacos; else delete b.lacos;
    atualizarCartao(cartaoDe(b.id), b);
  };
  const ler = () => { const t = entrada.value.trim(); return t === "" || isNaN(t) ? t : Number(t); }; // o que não é número segue, para o App recusar com o motivo
  const marcar = (valor) => { secao.querySelector(`[value=${valor}]`).checked = true; area.hidden = valor === "fluxo"; };
  marcar(proprio === undefined ? "fluxo" : "proprio");
  entrada.oninput = () => guardar(ler());
  for (const r of secao.querySelectorAll("[type=radio]")) r.onchange = () => { marcar(r.value); guardar(r.value === "fluxo" ? null : ler()); };
  return secao;
}

function secaoDoValorProprio(b, v, indice) {
  const id = b.id;
  const proprio = b.valores?.[v.nome], campos = v.regra === "lista" ? ["itens"] : CAMPOS_DA_REGRA[v.regra];
  const secao = document.createElement("section");
  secao.className = "valor-proprio";
  secao.innerHTML = `<span class="titulo-valor"></span><span class="resumo-valor"></span>
    <div class="campo-ciclos">
      <label class="chip"><input type="radio" name="uso-${indice}" value="fluxo">Usar o do fluxo</label>
      <label class="chip"><input type="radio" name="uso-${indice}" value="proprio">Valor próprio</label>
    </div>
    <div class="campo-valor"></div>`;
  secao.querySelector(".titulo-valor").textContent = v.nome;
  secao.querySelector(".resumo-valor").textContent = `${v.tipo} · ${RESUMO_DA_REGRA[v.regra](v)}`;
  const area = secao.querySelector(".campo-valor"), entradas = {};
  const unidade = v.tipo === "date" ? " (dias)" : v.tipo === "time" ? ` (${v.unidade})` : "";
  for (const campo of campos) {
    const rotulo = document.createElement("label");
    rotulo.className = "rotulo-campo";
    const entrada = document.createElement(campo === "itens" ? "textarea" : "input");
    entrada.className = "campo";
    entrada.autocomplete = "off";
    entrada.spellcheck = false;
    if (campo === "itens") entrada.rows = 5;
    const atual = proprio && campo in proprio ? proprio[campo] : v[campo];
    entrada.value = campo === "itens" ? atual.map(mostrarValor).join("\n") : mostrarValor(atual ?? "");
    entrada.oninput = atualizar;
    entradas[campo] = entrada;
    rotulo.append(`${ROTULO_DO_CAMPO[campo]}${campo === "passo" ? unidade : ""}`, entrada);
    area.append(rotulo);
  }
  const marcar = (valor) => { secao.querySelector(`[value=${valor}]`).checked = true; area.hidden = valor === "fluxo"; };
  marcar(proprio ? "proprio" : "fluxo");
  const guardar = (campos_alterados) => {
    const b = bloco(id); // o do editor de agora: renomear uma variável troca `estado.blocos`
    if (!b) return;
    const valores = { ...b.valores };
    if (campos_alterados && Object.keys(campos_alterados).length) valores[v.nome] = campos_alterados;
    else delete valores[v.nome];
    if (Object.keys(valores).length) b.valores = valores; else delete b.valores;
    atualizarCartao(cartaoDe(b.id), b);
  };
  function atualizar() {
    const mudados = {};
    for (const [campo, entrada] of Object.entries(entradas)) {
      const lido = campo === "itens" ? lerItens(v.tipo, entrada.value, v.formato ?? "numero") : lerTexto(entrada.value, campo, v.tipo, v.formato);
      if (JSON.stringify(lido) !== JSON.stringify(v[campo])) mudados[campo] = lido;
    }
    guardar(mudados);
  }
  for (const r of secao.querySelectorAll("[type=radio]")) r.onchange = () => { marcar(r.value); if (r.value === "fluxo") guardar(null); else atualizar(); };
  return secao;
}
