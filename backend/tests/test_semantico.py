"""Testes unitários do analisador semântico (Etapa 5): uma regra por vez,
com caso positivo (a regra dispara) e negativo (programa válido)."""

import pytest

from scanner import analisar_lexico
from semantico import REGRAS, analisar_semantico
from sintatico import analisar_sintatico


def sem(codigo):
    lex = analisar_lexico(codigo)
    assert lex.sucesso, lex.erros
    sint = analisar_sintatico(lex.tokens).como_dict()
    assert sint["sucesso"], sint["erros"]
    return analisar_semantico(sint["ast"])


def regras(res):
    return [e["regra"] for e in res["erros"]] + [a["regra"] for a in res["avisos"]]


# (regra, programa que viola, programa correto equivalente)
CASOS = [
    ("IDENTIFICADOR_NAO_DEFINIDO", "x = y + 1\n", "y = 2\nx = y + 1\n"),
    ("DIVISAO_POR_ZERO", "x = 10 / 0\n", "x = 10 / 2\n"),
    ("DIVISAO_POR_ZERO", "x = 10 / (3 - 3)\n", "x = 10 / (3 - 2)\n"),
    ("OPERANDO_NAO_NUMERICO", "a = 1 < 2\nb = a + 1\n", "a = 1\nb = a + 1\n"),
    ("TIPOS_INCOMPARAVEIS", "a = 1 < 2\nb = a < 3\n", "a = 1\nb = a < 3\n"),
    ("MUDANCA_DE_TIPO", "x = 1\nx = 2 < 3\n", "x = 1\nx = 2\n"),
    ("VARIAVEL_POSSIVELMENTE_NAO_DEFINIDA",
     "if 1 < 2:\n    y = 1\nz = y\n",
     "if 1 < 2:\n    y = 1\nelse:\n    y = 2\nz = y\n"),
]


@pytest.mark.parametrize("regra,ruim,bom", CASOS)
def test_regra_dispara_no_programa_ruim(regra, ruim, bom):
    assert regra in regras(sem(ruim))


@pytest.mark.parametrize("regra,ruim,bom", CASOS)
def test_regra_nao_dispara_no_programa_bom(regra, ruim, bom):
    assert regra not in regras(sem(bom))


def test_toda_regra_do_catalogo_tem_gravidade_e_explicacao():
    for nome, r in REGRAS.items():
        assert r["gravidade"] in ("erro", "aviso"), nome
        assert r["titulo"] and r["explicacao"], nome


def test_diagnostico_tem_campos_didaticos_e_posicao():
    e = sem("x = y + 1\n")["erros"][0]
    for campo in ("tipo", "regra", "titulo", "linha", "coluna", "mensagem",
                  "explicacao", "sugestao", "no"):
        assert campo in e
    assert (e["linha"], e["coluna"]) == (1, 5)
    assert e["tipo"] == "ERRO_SEMANTICO"
    assert "linha 1" in e["mensagem"] and "coluna 5" in e["mensagem"]


def test_sugestao_voce_quis_dizer():
    e = sem("contador = 1\nx = contadro + 1\n")["erros"][0]
    assert "contador" in e["sugestao"]


def test_tabela_de_simbolos():
    t = sem("x = 1\ny = x + 2.5\nz = x < y\n")["tabelaSimbolos"]
    por_nome = {s["nome"]: s for s in t}
    assert por_nome["x"]["tipo"] == "inteiro"
    assert por_nome["y"]["tipo"] == "decimal"
    assert por_nome["z"]["tipo"] == "logico"
    for s in t:
        for campo in ("nome", "tipo", "escopo", "linha", "coluna", "inicializado", "usado"):
            assert campo in s
    assert por_nome["x"]["usado"] is True
    assert por_nome["z"]["usado"] is False
    assert (por_nome["x"]["linha"], por_nome["x"]["coluna"]) == (1, 1)


def test_programa_valido_sucesso():
    r = sem("i = 0\nwhile i < 3:\n    i = i + 1\n")
    assert r["executado"] and r["sucesso"] and r["erros"] == []


def test_variavel_definida_no_corpo_do_laco_vinda_da_iteracao_anterior():
    r = sem("i = 0\nwhile i < 3:\n    if i > 0:\n        a = b\n    b = i\n    i = i + 1\n")
    assert "IDENTIFICADOR_NAO_DEFINIDO" not in regras(r)


def test_nao_ha_erro_em_cascata():
    # y indefinida: um único erro; x herda tipo desconhecido e não gera mais erros.
    r = sem("x = y + 1\nz = x * 2\nw = z < 3\n")
    assert len(r["erros"]) == 1


def test_erros_na_ordem_do_codigo():
    r = sem("a = b\nc = d\n")
    assert [e["linha"] for e in r["erros"]] == [1, 2]


def test_aninhamento_profundo_termina_rapido():
    prog = ""
    for i in range(20):
        prog += "    " * i + "while x < 3:\n"
    prog = "x = 0\n" + prog.replace("x < 3", "x < 3") + "    " * 20 + "x = x + 1\n"
    r = sem(prog)
    assert r["executado"]


def test_ast_sem_comandos():
    r = sem("x = 1\n")
    assert r["tabelaSimbolos"][0]["declaracao"]["tipo"] == "Identificador"
