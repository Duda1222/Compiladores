"""Impacto em Cascata: compara duas execuções do compilador.

O aluno edita o programa e acompanha como a alteração se propaga pelas fases:
fonte -> léxico -> sintático -> AST. Este módulo recebe os dois códigos,
executa o pipeline nos dois e descreve o que mudou em cada fase.

O problema central é **identidade estável**. Recompilar gera objetos novos:
comparar por posição marcaria o programa inteiro como alterado assim que uma
linha fosse inserida. Aqui cada fase usa uma chave que sobrevive à edição:

  tokens : o par (tipo, lexema). A posição entra como "deslocado", não como
           alteração -- mover um token não é o mesmo que trocá-lo.
  AST    : o hash da subárvore (tipo + atributos + hashes dos filhos), que
           ignora linha e coluna. Subárvores idênticas casam de imediato,
           mesmo que tenham descido de lugar no arquivo.

O alinhamento usa ``difflib.SequenceMatcher`` da biblioteca padrão, que
resolve inserção e remoção sem marcar o resto como alterado.

Situações possíveis de um item, em todas as fases:

  "igual"      presente nos dois lados, sem alteração
  "deslocado"  mesmo item, posição diferente no fonte (só tokens)
  "alterado"   casou com um item do outro lado, mas o conteúdo mudou
  "novo"       só existe depois
  "removido"   só existia antes
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from arvore import No
from scanner import analisar_lexico
from sintatico import analisar_sintatico

IGUAL = "igual"
DESLOCADO = "deslocado"
ALTERADO = "alterado"
NOVO = "novo"
REMOVIDO = "removido"

SITUACOES = (IGUAL, DESLOCADO, ALTERADO, NOVO, REMOVIDO)

# Nomes das fases, na ordem em que a cascata percorre.
FASES = ("fonte", "lexico", "sintatico", "ast")


def _contar(situacoes) -> dict:
    """Conta quantos itens há em cada situação, sempre com todas as chaves."""
    contagem = {s: 0 for s in SITUACOES}
    for s in situacoes:
        contagem[s] += 1
    return contagem


def _afetados(contagem: dict) -> int:
    """Itens que a edição realmente mudou.

    Deslocamento não entra: inserir uma linha empurra todo o resto do arquivo
    para baixo, e contar isso como impacto afogaria a alteração verdadeira em
    ruído. O número de deslocados é reportado em separado.
    """
    return contagem[ALTERADO] + contagem[NOVO] + contagem[REMOVIDO]


# --------------------------------------------------------------------------
# Fase 1 - fonte
# --------------------------------------------------------------------------


def diferenca_fonte(antes: str, depois: str) -> dict:
    """Compara os dois códigos linha a linha."""
    linhas_antes = antes.splitlines()
    linhas_depois = depois.splitlines()
    matcher = SequenceMatcher(a=linhas_antes, b=linhas_depois, autojunk=False)

    linhas: list[dict] = []
    # Numa substituição, a linha velha e a nova são o mesmo trecho editado:
    # contam como UMA alteração, não como duas. Por isso "afetados" é somado
    # aqui, e não derivado da contagem por situação.
    afetados = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for desloc in range(i2 - i1):
                linhas.append({
                    "situacao": IGUAL,
                    "numero": j1 + desloc + 1,
                    "texto": linhas_depois[j1 + desloc],
                })
        elif tag == "replace":
            for j in range(j1, j2):
                linhas.append({"situacao": ALTERADO, "numero": j + 1, "texto": linhas_depois[j]})
            for i in range(i1, i2):
                linhas.append({"situacao": REMOVIDO, "numero": None, "texto": linhas_antes[i]})
            afetados += max(i2 - i1, j2 - j1)
        elif tag == "insert":
            for j in range(j1, j2):
                linhas.append({"situacao": NOVO, "numero": j + 1, "texto": linhas_depois[j]})
            afetados += j2 - j1
        elif tag == "delete":
            for i in range(i1, i2):
                linhas.append({"situacao": REMOVIDO, "numero": None, "texto": linhas_antes[i]})
            afetados += i2 - i1

    return {
        "linhas": linhas,
        "contagem": _contar(l["situacao"] for l in linhas),
        "afetados": afetados,
        "caracteres_antes": len(antes),
        "caracteres_depois": len(depois),
    }


# --------------------------------------------------------------------------
# Fase 2 - léxico
# --------------------------------------------------------------------------


def _chave_token(token: dict) -> tuple:
    """Identidade de um token: o que ele é, não onde está."""
    return (token["tipo"], token["lexema"])


def diferenca_tokens(antes: list[dict], depois: list[dict]) -> dict:
    """Alinha as duas sequências de tokens e classifica cada um."""
    matcher = SequenceMatcher(
        a=[_chave_token(t) for t in antes],
        b=[_chave_token(t) for t in depois],
        autojunk=False,
    )

    tokens: list[dict] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for desloc in range(i2 - i1):
                velho = antes[i1 + desloc]
                novo = depois[j1 + desloc]
                mudou_posicao = (velho["linha"], velho["coluna"]) != (novo["linha"], novo["coluna"])
                if mudou_posicao:
                    situacao = DESLOCADO
                else:
                    situacao = IGUAL
                item = dict(novo)
                item["situacao"] = situacao
                item["indice"] = j1 + desloc
                if mudou_posicao:
                    item["posicao_antes"] = {"linha": velho["linha"], "coluna": velho["coluna"]}
                tokens.append(item)
        elif tag in ("replace", "insert"):
            for j in range(j1, j2):
                item = dict(depois[j])
                item["situacao"] = NOVO
                item["indice"] = j
                tokens.append(item)
            if tag == "replace":
                for i in range(i1, i2):
                    item = dict(antes[i])
                    item["situacao"] = REMOVIDO
                    item["indice"] = None
                    tokens.append(item)
        elif tag == "delete":
            for i in range(i1, i2):
                item = dict(antes[i])
                item["situacao"] = REMOVIDO
                item["indice"] = None
                tokens.append(item)

    contagem = _contar(t["situacao"] for t in tokens)
    return {
        "tokens": tokens,
        "contagem": contagem,
        "afetados": _afetados(contagem),
        "deslocados": contagem[DESLOCADO],
        "total_antes": len(antes),
        "total_depois": len(depois),
    }


# --------------------------------------------------------------------------
# Fase 3 - sintático
# --------------------------------------------------------------------------


def _chave_erro(erro: dict) -> tuple:
    """Identidade de um erro, sem a posição.

    Serve para erro léxico e sintático: cada um preenche os campos que tem.
    ``esperado`` vira tupla porque o alinhamento exige chaves hasheáveis.
    """
    return (
        erro.get("tipo"),
        erro.get("encontrado"),
        tuple(erro.get("esperado") or ()),
        erro.get("regra"),
        erro.get("lexema"),
        erro.get("mensagem"),
    )


def diferenca_erros(antes: list[dict], depois: list[dict]) -> dict:
    """Compara duas listas de erros (léxicos ou sintáticos)."""
    chaves_antes = [_chave_erro(e) for e in antes]
    chaves_depois = [_chave_erro(e) for e in depois]
    matcher = SequenceMatcher(a=chaves_antes, b=chaves_depois, autojunk=False)

    erros: list[dict] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for j in range(j1, j2):
                item = dict(depois[j])
                item["situacao"] = IGUAL
                erros.append(item)
        else:
            for j in range(j1, j2):
                item = dict(depois[j])
                item["situacao"] = NOVO
                erros.append(item)
            for i in range(i1, i2):
                item = dict(antes[i])
                item["situacao"] = REMOVIDO
                erros.append(item)

    contagem = _contar(e["situacao"] for e in erros)
    return {
        "erros": erros,
        "contagem": contagem,
        "afetados": _afetados(contagem),
        "total_antes": len(antes),
        "total_depois": len(depois),
    }


# --------------------------------------------------------------------------
# Fase 4 - AST
# --------------------------------------------------------------------------


def hash_subarvore(no: dict) -> str:
    """Hash estável de uma subárvore: tipo, atributos e filhos, sem posição.

    Dois nós com o mesmo hash representam exatamente a mesma construção, ainda
    que estejam em linhas diferentes. É isso que permite dizer "esta parte não
    mudou" depois de o aluno inserir uma linha acima dela.
    """
    atributos = ";".join(f"{c}={no['atributos'][c]}" for c in sorted(no.get("atributos", {})))
    filhos = ",".join(hash_subarvore(f) for f in no.get("filhos", []))
    bruto = f"{no['tipo']}|{atributos}|[{filhos}]"
    return hashlib.sha1(bruto.encode("utf-8")).hexdigest()[:16]


def _chave_raso(no: dict) -> tuple:
    """Identidade do nó sozinho, sem os filhos. Separa 'alterado' de 'trocado'."""
    atributos = tuple(sorted((c, str(v)) for c, v in no.get("atributos", {}).items()))
    return (no["tipo"], no.get("papel"), atributos)


def _anotar(no: dict, situacao: str, origem: str = "proprio") -> dict:
    """Copia a subárvore inteira marcando todos os nós com a mesma situação.

    Só a raiz da subárvore recebe a origem informada: numa inserção ou remoção
    inteira, o ponto de entrada da alteração é o topo, e os descendentes vieram
    junto. Marcar todos como epicentro acenderia a subárvore inteira.
    """
    copia = dict(no)
    copia["situacao"] = situacao
    if situacao == IGUAL:
        copia["origem"] = None
    else:
        copia["origem"] = origem
    copia["hash"] = hash_subarvore(no)
    copia["filhos"] = [_anotar(f, situacao, "descendente") for f in no.get("filhos", [])]
    return copia


def _casar(antes: dict, depois: dict) -> dict:
    """Casa dois nós já pareados e desce recursivamente pelos filhos."""
    if hash_subarvore(antes) == hash_subarvore(depois):
        return _anotar(depois, IGUAL)

    copia = dict(depois)
    copia["hash"] = hash_subarvore(depois)
    if _chave_raso(antes) == _chave_raso(depois):
        copia["situacao"] = IGUAL
        copia["origem"] = None
    else:
        copia["situacao"] = ALTERADO
        copia["origem"] = "proprio"
        copia["antes"] = {"tipo": antes["tipo"], "atributos": dict(antes.get("atributos", {}))}

    copia["filhos"] = _casar_filhos(antes.get("filhos", []), depois.get("filhos", []))

    # Um nó cujo conteúdo próprio não mudou, mas cuja descendência mudou, foi
    # tocado pela cascata. A distinção importa para a interface: "proprio" é o
    # epicentro da alteração, "descendente" é a onda que sobe até a raiz.
    if copia["situacao"] == IGUAL:
        for filho in copia["filhos"]:
            if filho["situacao"] != IGUAL:
                copia["situacao"] = ALTERADO
                copia["origem"] = "descendente"
                break
    return copia


def _casar_filhos(antes: list[dict], depois: list[dict]) -> list[dict]:
    """Alinha duas listas de filhos pelo hash e recursa nos pares que casaram."""
    matcher = SequenceMatcher(
        a=[hash_subarvore(f) for f in antes],
        b=[hash_subarvore(f) for f in depois],
        autojunk=False,
    )

    filhos: list[dict] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for desloc in range(i2 - i1):
                filhos.append(_anotar(depois[j1 + desloc], IGUAL))
        elif tag == "replace":
            # Pares na mesma ordem são tratados como alteração do mesmo nó;
            # o excedente de cada lado vira novo ou removido.
            pares = min(i2 - i1, j2 - j1)
            for k in range(pares):
                filhos.append(_casar(antes[i1 + k], depois[j1 + k]))
            for j in range(j1 + pares, j2):
                filhos.append(_anotar(depois[j], NOVO))
            for i in range(i1 + pares, i2):
                filhos.append(_anotar(antes[i], REMOVIDO))
        elif tag == "insert":
            for j in range(j1, j2):
                filhos.append(_anotar(depois[j], NOVO))
        elif tag == "delete":
            for i in range(i1, i2):
                filhos.append(_anotar(antes[i], REMOVIDO))
    return filhos


def _percorrer(no: dict):
    yield no
    for filho in no.get("filhos", []):
        yield from _percorrer(filho)


def diferenca_ast(antes: dict | None, depois: dict | None) -> dict:
    """Compara as duas ASTs e devolve a árvore anotada nó a nó.

    ``desfecho`` diz o que aconteceu com a árvore entre as duas execuções:
    ``comparada`` (as duas existem), ``criada`` (o programa passou a compilar),
    ``destruida`` (deixou de compilar) ou ``ausente`` (não havia AST nos dois).
    """
    if antes is None and depois is None:
        return {
            "arvore": None,
            "contagem": _contar([]),
            "afetados": 0,
            "epicentros": 0,
            "total_nos": 0,
            "disponivel": False,
            "desfecho": "ausente",
        }
    if antes is None and depois is not None:
        arvore = _anotar(depois, NOVO)
        desfecho = "criada"
    elif depois is None and antes is not None:
        arvore = _anotar(antes, REMOVIDO)
        desfecho = "destruida"
    else:
        arvore = _casar(antes, depois)
        desfecho = "comparada"

    nos = list(_percorrer(arvore))
    contagem = _contar(n["situacao"] for n in nos)
    epicentros = sum(
        1 for n in nos if n["situacao"] != IGUAL and n.get("origem") == "proprio"
    )
    return {
        "arvore": arvore,
        "contagem": contagem,
        "afetados": _afetados(contagem),
        # Nós alterados em si mesmos. O restante dos afetados é a onda que
        # sobe pelos ancestrais até a raiz.
        "epicentros": epicentros,
        "total_nos": len(nos),
        "disponivel": True,
        "desfecho": desfecho,
    }


# --------------------------------------------------------------------------
# Pipeline
# --------------------------------------------------------------------------


@dataclass
class Execucao:
    """Uma passada completa do compilador sobre um código."""

    codigo: str
    tokens: list[dict] = field(default_factory=list)
    erros_lexicos: list[dict] = field(default_factory=list)
    erros_sintaticos: list[dict] = field(default_factory=list)
    ast: dict | None = None
    parser_executado: bool = False


def executar(codigo: str) -> Execucao:
    """Roda validação, scanner e parser, do mesmo jeito que /api/analisar."""
    lexico = analisar_lexico(codigo)
    d = lexico.como_dict()
    execucao = Execucao(
        codigo=codigo,
        tokens=d["tokens"],
        erros_lexicos=d["erros"],
    )
    if not lexico.sucesso:
        return execucao

    resultado = analisar_sintatico(lexico.tokens)
    sintatico = resultado.como_dict()
    execucao.parser_executado = True
    execucao.erros_sintaticos = sintatico.get("erros", [])
    execucao.ast = sintatico.get("ast")
    return execucao


def _narrativa(fonte: dict, lexico: dict, sintatico: dict, ast: dict) -> str:
    """Frase curta que resume a cascata, para o aluno ler de relance."""
    if fonte["afetados"] == 0:
        return "Nada mudou no código: as quatro fases produziram o mesmo resultado."

    def plural(n: int, singular: str, muitos: str) -> str:
        if n == 1:
            return f"1 {singular}"
        return f"{n} {muitos}"

    partes = [plural(fonte["afetados"], "linha", "linhas")]
    partes.append(plural(lexico["afetados"], "token", "tokens"))

    # A cascata para onde o pipeline para: sem parser não há fase seguinte,
    # e dizer que a alteração "atingiu a AST" seria falso.
    if not sintatico["executado_depois"]:
        frase = "A alteração atingiu " + " → ".join(partes) + "."
        return frase + " A cascata parou aí: com erro léxico o parser não é executado."

    if sintatico["afetados"]:
        partes.append(plural(sintatico["afetados"], "erro sintático", "erros sintáticos"))

    desfecho = ast.get("desfecho")
    if desfecho == "destruida":
        frase = "A alteração atingiu " + " → ".join(partes) + "."
        return frase + " O programa deixou de compilar e a AST desapareceu."
    if desfecho == "criada":
        frase = "A alteração atingiu " + " → ".join(partes) + "."
        return frase + f" O programa voltou a compilar e a AST surgiu com {ast['total_nos']} nós."

    if ast["disponivel"] and ast["afetados"]:
        partes.append(plural(ast["afetados"], "nó da AST", "nós da AST"))

    frase = "A alteração atingiu " + " → ".join(partes) + "."

    # O contraste entre epicentro e onda é o que o aluno precisa enxergar:
    # poucos nós mudaram de fato, mas o caminho até a raiz inteiro foi tocado.
    if ast["disponivel"] and ast["afetados"] > ast["epicentros"] > 0:
        onda = ast["afetados"] - ast["epicentros"]
        if onda == 1:
            cauda = "arrastou 1 ancestral junto"
        else:
            cauda = f"arrastou {onda} ancestrais junto"
        frase += (
            f" Na árvore, a alteração nasceu em {plural(ast['epicentros'], 'nó', 'nós')} "
            f"e {cauda}."
        )
    return frase


def analisar_cascata(codigo_antes: str, codigo_depois: str) -> dict:
    """Executa o compilador nos dois códigos e descreve a propagação."""
    antes = executar(codigo_antes)
    depois = executar(codigo_depois)

    fonte = diferenca_fonte(codigo_antes, codigo_depois)
    lexico = diferenca_tokens(antes.tokens, depois.tokens)
    lexico["erros"] = diferenca_erros(antes.erros_lexicos, depois.erros_lexicos)

    sintatico = diferenca_erros(antes.erros_sintaticos, depois.erros_sintaticos)
    sintatico["executado_antes"] = antes.parser_executado
    sintatico["executado_depois"] = depois.parser_executado

    # A barreira do pipeline: erro léxico impede o parser de rodar, então a
    # cascata para na fase 2. Nesse caso a fase da AST não tem resultado algum:
    # exibir a árvore anterior como se fosse saída desta execução contradiria a
    # própria mensagem de barreira.
    if depois.parser_executado:
        barreira = None
        ast = diferenca_ast(antes.ast, depois.ast)
    else:
        barreira = (
            "A cascata parou na análise léxica: com erros léxicos o parser não é "
            "executado, então não há AST para comparar."
        )
        ast = {
            "arvore": None,
            "contagem": _contar([]),
            "afetados": 0,
            "epicentros": 0,
            "total_nos": 0,
            "disponivel": False,
            "desfecho": "nao_executada",
        }

    return {
        "fases": {
            "fonte": fonte,
            "lexico": lexico,
            "sintatico": sintatico,
            "ast": ast,
        },
        "ordem": list(FASES),
        "barreira": barreira,
        "narrativa": _narrativa(fonte, lexico, sintatico, ast),
        "resumo": {
            "fonte": fonte["afetados"],
            "lexico": lexico["afetados"],
            "sintatico": sintatico["afetados"],
            "ast": ast["afetados"],
        },
    }
