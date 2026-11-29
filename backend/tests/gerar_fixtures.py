"""Gera as respostas de exemplo usadas pelos testes do frontend.

As respostas vêm do scanner REAL (via endpoint Flask), assim os testes de
interface usam exatamente o contrato que o backend devolve.

Uso (a partir da pasta backend/):
    python tests/gerar_fixtures.py
"""

import json
import os
import sys

RAIZ_BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ_BACKEND)

from app import app  # noqa: E402

DESTINO = os.path.join(os.path.dirname(RAIZ_BACKEND), "frontend", "tests", "fixtures")

CASOS = {
    "valido": "x = 10\nwhile x > 0:\n    x = x - 1\n",
    "erros": 'preco = 10 @ 2\nvalor = 3.14.15\nnome = "Ana"\ny = 12abc\ndef f\n',
    "comentarios": "# so um comentario\n",
    "html": "<b>x</b> = 1  # <script>alert(1)</script>\n",
    "tabulacao": "if x:\n\ty = 1\n",
    "decimais": "a = 2.5\nb = 3 >= a\n",
    "sintatico_valido": "x = 10 + 5 * 2\nif x > 3:\n    y = (x - 1) / 2\nelse:\n    y = -x\n",
    "semantico_valido": "total = 0\npreco = 2.5\nwhile total < 3:\n    total = total + 1\nmedia = total / 2\nacima = preco > media\n",
    "semantico_erros": "contador = 1\nx = contadro + 1\ny = 10 / 0\nok = contador < 3\nz = ok + 1\n",
    "semantico_aviso": "n = 5\nif n > 3:\n    grande = 1\nresultado = grande + 1\n",
    "sintatico_erro": "x = 10 +\ny = (3 * 4\nif x = 3:\n    z = 1\n",
}


# Pares (antes, depois) para o Impacto em Cascata. Cobrem os quatro desfechos
# possíveis da cascata: propagação até a AST, barreira léxica, árvore destruída
# e nenhuma alteração.
CASOS_CASCATA = {
    "propaga": ("x = 10\nwhile x > 0:\n    x = x - 1\n", "x = 10\nwhile x > 0:\n    x = x - 2\n"),
    "insercao": ("x = 1\ny = 2\n", "z = 0\nx = 1\ny = 2\n"),
    "barreira_lexica": ("x = 1\n", "x = 1 @ 2\n"),
    "arvore_destruida": ("x = 1\n", "x = \n"),
    "sem_mudanca": ("x = 1\n", "x = 1\n"),
}


def gerar() -> dict:
    cliente = app.test_client()
    saida = {}
    for nome, codigo in CASOS.items():
        resposta = cliente.post("/api/analisar", json={"codigo": codigo})
        assert resposta.status_code == 200, nome
        saida[nome] = {"codigo": codigo, "resposta": resposta.get_json()}
    return saida


def gerar_cascatas() -> dict:
    cliente = app.test_client()
    saida = {}
    for nome, (antes, depois) in CASOS_CASCATA.items():
        resposta = cliente.post(
            "/api/cascata", json={"codigo_antes": antes, "codigo_depois": depois}
        )
        assert resposta.status_code == 200, nome
        saida[nome] = {"antes": antes, "depois": depois, "resposta": resposta.get_json()}
    return saida


def serializar(dados: dict) -> str:
    return json.dumps(dados, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


if __name__ == "__main__":
    os.makedirs(DESTINO, exist_ok=True)
    for nome_arquivo, dados in (("respostas.json", gerar()), ("cascatas.json", gerar_cascatas())):
        caminho = os.path.join(DESTINO, nome_arquivo)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(serializar(dados))
        print("Fixtures gravadas em", caminho)
