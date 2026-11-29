// Seção "Análise semântica": tabela de símbolos e diagnósticos didáticos.
// Só usa a API do DOM (textContent), nunca innerHTML: o código do aluno e as
// mensagens do servidor são sempre tratados como texto.

function criar(doc, tag, classe, texto) {
  const el = doc.createElement(tag);
  if (classe) el.className = classe;
  if (texto !== undefined && texto !== null) el.textContent = texto;
  return el;
}

/** Rótulo textual de cada gravidade: a diferença nunca depende só da cor. */
export const ROTULO_GRAVIDADE = {
  erro: { simbolo: "✖", texto: "Erro semântico" },
  aviso: { simbolo: "⚠", texto: "Aviso semântico" },
};

/** Divide a linha do código em [antes, trecho, depois] para marcar o problema. */
export function trechoDaLinha(codigo, d) {
  const linhas = codigo.replace(/\r\n|\r/g, "\n").split("\n");
  const texto = linhas[d.linha - 1] ?? "";
  const ini = Math.max(0, d.coluna - 1);
  const mesmaLinha = d.linha_fim === undefined || d.linha_fim === d.linha;
  const fim = mesmaLinha && d.coluna_fim ? Math.max(ini + 1, d.coluna_fim - 1) : ini + 1;
  return { texto, antes: texto.slice(0, ini), trecho: texto.slice(ini, fim) || " ", depois: texto.slice(fim) };
}

/** Localiza na árvore sintática já desenhada o item correspondente ao caminho. */
export function itemDaArvore(doc, caminho) {
  const raiz = doc.querySelector("#arvore-ast > li.no, #arvore-ast li.no");
  if (!raiz || !Array.isArray(caminho)) return null;
  let atual = raiz;
  for (const indice of caminho) {
    const grupo = Array.from(atual.children).find((c) => c.tagName === "UL");
    const filho = grupo ? grupo.children[indice] : null;
    if (!filho) return null;
    atual = filho;
  }
  return atual;
}

function levarAoNo(doc, caminho) {
  for (const marcado of doc.querySelectorAll(".no--referenciado")) {
    marcado.classList.remove("no--referenciado");
  }
  const item = itemDaArvore(doc, caminho);
  if (!item) return false;
  // Se algum ancestral estiver recolhido, abre para o nó aparecer.
  let pai = item.parentElement;
  while (pai) {
    if (pai.tagName === "UL" && pai.hidden) {
      pai.hidden = false;
      const botao = pai.parentElement?.querySelector(":scope > .no__linha .no__toggle");
      if (botao) {
        botao.textContent = "−";
        botao.setAttribute("aria-expanded", "true");
      }
    }
    pai = pai.parentElement;
  }
  const linha = item.querySelector(":scope > .no__linha");
  (linha ?? item).classList.add("no--referenciado");
  const rotulo = item.querySelector(":scope > .no__linha .no__rotulo");
  if (typeof item.scrollIntoView === "function") item.scrollIntoView({ block: "center" });
  rotulo?.focus?.();
  return true;
}

function botaoVerNaArvore(doc, no) {
  const b = criar(doc, "button", "botao-pequeno", "Ver este nó na árvore");
  b.type = "button";
  b.addEventListener("click", () => {
    if (!levarAoNo(doc, no.caminho)) {
      b.textContent = "Nó não encontrado na árvore";
      b.disabled = true;
    }
  });
  return b;
}

function itemDiagnostico(doc, d, codigo) {
  const rot = ROTULO_GRAVIDADE[d.gravidade] ?? ROTULO_GRAVIDADE.erro;
  const li = criar(doc, "li", `lista-erros__item lista-erros__item--semantico lista-erros__item--${d.gravidade}`);
  li.dataset.regra = d.regra;
  li.appendChild(criar(doc, "span", "posicao", `Linha ${d.linha}, coluna ${d.coluna}`));

  const corpo = criar(doc, "span", "lista-erros__msg");
  corpo.appendChild(criar(doc, "strong", null, `${rot.simbolo} ${rot.texto}: `));
  corpo.appendChild(doc.createTextNode(d.titulo));
  li.appendChild(corpo);
  li.appendChild(criar(doc, "p", "diag__mensagem", d.mensagem));

  const pre = criar(doc, "pre", "diag__codigo");
  pre.setAttribute("aria-label", `Trecho da linha ${d.linha} com o problema marcado`);
  const t = trechoDaLinha(codigo, d);
  pre.appendChild(criar(doc, "span", "diag__linha", `${d.linha} │ `));
  pre.appendChild(doc.createTextNode(t.antes));
  pre.appendChild(criar(doc, "mark", "trecho-no", t.trecho));
  pre.appendChild(doc.createTextNode(t.depois));
  li.appendChild(pre);

  const det = criar(doc, "dl", "detalhes-erro");
  const linha = (r, v) => {
    det.appendChild(criar(doc, "dt", null, r));
    det.appendChild(criar(doc, "dd", null, v));
  };
  linha("Regra violada", `${d.regra} — ${d.titulo}`);
  linha("Por quê", d.explicacao);
  if (d.sugestao) linha("Como corrigir", d.sugestao);
  if (d.no) linha("Nó da AST", d.no.tipo);
  li.appendChild(det);
  if (d.no) li.appendChild(botaoVerNaArvore(doc, d.no));
  return li;
}

function tabelaDeSimbolos(doc, simbolos) {
  const caixa = criar(doc, "div", "tabela-rolavel");
  const tab = criar(doc, "table", "tabela-tokens tabela-simbolos");
  tab.appendChild(criar(doc, "caption", "so-leitor", "Tabela de símbolos do programa"));
  const cab = criar(doc, "thead");
  const tr = criar(doc, "tr");
  for (const c of ["Nome", "Tipo", "Escopo", "Linha", "Coluna", "Inicializado", "Usado", ""]) {
    const th = criar(doc, "th", null, c);
    th.scope = "col";
    tr.appendChild(th);
  }
  cab.appendChild(tr);
  tab.appendChild(cab);
  const corpo = criar(doc, "tbody");
  for (const s of simbolos) {
    const r = criar(doc, "tr");
    r.dataset.nome = s.nome;
    const tipoTxt = s.tipos && s.tipos.length > 1 ? s.tipos.join(" ou ") : s.tipo;
    const celulas = [
      s.nome,
      tipoTxt,
      s.escopo,
      String(s.linha),
      String(s.coluna),
      s.inicializado ? (s.sempre_definida === false ? "às vezes" : "sim") : "não",
      s.usado ? "sim" : "não",
    ];
    celulas.forEach((c, i) => r.appendChild(criar(doc, "td", i >= 3 && i <= 4 ? "num" : null, c)));
    const ultima = criar(doc, "td");
    if (s.declaracao) ultima.appendChild(botaoVerNaArvore(doc, s.declaracao));
    r.appendChild(ultima);
    corpo.appendChild(r);
  }
  tab.appendChild(corpo);
  caixa.appendChild(tab);
  return caixa;
}

export function criarSecaoSemantica(doc, semantico, codigo) {
  const sec = criar(doc, "section", "bloco bloco--semantico");
  sec.id = "sec-semantico";
  sec.appendChild(criar(doc, "h3", "bloco__titulo", "Análise semântica"));

  if (semantico.executado === false) {
    sec.classList.add("bloco--aviso");
    sec.appendChild(criar(doc, "p", "resultado__titulo", "Análise semântica não executada"));
    sec.appendChild(
      criar(doc, "p", null,
        semantico.mensagem ?? "A análise semântica só roda quando não há erros léxicos nem sintáticos.")
    );
    sec.appendChild(
      criar(doc, "p", "dica",
        "Por quê: o significado só pode ser verificado numa árvore completa e confiável. " +
        "Corrigir os erros anteriores evita mensagens semânticas em cascata, que seriam apenas consequência deles.")
    );
    return sec;
  }

  const erros = Array.isArray(semantico.erros) ? semantico.erros : [];
  const avisos = Array.isArray(semantico.avisos) ? semantico.avisos : [];
  const simbolos = Array.isArray(semantico.tabelaSimbolos) ? semantico.tabelaSimbolos : [];

  sec.classList.add(erros.length ? "bloco--erro" : avisos.length ? "bloco--aviso" : "bloco--sucesso");
  sec.appendChild(criar(doc, "p", "resultado__titulo", semantico.mensagem ?? ""));

  sec.appendChild(criar(doc, "h4", "bloco__subtitulo", `Tabela de símbolos (${simbolos.length})`));
  if (simbolos.length) sec.appendChild(tabelaDeSimbolos(doc, simbolos));
  else sec.appendChild(criar(doc, "p", "dica", "Nenhuma variável foi definida neste programa."));

  const todos = [...erros, ...avisos].sort((a, b) => a.linha - b.linha || a.coluna - b.coluna);
  if (todos.length) {
    sec.appendChild(
      criar(doc, "h4", "bloco__subtitulo",
        `Diagnósticos (${erros.length} ${erros.length === 1 ? "erro" : "erros"}, ` +
        `${avisos.length} ${avisos.length === 1 ? "aviso" : "avisos"})`)
    );
    const ul = criar(doc, "ul", "lista-erros");
    for (const d of todos) ul.appendChild(itemDiagnostico(doc, d, codigo));
    sec.appendChild(ul);
  }
  return sec;
}

/** Insere a seção semântica depois da sintática e antes da contagem. */
export function renderizarSemantico(doc, raiz, dados, codigo) {
  if (!dados || typeof dados.semantico !== "object" || dados.semantico === null) return null;
  const sec = criarSecaoSemantica(doc, dados.semantico, codigo);
  const referencia = raiz.querySelector("#sec-contagem");
  if (referencia) raiz.insertBefore(sec, referencia);
  else raiz.appendChild(sec);
  return sec;
}
