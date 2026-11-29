// Interface da análise semântica (jsdom + respostas reais do backend).
import test from "node:test";
import assert from "node:assert/strict";
import { iniciar } from "../js/app.js";
import { trechoDaLinha, itemDaArvore } from "../js/semantico.js";
import { FIXTURES, criarDom, fetchFalso, respostaFalsa, textoDe } from "./ajudantes.js";

async function analisar(nome) {
  const dom = criarDom();
  const doc = dom.window.document;
  const f = fetchFalso(() => respostaFalsa(200, FIXTURES[nome].resposta));
  const api = iniciar(doc, { fetchFn: f });
  doc.getElementById("codigo").value = FIXTURES[nome].codigo;
  await api.aoAnalisar();
  return { doc, dom };
}

test("programa correto: tabela de símbolos e nenhuma mensagem de erro", async () => {
  const { doc } = await analisar("semantico_valido");
  const sec = doc.getElementById("sec-semantico");
  assert.match(textoDe(sec), /concluída sem erros/);
  const linhas = sec.querySelectorAll("tbody tr");
  assert.equal(linhas.length, 4);
  assert.equal(sec.querySelector('tr[data-nome="acima"] td:nth-child(2)').textContent, "logico");
  assert.equal(sec.querySelectorAll(".lista-erros__item").length, 0);
});

test("a seção semântica vem depois da sintática e antes da contagem", async () => {
  const { doc } = await analisar("semantico_valido");
  const ids = [...doc.querySelectorAll("#resultado-conteudo > *")].map((e) => e.id || e.className);
  assert.ok(ids.indexOf("sec-sintatico") < ids.indexOf("sec-semantico"));
  assert.ok(ids.indexOf("sec-semantico") < ids.indexOf("sec-contagem"));
});

test("erros semânticos trazem posição, regra, explicação e sugestão", async () => {
  const { doc } = await analisar("semantico_erros");
  const itens = doc.querySelectorAll("#sec-semantico .lista-erros__item");
  assert.equal(itens.length, 3);
  const primeiro = itens[0];
  assert.match(textoDe(primeiro), /Linha 2, coluna 5/);
  assert.match(textoDe(primeiro), /Erro semântico/);
  assert.match(textoDe(primeiro), /IDENTIFICADOR_NAO_DEFINIDO/);
  assert.match(textoDe(primeiro), /contador/);
  assert.match(textoDe(primeiro), /Como corrigir/);
});

test("o trecho do código é marcado com <mark> no lugar certo", async () => {
  const { doc } = await analisar("semantico_erros");
  const marca = doc.querySelector("#sec-semantico .lista-erros__item mark");
  assert.equal(marca.textContent, "contadro");
});

test("aviso se distingue do erro por texto e símbolo, não só por cor", async () => {
  const { doc } = await analisar("semantico_aviso");
  const item = doc.querySelector("#sec-semantico .lista-erros__item");
  assert.match(textoDe(item), /Aviso semântico/);
  assert.ok(item.classList.contains("lista-erros__item--aviso"));
  assert.match(textoDe(item), /⚠/);
});

test("os três tipos de erro têm rótulos distintos no texto", async () => {
  const sem = await analisar("semantico_erros");
  const lex = await analisar("erros");
  const sin = await analisar("sintatico_erro");
  assert.match(textoDe(sem.doc.getElementById("sec-semantico")), /Erro semântico/);
  assert.match(textoDe(sin.doc.getElementById("sec-sintatico")), /Erro sintático/);
  assert.match(textoDe(lex.doc.getElementById("resultado-conteudo")), /léxic/i);
});

test("erro léxico ou sintático: semântica não executada, com explicação", async () => {
  for (const nome of ["erros", "sintatico_erro"]) {
    const { doc } = await analisar(nome);
    const sec = doc.getElementById("sec-semantico");
    assert.match(textoDe(sec), /não executada/);
    assert.equal(sec.querySelectorAll(".lista-erros__item").length, 0);
    assert.equal(sec.querySelector("table"), null);
  }
});

test("'Ver este nó na árvore' destaca o nó correspondente na AST", async () => {
  const { doc } = await analisar("semantico_erros");
  const botao = doc.querySelector("#sec-semantico .lista-erros__item .botao-pequeno");
  botao.click();
  const marcado = doc.querySelectorAll(".no--referenciado");
  assert.equal(marcado.length, 1);
  assert.match(textoDe(marcado[0]), /Identificador contadro/);
});

test("itemDaArvore devolve null para caminho inexistente", async () => {
  const { doc } = await analisar("semantico_valido");
  assert.equal(itemDaArvore(doc, [99, 99]), null);
});

test("trechoDaLinha separa antes, trecho e depois", () => {
  const t = trechoDaLinha("x = y + 1\n", { linha: 1, coluna: 5, linha_fim: 1, coluna_fim: 6 });
  assert.deepEqual([t.antes, t.trecho, t.depois], ["x = ", "y", " + 1"]);
});

test("texto do código nunca é interpretado como HTML", async () => {
  const dom = criarDom();
  const doc = dom.window.document;
  const resp = structuredClone(FIXTURES.semantico_erros.resposta);
  resp.semantico.erros[0].mensagem = "<img src=x onerror=alert(1)>";
  const f = fetchFalso(() => respostaFalsa(200, resp));
  const api = iniciar(doc, { fetchFn: f });
  doc.getElementById("codigo").value = FIXTURES.semantico_erros.codigo;
  await api.aoAnalisar();
  assert.equal(doc.querySelector("#sec-semantico img"), null);
});
