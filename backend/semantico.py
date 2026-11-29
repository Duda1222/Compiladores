"""Análise semântica do subconjunto de Python (Etapa 5).

Entra a AST que o parser (Etapa 4) devolveu e sai a tabela de símbolos mais os
diagnósticos semânticos. A análise só faz sentido sobre uma AST completa; por
isso ``app.py`` não a executa quando há erro léxico ou sintático (decisão
documentada em ``docs/semantica.md``).

Estratégia: percorrimento da AST (tree walk) em UMA passada em ordem de
execução, mantendo como estado o "mapa de variáveis" do ponto do programa em
que estamos. O mapa diz, para cada nome, se ele tem valor em TODOS os caminhos
até ali e quais tipos ele pode ter. Só existe um escopo (o global): em Python
os blocos de ``if`` e ``while`` não criam escopo.

Regras (a lista completa, com justificativa, está em ``docs/semantica.md``):

  IDENTIFICADOR_NAO_DEFINIDO           erro   nome usado antes de receber valor
  VARIAVEL_POSSIVELMENTE_NAO_DEFINIDA  aviso  só alguns caminhos definem o nome
  OPERANDO_NAO_NUMERICO                erro   aritmética com valor lógico
  TIPOS_INCOMPARAVEIS                  erro   comparação entre tipos incompatíveis
  DIVISAO_POR_ZERO                     erro   divisor constante igual a zero
  CONDICAO_NAO_BOOLEANA                aviso  if/while com um número como condição
  MUDANCA_DE_TIPO                      aviso  variável passa de número a lógico (ou o contrário)

Erros em cascata são evitados de propósito: um nome indefinido recebe o tipo
"desconhecido", e operações com tipo desconhecido não geram novos erros.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from difflib import get_close_matches
from fractions import Fraction

ERRO_SEMANTICO = "ERRO_SEMANTICO"
AVISO_SEMANTICO = "AVISO_SEMANTICO"

# Tipos que a análise distingue. "desconhecido" nasce de um erro anterior e
# serve para não gerar erros derivados dele.
INTEIRO = "inteiro"
DECIMAL = "decimal"
LOGICO = "logico"
DESCONHECIDO = "desconhecido"

NUMERICOS = (INTEIRO, DECIMAL)

_NOME_DO_TIPO = {
    INTEIRO: "inteiro",
    DECIMAL: "decimal",
    LOGICO: "lógico",
    DESCONHECIDO: "desconhecido",
}

# Quantos laços aninhados ainda recebem a análise em duas passadas (necessária
# para enxergar valores que voltam de uma iteração para a seguinte). Acima
# disso o custo dobraria a cada nível, então se usa uma aproximação segura.
MAX_NIVEL_DUAS_PASSADAS = 2

# Limite do tamanho de números em constantes calculadas (evita contas enormes).
MAX_BITS_CONSTANTE = 4096

# Metadados das regras: gravidade e explicação em linguagem acessível.
REGRAS = {
    "IDENTIFICADOR_NAO_DEFINIDO": {
        "gravidade": "erro",
        "titulo": "Identificador usado antes de receber valor",
        "explicacao": (
            "Em Python não existe declaração: uma variável passa a existir na primeira "
            "atribuição (nome = valor). Usá-la antes disso é um erro, porque ela ainda não tem valor."
        ),
    },
    "VARIAVEL_POSSIVELMENTE_NAO_DEFINIDA": {
        "gravidade": "aviso",
        "titulo": "Variável que pode não ter valor",
        "explicacao": (
            "A variável só recebe valor em alguns caminhos do programa (dentro de um if sem else "
            "ou dentro de um while, que pode não executar nenhuma vez). Se o programa seguir por "
            "outro caminho, ela ainda não existirá no momento do uso."
        ),
    },
    "OPERANDO_NAO_NUMERICO": {
        "gravidade": "erro",
        "titulo": "Operador aritmético com valor lógico",
        "explicacao": (
            "Uma comparação (<, >, ==...) produz um valor lógico, não um número. Neste subconjunto "
            "o valor lógico só pode ser usado como condição ou comparado com outro valor lógico. "
            "O Python converteria True em 1 automaticamente, mas essa conversão implícita não foi "
            "implementada, para o erro ficar visível."
        ),
    },
    "TIPOS_INCOMPARAVEIS": {
        "gravidade": "erro",
        "titulo": "Comparação entre tipos incompatíveis",
        "explicacao": (
            "Os operadores de ordem (<, >, <=, >=) comparam números. Os operadores == e != comparam "
            "valores do mesmo tipo: número com número, lógico com lógico."
        ),
    },
    "DIVISAO_POR_ZERO": {
        "gravidade": "erro",
        "titulo": "Divisão por zero",
        "explicacao": (
            "Dividir por zero não tem resultado definido; em Python provocaria um ZeroDivisionError "
            "durante a execução. Como o divisor é uma constante, o erro pode ser achado antes de executar."
        ),
    },
    "CONDICAO_NAO_BOOLEANA": {
        "gravidade": "aviso",
        "titulo": "Condição que é um número",
        "explicacao": (
            "O Python aceita qualquer valor como condição (0 vale como falso e os outros números como "
            "verdadeiro), mas comparar de forma explícita deixa a intenção clara."
        ),
    },
    "MUDANCA_DE_TIPO": {
        "gravidade": "aviso",
        "titulo": "Variável que muda de natureza",
        "explicacao": (
            "Em Python a mesma variável pode guardar valores de tipos diferentes ao longo do programa, "
            "mas trocar um número por um valor lógico (ou o contrário) costuma ser engano e dificulta "
            "entender o código."
        ),
    },
}

REGRAS_IMPLEMENTADAS = tuple(REGRAS)


# --------------------------------------------------------------------------
# Resultado
# --------------------------------------------------------------------------


def resultado_semantico_nao_executado(motivo: str, mensagem: str) -> dict:
    """Formato devolvido quando a análise semântica não roda."""
    return {
        "executado": False,
        "sucesso": False,
        "motivo": motivo,
        "tabelaSimbolos": [],
        "erros": [],
        "avisos": [],
        "mensagem": mensagem,
        "resumo": {"total_simbolos": 0, "total_erros": 0, "total_avisos": 0, "por_regra": {}},
    }


MSG_NAO_EXECUTADO_LEXICO = (
    "A análise semântica não foi executada porque há erros léxicos. "
    "Corrija-os primeiro: sem tokens válidos não há AST, e sem AST não há o que verificar."
)
MSG_NAO_EXECUTADO_SINTATICO = (
    "A análise semântica não foi executada porque há erros sintáticos. "
    "Corrija-os primeiro: uma AST incompleta geraria diagnósticos sem sentido."
)


# --------------------------------------------------------------------------
# Estado do percurso
# --------------------------------------------------------------------------

# O estado é um dicionário nome -> (sempre_definida, tipos). "Sempre" quer dizer
# em todos os caminhos que chegam ao ponto atual. Um nome ausente do dicionário
# não recebeu valor em nenhum caminho.
Estado = dict


def _juntar(a: Estado, b: Estado) -> Estado:
    """Une os estados de dois caminhos que se encontram (fim de if/else, laço)."""
    saida: Estado = {}
    for nome in a.keys() | b.keys():
        if nome in a and nome in b:
            sempre = a[nome][0] and b[nome][0]
            saida[nome] = (sempre, a[nome][1] | b[nome][1])
        else:
            sempre_lado, tipos = a.get(nome) or b[nome]
            saida[nome] = (False, tipos)
    return saida


def _categoria(tipo: str) -> str:
    return LOGICO if tipo == LOGICO else "numerico"


def _unificar(tipos: frozenset) -> str:
    """Um único tipo para o conjunto de tipos que um nome pode ter."""
    if not tipos or DESCONHECIDO in tipos:
        return DESCONHECIDO
    if tipos == {LOGICO}:
        return LOGICO
    if LOGICO in tipos:
        return DESCONHECIDO  # mistura de número e lógico: não dá para afirmar nada
    return DECIMAL if DECIMAL in tipos else INTEIRO


@dataclass
class _Simbolo:
    nome: str
    linha: int
    coluna: int
    caminho: list
    tipos: list = field(default_factory=list)
    atribuicoes: int = 0


# --------------------------------------------------------------------------
# Analisador
# --------------------------------------------------------------------------


def _filho(no: dict, papel: str):
    """Devolve (índice, nó) do filho com o papel dado, ou (None, None)."""
    for i, f in enumerate(no.get("filhos", [])):
        if f.get("papel") == papel:
            return i, f
    return None, None


class _Analisador:
    def __init__(self) -> None:
        self.silencioso = 0
        # Quando positivo, só os diagnósticos de TIPO são gerados: serve para
        # reavaliar a condição de um while com o estado "da volta seguinte"
        # sem repetir (nem contradizer) o que a primeira avaliação já disse.
        self.so_tipos = 0
        self.simbolos: dict[str, _Simbolo] = {}
        self.usos: dict[str, list] = {}
        self.diagnosticos: dict[tuple, dict] = {}
        self._indefinidos_avisados: set[str] = set()
        self._incertos_avisados: set[str] = set()

    # ------------------------------------------------------------ utilidades
    @property
    def _reporta(self) -> bool:
        return self.silencioso == 0

    def _diagnostico(self, regra: str, no: dict, caminho: list, mensagem: str,
                     sugestao: str, nome: str | None = None) -> None:
        if not self._reporta:
            return
        chave = (regra, no["linha"], no["coluna"], nome)
        if chave in self.diagnosticos:
            return
        meta = REGRAS[regra]
        erro = meta["gravidade"] == "erro"
        d = {
            "tipo": ERRO_SEMANTICO if erro else AVISO_SEMANTICO,
            "gravidade": meta["gravidade"],
            "regra": regra,
            "titulo": meta["titulo"],
            "linha": no["linha"],
            "coluna": no["coluna"],
            "linha_fim": no["linha_fim"],
            "coluna_fim": no["coluna_fim"],
            "mensagem": mensagem,
            "explicacao": meta["explicacao"],
            "sugestao": sugestao,
            "no": {"tipo": no["tipo"], "caminho": list(caminho)},
        }
        if nome is not None:
            d["nome"] = nome
        self.diagnosticos[chave] = d

    @staticmethod
    def _onde(no: dict) -> str:
        return f"na linha {no['linha']}, coluna {no['coluna']}"

    @staticmethod
    def _pos(no: dict) -> str:
        return f"Na linha {no['linha']}, coluna {no['coluna']}"

    # ------------------------------------------------------------- comandos
    def _comandos(self, lista: list, estado: Estado, caminho: list, nivel: int) -> Estado:
        for i, cmd in enumerate(lista):
            estado = self._comando(cmd, estado, caminho + [i], nivel)
        return estado

    def _comando(self, no: dict, estado: Estado, caminho: list, nivel: int) -> Estado:
        tipo = no["tipo"]
        if tipo == "Atribuicao":
            return self._atribuicao(no, estado, caminho)
        if tipo == "ExpressaoComando":
            i, expr = _filho(no, "expressao")
            self._expressao(expr, estado, caminho + [i])
            return estado
        if tipo == "Condicional":
            return self._condicional(no, estado, caminho, nivel)
        if tipo == "Repeticao":
            return self._repeticao(no, estado, caminho, nivel)
        return estado

    def _atribuicao(self, no: dict, estado: Estado, caminho: list) -> Estado:
        i_alvo, alvo = _filho(no, "alvo")
        i_valor, valor = _filho(no, "valor")
        # O lado direito é calculado ANTES de o nome existir: em "x = x + 1"
        # o x do lado direito ainda não tem valor.
        tipo_valor, _ = self._expressao(valor, estado, caminho + [i_valor])
        nome = alvo["atributos"]["nome"]

        anterior = estado.get(nome)
        if (
            anterior is not None
            and tipo_valor != DESCONHECIDO
            and DESCONHECIDO not in anterior[1]
            and _categoria(tipo_valor) not in {_categoria(t) for t in anterior[1]}
        ):
            antigo = _NOME_DO_TIPO[_unificar(anterior[1])]
            novo = _NOME_DO_TIPO[tipo_valor]
            self._diagnostico(
                "MUDANCA_DE_TIPO", alvo, caminho + [i_alvo],
                f"{self._pos(alvo)}: a variável '{nome}' guardava um valor {antigo} "
                f"e passa a receber um valor {novo}.",
                f"Use outro nome para o novo valor, por exemplo: {nome}_2 = ...",
                nome=nome,
            )

        if self._reporta:
            s = self.simbolos.get(nome)
            if s is None:
                s = _Simbolo(nome, alvo["linha"], alvo["coluna"], caminho + [i_alvo])
                self.simbolos[nome] = s
            s.atribuicoes += 1
            if tipo_valor not in s.tipos:
                s.tipos.append(tipo_valor)

        novo_estado = dict(estado)
        novo_estado[nome] = (True, frozenset({tipo_valor}))
        return novo_estado

    def _checar_condicao(self, no: dict, caminho: list, estado: Estado, palavra: str) -> None:
        tipo, _ = self._expressao(no, estado, caminho)
        if tipo in NUMERICOS:
            if no["tipo"] == "Identificador":
                exemplo = f"{no['atributos']['nome']} != 0"
            else:
                exemplo = "x != 0"
            self._diagnostico(
                "CONDICAO_NAO_BOOLEANA", no, caminho,
                f"{self._pos(no)}: a condição do '{palavra}' é um número ({_NOME_DO_TIPO[tipo]}), "
                "não uma comparação.",
                f"Escreva a comparação de forma explícita, por exemplo: {exemplo}",
            )

    def _condicional(self, no: dict, estado: Estado, caminho: list, nivel: int) -> Estado:
        i_cond, cond = _filho(no, "condicao")
        self._checar_condicao(cond, caminho + [i_cond], estado, "if")

        i_entao, entao = _filho(no, "entao")
        saida_entao = self._comandos(entao["filhos"], estado, caminho + [i_entao], nivel)

        i_senao, senao = _filho(no, "senao")
        if senao is not None:
            saida_senao = self._comandos(senao["filhos"], estado, caminho + [i_senao], nivel)
        else:
            saida_senao = estado
        return _juntar(saida_entao, saida_senao)

    def _repeticao(self, no: dict, estado: Estado, caminho: list, nivel: int) -> Estado:
        i_cond, cond = _filho(no, "condicao")
        i_corpo, corpo = _filho(no, "corpo")
        caminho_corpo = caminho + [i_corpo]

        # O corpo pode executar várias vezes: o que ele define na primeira volta
        # já existe (talvez) na segunda. A entrada do laço é a união do estado
        # de antes com o do fim do corpo.
        if nivel < MAX_NIVEL_DUAS_PASSADAS:
            self.silencioso += 1
            try:
                fim_teste = self._comandos(corpo["filhos"], estado, caminho_corpo, nivel + 1)
            finally:
                self.silencioso -= 1
            entrada = _juntar(estado, fim_teste)
        else:
            entrada = self._entrada_aproximada(corpo, estado)

        # A condição roda primeiro com o estado de ANTES do laço: se um nome ainda
        # não existe ali, o erro é certo. Depois ela roda a cada volta, com o
        # estado de entrada, e dessa segunda avaliação só interessam os tipos.
        self._checar_condicao(cond, caminho + [i_cond], estado, "while")
        self.so_tipos += 1
        try:
            self._checar_condicao(cond, caminho + [i_cond], entrada, "while")
        finally:
            self.so_tipos -= 1
        fim = self._comandos(corpo["filhos"], entrada, caminho_corpo, nivel + 1)
        # Depois do laço: ele pode ter rodado zero vezes (estado de antes) ou ter
        # rodado e terminado (estado do fim do corpo).
        return _juntar(estado, fim)

    def _entrada_aproximada(self, corpo: dict, estado: Estado) -> Estado:
        """Entrada do laço sem a passada de teste (laços muito aninhados).

        Nomes definidos dentro do corpo entram como 'talvez definidos' com tipo
        desconhecido: nunca gera erro falso, só deixa de checar tipos ali.
        """
        entrada = dict(estado)
        pilha = list(corpo.get("filhos", []))
        while pilha:
            n = pilha.pop()
            if n["tipo"] == "Atribuicao":
                _, alvo = _filho(n, "alvo")
                nome = alvo["atributos"]["nome"]
                sempre, tipos = entrada.get(nome, (False, frozenset()))
                entrada[nome] = (sempre, tipos | {DESCONHECIDO})
            pilha.extend(n.get("filhos", []))
        return entrada

    # ----------------------------------------------------------- expressões
    def _expressao(self, no: dict, estado: Estado, caminho: list):
        """Devolve (tipo, constante). A constante é um Fraction ou None."""
        tipo = no["tipo"]
        if tipo == "Numero":
            valor = None
            try:
                valor = Fraction(no["atributos"]["lexema"])
            except (ValueError, ZeroDivisionError):
                pass
            return (DECIMAL if no["atributos"].get("tipo_numero") == "decimal" else INTEIRO), valor
        if tipo == "Identificador":
            return self._identificador(no, estado, caminho), None
        if tipo == "OperacaoUnaria":
            return self._unaria(no, estado, caminho)
        if tipo == "OperacaoBinaria":
            return self._binaria(no, estado, caminho)
        if tipo == "Comparacao":
            return self._comparacao(no, estado, caminho)
        return DESCONHECIDO, None

    def _identificador(self, no: dict, estado: Estado, caminho: list) -> str:
        nome = no["atributos"]["nome"]
        if self.so_tipos:
            return _unificar(estado[nome][1]) if nome in estado else DESCONHECIDO
        if self._reporta:
            self.usos.setdefault(nome, []).append({"linha": no["linha"], "coluna": no["coluna"]})

        if nome not in estado:
            if nome not in self._indefinidos_avisados:
                if self._reporta:
                    self._indefinidos_avisados.add(nome)
                parecido = get_close_matches(nome, list(estado), n=1, cutoff=0.75)
                if parecido:
                    sugestao = f"Você quis dizer '{parecido[0]}'? Se não, atribua um valor a '{nome}' antes de usá-la."
                else:
                    sugestao = f"Atribua um valor a '{nome}' antes de usá-la, por exemplo: {nome} = 0"
                self._diagnostico(
                    "IDENTIFICADOR_NAO_DEFINIDO", no, caminho,
                    f"O identificador '{nome}' foi usado {self._onde(no)}, mas nenhum valor "
                    "foi atribuído a ele antes desse ponto.",
                    sugestao, nome=nome,
                )
            return DESCONHECIDO

        sempre, tipos = estado[nome]
        if not sempre and nome not in self._incertos_avisados:
            if self._reporta:
                self._incertos_avisados.add(nome)
            self._diagnostico(
                "VARIAVEL_POSSIVELMENTE_NAO_DEFINIDA", no, caminho,
                f"A variável '{nome}' pode não ter valor {self._onde(no)}: ela só é definida "
                "em alguns caminhos do programa.",
                f"Atribua um valor inicial a '{nome}' antes do if ou do while, para que ela "
                "exista em todos os caminhos.",
                nome=nome,
            )
        return _unificar(tipos)

    def _descrever(self, no: dict, tipo: str) -> str:
        if no["tipo"] == "Identificador":
            return f"a variável '{no['atributos']['nome']}' (que guarda um valor lógico)"
        if no["tipo"] == "Comparacao":
            return "o resultado de uma comparação (verdadeiro ou falso)"
        return f"um valor {_NOME_DO_TIPO[tipo]}"

    def _exigir_numero(self, operador: str, no: dict, caminho: list, tipo: str) -> bool:
        """Registra erro se o operando for lógico. Devolve True se está tudo bem."""
        if tipo != LOGICO:
            return True
        self._diagnostico(
            "OPERANDO_NAO_NUMERICO", no, caminho,
            f"{self._pos(no)}: o operador '{operador}' precisa de números, "
            f"mas este operando é {self._descrever(no, tipo)}.",
            "Use a comparação apenas em um if ou while, ou calcule o número em outra variável.",
        )
        return False

    def _unaria(self, no: dict, estado: Estado, caminho: list):
        i, operando = _filho(no, "operando")
        tipo, const = self._expressao(operando, estado, caminho + [i])
        operador = no["atributos"]["operador"]
        if not self._exigir_numero(operador, operando, caminho + [i], tipo):
            return DESCONHECIDO, None
        if tipo == DESCONHECIDO:
            return DESCONHECIDO, None
        if const is not None and operador == "-":
            const = -const
        return tipo, const

    def _binaria(self, no: dict, estado: Estado, caminho: list):
        i_e, esq = _filho(no, "esquerda")
        i_d, dir_ = _filho(no, "direita")
        t_e, c_e = self._expressao(esq, estado, caminho + [i_e])
        t_d, c_d = self._expressao(dir_, estado, caminho + [i_d])
        operador = no["atributos"]["operador"]

        ok_e = self._exigir_numero(operador, esq, caminho + [i_e], t_e)
        ok_d = self._exigir_numero(operador, dir_, caminho + [i_d], t_d)

        if operador == "/" and c_d is not None and c_d == 0:
            self._diagnostico(
                "DIVISAO_POR_ZERO", dir_, caminho + [i_d],
                f"{self._pos(dir_)}: divisão por zero, o divisor desta expressão vale sempre 0.",
                "Troque o divisor por um valor diferente de zero ou teste-o antes com um if.",
            )

        if not (ok_e and ok_d) or DESCONHECIDO in (t_e, t_d):
            return DESCONHECIDO, None

        const = None
        if c_e is not None and c_d is not None:
            try:
                if operador == "+":
                    const = c_e + c_d
                elif operador == "-":
                    const = c_e - c_d
                elif operador == "*":
                    const = c_e * c_d
                elif operador == "/" and c_d != 0:
                    const = c_e / c_d
            except (OverflowError, ValueError):
                const = None
            if const is not None and (
                abs(const.numerator).bit_length() > MAX_BITS_CONSTANTE
                or const.denominator.bit_length() > MAX_BITS_CONSTANTE
            ):
                const = None

        # Em Python a divisão de inteiros dá decimal (4 / 2 vale 2.0).
        if operador == "/" or DECIMAL in (t_e, t_d):
            return DECIMAL, const
        return INTEIRO, const

    def _comparacao(self, no: dict, estado: Estado, caminho: list):
        i_e, esq = _filho(no, "esquerda")
        i_d, dir_ = _filho(no, "direita")
        t_e, _ = self._expressao(esq, estado, caminho + [i_e])
        t_d, _ = self._expressao(dir_, estado, caminho + [i_d])
        operador = no["atributos"]["operador"]

        if DESCONHECIDO not in (t_e, t_d):
            incompativel = False
            if operador in ("<", ">", "<=", ">="):
                incompativel = LOGICO in (t_e, t_d)
            else:
                incompativel = (t_e == LOGICO) != (t_d == LOGICO)
            if incompativel:
                self._diagnostico(
                    "TIPOS_INCOMPARAVEIS", no, caminho,
                    f"{self._pos(no)}: não é possível comparar um valor {_NOME_DO_TIPO[t_e]} "
                    f"com um valor {_NOME_DO_TIPO[t_d]} usando '{operador}'.",
                    "Compare dois números (ou, com == e !=, dois valores lógicos).",
                )
        return LOGICO, None


# --------------------------------------------------------------------------
# Interface pública
# --------------------------------------------------------------------------


def _tipo_do_simbolo(tipos: list) -> str:
    uteis = [t for t in tipos if t != DESCONHECIDO]
    if not uteis:
        return DESCONHECIDO
    return " | ".join(uteis)


def analisar_semantico(ast: dict | None) -> dict:
    """Analisa a AST (no formato JSON do parser) e devolve o resultado.

    Nunca lança exceção por causa do programa analisado: uma AST ausente ou
    fora do formato vira um resultado "não executado".
    """
    if not isinstance(ast, dict) or ast.get("tipo") != "Programa":
        return resultado_semantico_nao_executado(
            "sem_ast", "Não há AST para analisar: a análise sintática precisa terminar sem erros."
        )

    analisador = _Analisador()
    try:
        estado_final = analisador._comandos(ast.get("filhos", []), {}, [], 0)
    except RecursionError:
        return resultado_semantico_nao_executado(
            "muito_profundo", "O programa é aninhado demais para a análise semântica."
        )

    tabela = []
    for s in analisador.simbolos.values():
        usos = analisador.usos.get(s.nome, [])
        sempre = estado_final.get(s.nome, (False, frozenset()))[0]
        tabela.append({
            "nome": s.nome,
            "tipo": _tipo_do_simbolo(s.tipos),
            "tipos": [t for t in s.tipos],
            "escopo": "global",
            "linha": s.linha,
            "coluna": s.coluna,
            "inicializado": True,
            "sempre_definida": sempre,
            "usado": bool(usos),
            "usos": len(usos),
            "atribuicoes": s.atribuicoes,
            "declaracao": {"tipo": "Identificador", "caminho": list(s.caminho)},
        })

    diagnosticos = sorted(
        analisador.diagnosticos.values(), key=lambda d: (d["linha"], d["coluna"], d["regra"])
    )
    erros = [d for d in diagnosticos if d["gravidade"] == "erro"]
    avisos = [d for d in diagnosticos if d["gravidade"] == "aviso"]

    por_regra: dict[str, int] = {}
    for d in diagnosticos:
        por_regra[d["regra"]] = por_regra.get(d["regra"], 0) + 1

    if not erros:
        mensagem = "Análise semântica concluída sem erros."
        if avisos:
            mensagem = mensagem[:-1] + (
                f", com {len(avisos)} aviso." if len(avisos) == 1 else f", com {len(avisos)} avisos."
            )
    elif len(erros) == 1:
        mensagem = "Análise semântica concluída com 1 erro semântico."
    else:
        mensagem = f"Análise semântica concluída com {len(erros)} erros semânticos."

    return {
        "executado": True,
        "sucesso": not erros,
        "tabelaSimbolos": tabela,
        "erros": erros,
        "avisos": avisos,
        "mensagem": mensagem,
        "resumo": {
            "total_simbolos": len(tabela),
            "total_erros": len(erros),
            "total_avisos": len(avisos),
            "por_regra": por_regra,
        },
    }


def no_por_caminho(ast: dict, caminho: list) -> dict | None:
    """Localiza o nó da AST apontado por um caminho de índices de ``filhos``."""
    atual = ast
    for i in caminho:
        filhos = atual.get("filhos", [])
        if not isinstance(i, int) or i < 0 or i >= len(filhos):
            return None
        atual = filhos[i]
    return atual
