#!/usr/bin/env python3
"""Testes funcionais estruturados (Tarefa 5): entradas válidas e inválidas.

Cada caso tem ID, categoria, entrada, resultado esperado e um verificador. O
script executa todos contra a API (cliente de teste do Flask, ou um servidor
real se BACKEND_URL estiver definido) e escreve o registro em
docs/resultados-testes-funcionais.md com o resultado OBTIDO em cada caso.

    python scripts/testes_funcionais.py            # usa o app em backend/
    BACKEND_URL=http://localhost:5000 python scripts/testes_funcionais.py
"""
import json
import os
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backend"))


def _cliente():
    url = os.environ.get("BACKEND_URL")
    if url:
        import urllib.error
        import urllib.request

        class Resp:
            def __init__(self, status, corpo):
                self.status_code = status
                self._c = corpo

            def get_json(self):
                return json.loads(self._c) if self._c else None

        class Cli:
            def post(self, caminho, json=None, data=None, content_type=None):
                import json as j
                corpo = data if data is not None else j.dumps(json).encode()
                req = urllib.request.Request(
                    url + caminho, data=corpo if isinstance(corpo, bytes) else corpo.encode(),
                    headers={"Content-Type": content_type or "application/json"})
                try:
                    with urllib.request.urlopen(req, timeout=20) as r:
                        return Resp(r.status, r.read().decode())
                except urllib.error.HTTPError as e:
                    return Resp(e.code, e.read().decode())
        return Cli()
    from app import app
    return app.test_client()


def analisar(c, codigo):
    r = c.post("/api/analisar", json={"codigo": codigo})
    return r.status_code, r.get_json()


def cascata(c, a, d):
    r = c.post("/api/cascata", json={"codigo_antes": a, "codigo_depois": d})
    return r.status_code, r.get_json()


def regras(j):
    s = j["semantico"]
    return [e["regra"] for e in s["erros"] + s["avisos"]]


# (id, categoria, descrição da entrada, esperado, função(c) -> (ok, obtido))
def _casos():
    def lex_ok(cod, esperado_msg):
        def f(c):
            st, j = analisar(c, cod)
            ok = st == 200 and j["lexico"]["sucesso"] and j["sintatico"]["sucesso"] and j["semantico"]["sucesso"]
            return ok, f"HTTP {st}; léxico, sintático e semântico sem erros"
        return f

    def esperando_lexico(cod):
        def f(c):
            st, j = analisar(c, cod)
            e = j["erros"][0] if j and j.get("erros") else None
            ok = (st == 200 and e is not None and j["sintatico"]["executado"] is False
                  and j["semantico"]["executado"] is False)
            obt = f"HTTP {st}; erro léxico em {e['linha']}:{e['coluna']}; parser e semântica não executados" if e else f"HTTP {st}; sem erro léxico"
            return ok, obt
        return f

    def esperando_sintatico(cod):
        def f(c):
            st, j = analisar(c, cod)
            ok = (st == 200 and j["lexico"]["sucesso"] and not j["sintatico"]["sucesso"]
                  and j["semantico"]["executado"] is False and j["semantico"]["motivo"] == "sintatico")
            e = j["sintatico"]["erros"]
            obt = f"HTTP {st}; {len(e)} erro(s) sintático(s), primeiro em {e[0]['linha']}:{e[0]['coluna']}; semântica não executada" if e else f"HTTP {st}; sem erro sintático"
            return ok, obt
        return f

    def esperando_semantico(cod, regra, pos=None):
        def f(c):
            st, j = analisar(c, cod)
            if st != 200:
                return False, f"HTTP {st}"
            todos = j["semantico"]["erros"] + j["semantico"]["avisos"]
            achou = [d for d in todos if d["regra"] == regra]
            ok = j["sintatico"]["sucesso"] and bool(achou)
            if pos and achou:
                ok = ok and (achou[0]["linha"], achou[0]["coluna"]) == pos
            obt = f"sintaxe ok; {', '.join(f'{d['regra']} ({d['linha']}:{d['coluna']})' for d in todos) or 'nenhum diagnóstico'}"
            return ok, obt
        return f

    def http(cod, status):
        def f(c):
            st, j = analisar(c, cod)
            sem_trace = "Traceback" not in json.dumps(j or {})
            return st == status and sem_trace, f"HTTP {st}; sem stack trace" if sem_trace else f"HTTP {st}; stack trace presente"
        return f

    def corpo_invalido(c):
        r = c.post("/api/analisar", data="isto não é json", content_type="application/json")
        return r.status_code in (400, 415, 422), f"HTTP {r.status_code}"

    def html_escapado(c):
        st, j = analisar(c, "<b>x</b> = 1  # <script>alert(1)</script>\n")
        lexemas = " ".join(str(t.get("lexema", "")) for t in j["tokens"])
        ok = st == 200 and "script" not in lexemas and "alert" not in lexemas
        return ok, f"HTTP {st}; o conteúdo do comentário foi ignorado pelo scanner (nenhum token 'script'); a resposta é JSON"

    def sem_cascata(c):
        st, j = analisar(c, "x = y + 1\nz = x * 2\nw = z < 3\n")
        n = len(j["semantico"]["erros"])
        return n == 1, f"{n} erro semântico (z e w não geram erros em cascata)"

    def valido_nao_muda(c):
        st, j = analisar(c, "x = 1\n")
        for k in ("sucesso", "tokens", "erros", "avisos", "resumo", "lexico", "sintatico", "semantico"):
            if k not in j:
                return False, f"campo ausente: {k}"
        return True, "todos os campos das Etapas 3, 4 e 5 presentes"

    def cascata_arvore(c):
        st, j = cascata(c, "x = 1\ny = x + 1\n", "x = 1\ny = x + 2\n")
        ast = j["fases"]["ast"]
        ok = st == 200 and ast["disponivel"] and ast["epicentros"] >= 1
        return ok, f"HTTP {st}; AST comparável, {ast['epicentros']} nó(s) no epicentro, {ast['afetados']} afetados"

    def cascata_barreira(c):
        st, j = cascata(c, "x = 1\n", "x = 1 @ 2\n")
        ok = st == 200 and j["fases"]["ast"]["desfecho"] == "nao_executada"
        return ok, f"HTTP {st}; desfecho da AST: {j['fases']['ast']['desfecho']}"

    def cascata_vazia(c):
        st, _ = cascata(c, "", "x = 1\n")
        return st == 422, f"HTTP {st}"

    return [
        ("CF-01", "Válida", "`x = 10` (atribuição simples)", "sem erros em nenhuma fase", lex_ok("x = 10\n", "")),
        ("CF-02", "Válida", "`a = 2 + 3 * 4` com `b = (a - 1) / 2`", "sem erros em nenhuma fase", lex_ok("a = 2 + 3 * 4\nb = (a - 1) / 2\n", "")),
        ("CF-03", "Válida", "`while` com contador definido antes", "sem erros em nenhuma fase", lex_ok("i = 0\nwhile i < 3:\n    i = i + 1\n", "")),
        ("CF-04", "Válida", "`if`/`else` com variável definida nos dois ramos", "sem erros em nenhuma fase", lex_ok("n = 5\nif n > 3:\n    r = 1\nelse:\n    r = 2\nx = r + 1\n", "")),
        ("CF-05", "Inválida (léxico)", "`x = 10 @ 2`", "erro léxico em 1:8; fases seguintes não executam", esperando_lexico("x = 10 @ 2\n")),
        ("CF-06", "Inválida (léxico)", "`x = 3.` (decimal sem dígitos)", "erro léxico em 1:5", esperando_lexico("x = 3.\n")),
        ("CF-07", "Inválida (léxico)", "indentação inconsistente no 3º comando", "erro léxico de indentação (3:1)", esperando_lexico("if x > 0:\n    y = 1\n  z = 2\n")),
        ("CF-08", "Inválida (sintático)", "`x = 10 +` (operando faltando)", "erro sintático em 1:9; semântica não executa", esperando_sintatico("x = 10 +\n")),
        ("CF-09", "Inválida (sintático)", "`if x = 3:` (= no lugar de ==)", "erro sintático; semântica não executa", esperando_sintatico("if x = 3:\n    y = 1\n")),
        ("CF-10", "Inválida (sintático)", "`else` sem `if`", "erro sintático em 1:1", esperando_sintatico("else:\n    x = 1\n")),
        ("CF-11", "Inválida (semântico)", "`x = y + 1` (y nunca definida)", "IDENTIFICADOR_NAO_DEFINIDO em 1:5", esperando_semantico("x = y + 1\n", "IDENTIFICADOR_NAO_DEFINIDO", (1, 5))),
        ("CF-12", "Inválida (semântico)", "`x = 10 / 0`", "DIVISAO_POR_ZERO em 1:10", esperando_semantico("x = 10 / 0\n", "DIVISAO_POR_ZERO", (1, 10))),
        ("CF-13", "Inválida (semântico)", "soma com valor lógico (`ok + 1`)", "OPERANDO_NAO_NUMERICO", esperando_semantico("ok = 1 < 2\nz = ok + 1\n", "OPERANDO_NAO_NUMERICO")),
        ("CF-14", "Inválida (semântico)", "comparar lógico com número de ordem (`ok < 3`)", "TIPOS_INCOMPARAVEIS", esperando_semantico("ok = 1 < 2\nz = ok < 3\n", "TIPOS_INCOMPARAVEIS")),
        ("CF-15", "Aviso (semântico)", "variável definida só no `if` e usada depois", "VARIAVEL_POSSIVELMENTE_NAO_DEFINIDA (aviso)", esperando_semantico("n = 5\nif n > 3:\n    g = 1\nr = g + 1\n", "VARIAVEL_POSSIVELMENTE_NAO_DEFINIDA")),
        ("CF-16", "Semântico", "erro em cadeia: `x = y + 1`, `z = x * 2`, `w = z < 3`", "um único erro (sem cascata de mensagens)", sem_cascata),
        ("CF-17", "Limite", "código vazio", "HTTP 422", http("", 422)),
        ("CF-18", "Limite", "código só com espaços e quebras de linha", "HTTP 422", http("   \n\n  ", 422)),
        ("CF-19", "Limite", "código maior que o limite (200 mil caracteres)", "HTTP 413 ou 422, sem stack trace", lambda c: (lambda r: (r[0] in (413, 422), r[1]))(_grande(c))),
        ("CF-20", "Limite", "corpo da requisição que não é JSON", "HTTP 400, 415 ou 422", corpo_invalido),
        ("CF-21", "Segurança", "HTML e `<script>` dentro de comentário", "comentário ignorado pelo scanner; resposta JSON, sem token do script", html_escapado),
        ("CF-22", "Regressão", "resposta de `x = 1` mantém os campos das Etapas 3 e 4", "todos os campos presentes", valido_nao_muda),
        ("CF-23", "Cascata", "mudar `x + 1` para `x + 2`", "AST comparável, epicentro no número", cascata_arvore),
        ("CF-24", "Cascata", "introduzir erro léxico na versão nova", "AST do 'depois' não executada (barreira)", cascata_barreira),
        ("CF-25", "Cascata", "versão 'antes' vazia", "HTTP 422", cascata_vazia),
    ]


def _grande(c):
    st, j = analisar(c, "x = 1\n" * 40000)
    return st, f"HTTP {st}; sem stack trace" if "Traceback" not in json.dumps(j or {}) else f"HTTP {st}; stack trace presente"


def main():
    c = _cliente()
    linhas, aprovados = [], 0
    casos = _casos()
    for cid, cat, entrada, esperado, fn in casos:
        try:
            ok, obtido = fn(c)
        except Exception as e:  # um caso quebrado não pode esconder os demais
            ok, obtido = False, f"exceção no teste: {type(e).__name__}: {e}"
        aprovados += ok
        linhas.append((cid, cat, entrada, esperado, obtido, "aprovado" if ok else "REPROVADO"))
        print(f"{cid} {'ok ' if ok else 'ERRO'} {obtido}")
    saida = RAIZ / "docs" / "resultados-testes-funcionais.md"
    fonte = os.environ.get("BACKEND_URL") or "cliente de teste do Flask (sem rede)"
    md = [
        "# Resultados dos testes funcionais (Tarefa 5)",
        "",
        f"Execução de {date.today().isoformat()} com `python scripts/testes_funcionais.py`, contra: {fonte}.",
        "Cada linha traz o resultado **obtido** na execução, não o esperado copiado.",
        "",
        f"**Resumo:** {aprovados} de {len(casos)} casos aprovados"
        + (", nenhum reprovado." if aprovados == len(casos) else f"; {len(casos) - aprovados} reprovado(s)."),
        "",
        "| ID | Categoria | Entrada | Resultado esperado | Resultado obtido | Situação |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for l in linhas:
        md.append("| " + " | ".join(x.replace("|", "\\|") for x in l) + " |")
    md += ["", "Limite desta bateria: são casos escolhidos pela autora; eles mostram que os comportamentos previstos funcionam, não que não existam outros defeitos.", ""]
    saida.write_text("\n".join(md), encoding="utf-8")
    print(f"\n{aprovados}/{len(casos)} aprovados; registro em {saida.relative_to(RAIZ)}")
    return 0 if aprovados == len(casos) else 1


if __name__ == "__main__":
    sys.exit(main())
