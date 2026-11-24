"""Testes do Impacto em Cascata: motor de comparação e endpoint.

O foco é a identidade estável entre execuções. A armadilha que estes testes
guardam é a de marcar o programa inteiro como alterado quando o aluno insere
uma linha: é o erro que torna a visualização inútil.
"""

import pytest

from cascata import (
    ALTERADO,
    IGUAL,
    NOVO,
    REMOVIDO,
    analisar_cascata,
    diferenca_ast,
    diferenca_fonte,
    diferenca_tokens,
    executar,
    hash_subarvore,
)

PROGRAMA = "x = 10\nwhile x > 0:\n    x = x - 1\n"


def nos_da(arvore):
    """Todos os nós da árvore anotada, em pré-ordem."""
    pilha = [arvore]
    saida = []
    while pilha:
        no = pilha.pop()
        saida.append(no)
        pilha.extend(no.get("filhos", []))
    return saida


# ------------------------------------------------------------------- fonte
def test_fonte_sem_alteracao_nao_acusa_nada():
    d = diferenca_fonte(PROGRAMA, PROGRAMA)
    assert d["afetados"] == 0
    assert all(l["situacao"] == IGUAL for l in d["linhas"])


def test_fonte_substituicao_de_uma_linha_conta_uma_vez():
    """Trocar uma linha é uma alteração, não uma remoção mais uma inserção."""
    d = diferenca_fonte("a = 1\n", "a = 2\n")
    assert d["afetados"] == 1


def test_fonte_insercao_nao_afeta_as_demais():
    d = diferenca_fonte("x = 1\ny = 2\n", "z = 0\nx = 1\ny = 2\n")
    assert d["afetados"] == 1
    iguais = [l for l in d["linhas"] if l["situacao"] == IGUAL]
    assert len(iguais) == 2


# ------------------------------------------------------------------ tokens
def test_tokens_identicos_ficam_todos_iguais():
    t = executar(PROGRAMA).tokens
    d = diferenca_tokens(t, t)
    assert d["afetados"] == 0
    assert d["deslocados"] == 0


def test_tokens_troca_de_literal_afeta_so_o_par():
    antes = executar("x = 1\n").tokens
    depois = executar("x = 2\n").tokens
    d = diferenca_tokens(antes, depois)
    assert d["afetados"] == 2
    tocados = sorted(t["lexema"] for t in d["tokens"] if t["situacao"] != IGUAL)
    assert tocados == ["1", "2"]


def test_tokens_insercao_desloca_sem_alterar():
    """Empurrar o código para baixo é deslocamento, não alteração."""
    antes = executar("x = 1\n").tokens
    depois = executar("z = 0\nx = 1\n").tokens
    d = diferenca_tokens(antes, depois)
    assert d["deslocados"] > 0
    assert d["afetados"] == 4  # z, =, 0 e o NEWLINE novos
    for token in d["tokens"]:
        if token["situacao"] == "deslocado":
            assert "posicao_antes" in token


# --------------------------------------------------------------------- AST
def test_hash_de_subarvore_ignora_posicao():
    a = executar("x = 1\n").ast
    b = executar("\n\nx = 1\n").ast
    filho_a = a["filhos"][0]
    filho_b = b["filhos"][0]
    assert (filho_a["linha"], filho_a["coluna"]) != (filho_b["linha"], filho_b["coluna"])
    assert hash_subarvore(filho_a) == hash_subarvore(filho_b)


def test_ast_insercao_preserva_a_subarvore_existente():
    antes = executar("x = 1\n").ast
    depois = executar("z = 0\nx = 1\n").ast
    d = diferenca_ast(antes, depois)
    atribuicoes = [n for n in nos_da(d["arvore"]) if n["tipo"] == "Atribuicao"]
    situacoes = sorted(n["situacao"] for n in atribuicoes)
    assert situacoes == [IGUAL, NOVO]


def test_ast_distingue_epicentro_de_onda():
    """Um literal trocado muda um nó; o caminho até a raiz é arrastado junto."""
    antes = executar(PROGRAMA).ast
    depois = executar(PROGRAMA.replace("x - 1", "x - 2")).ast
    d = diferenca_ast(antes, depois)
    proprios = [n for n in nos_da(d["arvore"]) if n.get("origem") == "proprio"]
    descendentes = [n for n in nos_da(d["arvore"]) if n.get("origem") == "descendente"]
    assert len(proprios) == 1
    assert proprios[0]["tipo"] == "Numero"
    assert d["epicentros"] == 1
    assert len(descendentes) >= 1
    assert d["afetados"] == d["epicentros"] + len(descendentes)


def test_ast_no_alterado_guarda_o_valor_anterior():
    antes = executar("x = 1\n").ast
    depois = executar("x = 2\n").ast
    d = diferenca_ast(antes, depois)
    numero = [n for n in nos_da(d["arvore"]) if n["tipo"] == "Numero"][0]
    assert numero["situacao"] == ALTERADO
    assert numero["antes"]["atributos"]["lexema"] == "1"


def test_ast_desfechos():
    assert diferenca_ast(None, None)["desfecho"] == "ausente"
    arvore = executar("x = 1\n").ast
    assert diferenca_ast(None, arvore)["desfecho"] == "criada"
    assert diferenca_ast(arvore, None)["desfecho"] == "destruida"
    assert diferenca_ast(arvore, arvore)["desfecho"] == "comparada"


def test_ast_removida_marca_tudo_como_removido():
    arvore = executar("x = 1\n").ast
    d = diferenca_ast(arvore, None)
    assert all(n["situacao"] == REMOVIDO for n in nos_da(d["arvore"]))


# ---------------------------------------------------------------- cascata
def test_cascata_sem_alteracao():
    r = analisar_cascata(PROGRAMA, PROGRAMA)
    assert r["resumo"] == {"fonte": 0, "lexico": 0, "sintatico": 0, "ast": 0}
    assert "Nada mudou" in r["narrativa"]
    assert r["barreira"] is None


def test_cascata_propaga_ate_a_ast():
    r = analisar_cascata(PROGRAMA, PROGRAMA.replace("x - 1", "x - 2"))
    assert r["resumo"]["fonte"] == 1
    assert r["resumo"]["lexico"] == 2
    assert r["resumo"]["ast"] > 0
    assert "nós da AST" in r["narrativa"]


def test_cascata_para_na_barreira_lexica():
    """Com erro léxico o parser não roda: a narrativa não pode citar a AST."""
    r = analisar_cascata("x = 1\n", "x = 1 @ 2\n")
    assert r["barreira"] is not None
    assert r["fases"]["sintatico"]["executado_depois"] is False
    assert "AST" not in r["narrativa"]
    assert "parser não é executado" in r["narrativa"]


def test_cascata_barreira_nao_reporta_arvore_antiga():
    """Sem parser não há resultado de AST: mostrar a árvore anterior mentiria."""
    r = analisar_cascata("x = 1\n", "x = 1 @ 2\n")
    ast = r["fases"]["ast"]
    assert ast["desfecho"] == "nao_executada"
    assert ast["disponivel"] is False
    assert ast["arvore"] is None
    assert r["resumo"]["ast"] == 0


def test_subarvore_removida_tem_um_epicentro_so():
    """A raiz da subárvore é o ponto da alteração; os filhos vieram junto."""
    arvore = executar("x = 1 + 2\n").ast
    d = diferenca_ast(arvore, None)
    proprios = [n for n in nos_da(d["arvore"]) if n.get("origem") == "proprio"]
    assert len(proprios) == 1
    assert proprios[0]["tipo"] == "Programa"


def test_subarvore_inserida_tem_um_epicentro_so():
    antes = executar("x = 1\n").ast
    depois = executar("x = 1\ny = 2 + 3\n").ast
    d = diferenca_ast(antes, depois)
    novos = [n for n in nos_da(d["arvore"]) if n["situacao"] == NOVO]
    epicentros = [n for n in novos if n["origem"] == "proprio"]
    assert len(novos) > 1
    assert len(epicentros) == 1


def test_cascata_erro_sintatico_destroi_a_arvore():
    r = analisar_cascata("x = 1\n", "x = \n")
    assert r["fases"]["sintatico"]["executado_depois"] is True
    assert r["fases"]["sintatico"]["afetados"] == 1
    assert r["fases"]["ast"]["desfecho"] == "destruida"
    assert "desapareceu" in r["narrativa"]


def test_cascata_correcao_recria_a_arvore():
    r = analisar_cascata("x = \n", "x = 1\n")
    assert r["fases"]["ast"]["desfecho"] == "criada"
    assert "voltou a compilar" in r["narrativa"]


def test_cascata_ordem_das_fases():
    r = analisar_cascata(PROGRAMA, PROGRAMA)
    assert r["ordem"] == ["fonte", "lexico", "sintatico", "ast"]
    assert set(r["fases"]) == set(r["ordem"])


# --------------------------------------------------------------- endpoint
def test_endpoint_sucesso(client):
    r = client.post(
        "/api/cascata",
        json={"codigo_antes": "x = 1\n", "codigo_depois": "x = 2\n"},
    )
    assert r.status_code == 200
    dados = r.get_json()
    assert dados["recebido"] is True
    assert dados["resumo"]["lexico"] == 2
    assert dados["fases"]["ast"]["arvore"]["tipo"] == "Programa"


@pytest.mark.parametrize(
    "corpo,status",
    [
        (None, 400),
        ({}, 400),
        ({"codigo_antes": "x = 1\n"}, 400),
        ({"codigo_antes": "x = 1\n", "codigo_depois": 10}, 400),
        ({"codigo_antes": "x = 1\n", "codigo_depois": ""}, 422),
        ({"codigo_antes": "   ", "codigo_depois": "x = 1\n"}, 422),
    ],
)
def test_endpoint_entrada_invalida(client, corpo, status):
    r = client.post("/api/cascata", json=corpo)
    assert r.status_code == status
    assert r.get_json()["recebido"] is False


def test_endpoint_entrada_muito_grande(client):
    from validacao import TAMANHO_MAXIMO

    r = client.post(
        "/api/cascata",
        json={"codigo_antes": "x = 1\n", "codigo_depois": "a" * (TAMANHO_MAXIMO + 1)},
    )
    assert r.status_code == 413


def test_endpoint_nomeia_o_campo_com_problema(client):
    r = client.post("/api/cascata", json={"codigo_antes": "x = 1\n", "codigo_depois": ""})
    assert "codigo_depois" in r.get_json()["mensagem"]
