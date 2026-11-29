#!/usr/bin/env python3
"""Análise das respostas do formulário de avaliação (Tarefa 5).

Entrada: o CSV exportado do Google Forms (Respostas > Planilha > Baixar .csv).
Saída: métricas compatíveis com o método (SUS, Likert, tarefas) em texto e em
docs/resultados-avaliacao.md. Não inventa dados: sem CSV, não produz nada.

    python scripts/analisar_avaliacao.py respostas.csv
"""
import csv
import random
import statistics
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# Colunas são localizadas pelo começo do título da pergunta (o Forms acrescenta texto).
SUS_ITENS = [f"SUS{i}" for i in range(1, 11)]
LIKERT = {
    "N1": "Consegui dizer qual parte da árvore corresponde ao erro semântico",
    "N2": "O painel 'Antes e depois' me ajudou a ver o que mudou na árvore",
    "N3": "A explicação 'Como corrigir' me ajudou a entender o erro",
    "N4": "As mensagens deixam claro se o erro é léxico, sintático ou semântico",
}
# Gabarito das tarefas de múltipla escolha (texto exato da opção do formulário).
GABARITO = {
    "T1": "Erro semântico",
    "T2": "Identificador y",
    "T3": "Numero (de 1 para 2)",
}
TAREFAS = list(GABARITO)


def pontuar_sus(respostas: list[int]) -> float:
    """Escore SUS (0 a 100) de um respondente: 10 respostas de 1 a 5."""
    if len(respostas) != 10 or any(not 1 <= r <= 5 for r in respostas):
        raise ValueError("o SUS exige 10 respostas entre 1 e 5")
    soma = sum((r - 1) if i % 2 == 0 else (5 - r) for i, r in enumerate(respostas))
    return soma * 2.5


def faixa_sus(media: float) -> str:
    """Faixas da versão brasileira (Lourenço et al., 2022)."""
    for limite, nome in [(20.5, "pior imaginável"), (38.5, "ruim"), (52.5, "média"),
                         (73.5, "boa"), (85.5, "excelente")]:
        if media <= limite:
            return nome
    return "melhor imaginável"


def ic95_bootstrap(valores: list[float], n: int = 5000, semente: int = 7):
    """Intervalo de confiança de 95% da média por bootstrap (amostras pequenas)."""
    if len(valores) < 2:
        return None
    rng = random.Random(semente)
    medias = sorted(statistics.fmean(rng.choices(valores, k=len(valores))) for _ in range(n))
    return medias[int(0.025 * n)], medias[int(0.975 * n) - 1]


def _coluna(cabecalho: list[str], prefixo: str) -> int:
    for i, c in enumerate(cabecalho):
        if c.strip().startswith(prefixo):
            return i
    raise KeyError(f"coluna não encontrada: {prefixo}")


def carregar(caminho: Path):
    with open(caminho, newline="", encoding="utf-8-sig") as f:
        linhas = list(csv.reader(f))
    return linhas[0], linhas[1:]


def analisar(caminho: Path) -> str:
    cab, dados = carregar(caminho)
    n = len(dados)
    out = [f"# Resultados da avaliação com colegas", "", f"Respondentes: **{n}** (respostas anônimas).", ""]
    if n == 0:
        return "\n".join(out + ["Sem respostas ainda."])

    # SUS
    idx = [_coluna(cab, s) for s in SUS_ITENS]
    escores = []
    for linha in dados:
        escores.append(pontuar_sus([int(linha[i]) for i in idx]))
    media = statistics.fmean(escores)
    ic = ic95_bootstrap(escores)
    out += ["## Usabilidade (SUS)", "",
            f"- Média: **{media:.1f}** (faixa: {faixa_sus(media)}); mediana {statistics.median(escores):.1f}; "
            f"mínimo {min(escores):.1f}; máximo {max(escores):.1f}.",
            (f"- IC 95% da média (bootstrap): {ic[0]:.1f} a {ic[1]:.1f}." if ic else "- IC não calculável com 1 resposta."),
            f"- Atenção: com n = {n}, os resultados descrevem este grupo e não permitem generalizar.", ""]

    # Likert da novidade
    out += ["## Pergunta da novidade e itens complementares (1 a 5)", "",
            "| Item | n | Mediana | Média | % que concorda (4 ou 5) |", "| --- | --- | --- | --- | --- |"]
    for chave, texto in LIKERT.items():
        i = _coluna(cab, chave)
        v = [int(l[i]) for l in dados if l[i].strip()]
        if v:
            conc = 100 * sum(1 for x in v if x >= 4) / len(v)
            out.append(f"| {chave}: {texto} | {len(v)} | {statistics.median(v):g} | {statistics.fmean(v):.2f} | {conc:.0f}% |")

    # Tarefas (acerto/erro e tempo opcionais)
    out += ["", "## Tarefas observáveis", "", "| Tarefa | Acertos | % |", "| --- | --- | --- |"]
    for t in TAREFAS:
        try:
            i = _coluna(cab, t)
        except KeyError:
            continue
        v = [l[i].strip().lower() for l in dados if l[i].strip()]
        ac = sum(1 for x in v if x == GABARITO[t].lower())
        out.append(f"| {t} | {ac} de {len(v)} | {100 * ac / len(v):.0f}% |")

    # Abertas
    for chave, titulo in [("A1", "O que mais ajudou"), ("A2", "O que confundiu ou faltou")]:
        try:
            i = _coluna(cab, chave)
        except KeyError:
            continue
        textos = [l[i].strip() for l in dados if l[i].strip()]
        out += ["", f"## Respostas abertas: {titulo}", ""] + [f"- {t}" for t in textos]
    out += ["", "## Como ler estes números", "",
            "Fatos observados: escores, medianas e acertos acima. Percepções relatadas: respostas Likert e abertas. "
            "Interpretações precisam ser escritas à parte, ligadas a estes dados e às limitações do protocolo (docs/avaliacao.md)."]
    return "\n".join(out)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    texto = analisar(Path(sys.argv[1]))
    print(texto)
    (RAIZ / "docs" / "resultados-avaliacao.md").write_text(texto + "\n", encoding="utf-8")
