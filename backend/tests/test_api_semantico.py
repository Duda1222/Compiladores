"""Testes de endpoint da Etapa 5: contrato, decisão de não executar a análise
semântica quando há erros léxicos/sintáticos e regressão das Etapas 3 e 4."""

import pytest

from app import app


@pytest.fixture
def c():
    return app.test_client()


def post(c, codigo):
    r = c.post("/api/analisar", json={"codigo": codigo})
    return r.status_code, r.get_json()


def test_contrato_semantico_presente_e_etapas_anteriores_preservadas(c):
    st, j = post(c, "x = 1\n")
    assert st == 200
    for k in ("sucesso", "tokens", "erros", "avisos", "resumo", "lexico", "sintatico"):
        assert k in j
    s = j["semantico"]
    for k in ("executado", "sucesso", "tabelaSimbolos", "erros", "avisos", "mensagem"):
        assert k in s
    assert s["executado"] and s["sucesso"]


def test_erro_semantico_nao_derruba_sintatico(c):
    st, j = post(c, "x = y + 1\n")
    assert j["sintatico"]["sucesso"] is True
    assert j["semantico"]["sucesso"] is False
    assert j["semantico"]["erros"][0]["linha"] == 1


def test_erro_lexico_impede_semantica(c):
    _, j = post(c, "x = 1 @ 2\n")
    s = j["semantico"]
    assert s["executado"] is False and s["sucesso"] is False
    assert s["motivo"] == "lexico"
    assert s["tabelaSimbolos"] == [] and s["erros"] == []
    assert "léxicos" in s["mensagem"]
    assert j["erros"], "erros léxicos continuam sendo devolvidos"


def test_erro_sintatico_impede_semantica(c):
    _, j = post(c, "x = 10 +\n")
    s = j["semantico"]
    assert s["executado"] is False and s["motivo"] == "sintatico"
    assert j["sintatico"]["erros"], "erros sintáticos continuam sendo devolvidos"


def test_sem_stack_trace_em_entrada_invalida(c):
    st, j = post(c, "")
    assert st == 422
    assert "Traceback" not in str(j)


def test_resposta_json_serializavel_e_deterministica(c):
    cod = "x = 1\nwhile x < 5:\n    x = x + 1\n"
    assert post(c, cod)[1] == post(c, cod)[1]
