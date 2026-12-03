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
    "N3": "A explicação 'Como corrigir' me ajudou a entender o erro (versão longa do formulário)",
    "N4": "As mensagens deixam claro se o erro é léxico, sintático ou semântico (versão longa)",
}
# Gabarito das tarefas de múltipla escolha (texto exato da opção do formulário).
GABARITO = {
    "T1": "Erro semântico",  # só existe na versão longa do formulário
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
    """Faixas da versão brasileira (Lourenço et al., 2022): pior imaginável, pobre, média, boa, excelente, melhor imaginável."""
    for limite, nome in [(20.5, "pior imaginável"), (38.5, "pobre"), (52.5, "média"),
                         (73.5, "boa"), (85.5, "excelente")]:
        if media <= limite:
            return nome
    return "melhor imaginável"


# Valores críticos t (95%, bilateral) por graus de liberdade.
_T95 = {5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179,
        13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
        21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048,
        29: 2.045, 30: 2.042}


def _t95(gl: int) -> float:
    return _T95.get(gl, 2.0 if gl > 30 else 3.0)


def intervalo_confianca(valores: list[float], n_boot: int = 10000, semente: int = 7):
    """IC de 95% da média do SUS, escolhido pelo tamanho da amostra.

    Segue as regras de decisão de Clark et al. (2021): com 5 ou menos
    respondentes nenhum método simples é confiável (não se calcula IC); com 6 a 8,
    bootstrap percentil expandido (corrige o estreitamento do bootstrap comum em
    amostras pequenas); com 9 ou mais, IC pela distribuição t. O resultado é
    limitado ao intervalo possível do SUS (0 a 100).
    Devolve (inferior, superior, método) ou None.
    """
    n = len(valores)
    if n <= 5:
        return None
    media = statistics.fmean(valores)
    if n >= 9:
        meia = _t95(n - 1) * statistics.stdev(valores) / n ** 0.5
        return max(0.0, media - meia), min(100.0, media + meia), "distribuição t"
    nd = statistics.NormalDist()
    alfa2 = nd.cdf(-((n / (n - 1)) ** 0.5) * _t95(n - 1))
    rng = random.Random(semente)
    medias = sorted(statistics.fmean(rng.choices(valores, k=n)) for _ in range(n_boot))
    lo = medias[max(0, int(alfa2 * n_boot))]
    hi = medias[min(n_boot - 1, int((1 - alfa2) * n_boot) - 1)]
    return max(0.0, lo), min(100.0, hi), "bootstrap percentil expandido"


def _coluna(cabecalho: list[str], prefixo: str) -> int:
    """Acha a coluna pelo começo do título (pergunta simples) ou pela linha de
    uma grade, que o Forms exporta como 'Título da grade [SUS1. texto]'."""
    for i, c in enumerate(cabecalho):
        c = c.strip()
        if c.startswith(prefixo + ".") or c.startswith(prefixo + " ") or f"[{prefixo}." in c:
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
    ic = intervalo_confianca(escores)
    out += ["## Usabilidade (SUS)", "",
            f"- Média: **{media:.1f}** (faixa: {faixa_sus(media)}); mediana {statistics.median(escores):.1f}; "
            f"mínimo {min(escores):.1f}; máximo {max(escores):.1f}.",
            (f"- IC 95% da média ({ic[2]}): {ic[0]:.1f} a {ic[1]:.1f}." if ic else
             "- IC 95% não calculado: com 5 respostas ou menos nenhum método simples é confiável (Clark et al., 2021). Relate média e valores individuais."),
            f"- Atenção: com n = {n}, os resultados descrevem este grupo e não permitem generalizar.", ""]

    # Qualidade das respostas: SUS com todas as 10 respostas iguais (ex.: tudo 5)
    # contradiz os itens invertidos e sugere resposta sem leitura.
    iguais = [i for i, l in enumerate(dados) if len({int(l[c]) for c in idx}) == 1]
    out += [f"- Respostas com as 10 do SUS iguais (possível resposta sem leitura): {len(iguais)} de {n}."]
    if iguais and len(iguais) < n:
        resto = [e for i, e in enumerate(escores) if i not in iguais]
        out += [f"- Sensibilidade: média sem essas respostas = {statistics.fmean(resto):.1f} (n = {len(resto)}).", ""]
    else:
        out += [""]

    # Likert da novidade
    out += ["## Pergunta da novidade e itens complementares (1 a 5)", "",
            "| Item | n | Mediana | Média | % que concorda (4 ou 5) |", "| --- | --- | --- | --- | --- |"]
    for chave, texto in LIKERT.items():
        try:
            i = _coluna(cab, chave)
        except KeyError:
            continue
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

    # Percepção x desempenho: quem diz que conseguiu, de fato acertou a tarefa?
    def _acertou(chave, linha):
        return linha[_coluna(cab, chave)].strip().lower() == GABARITO[chave].lower()

    def _cruzar(rotulo_n, chave_n, chave_t, rotulo_t):
        try:
            cn, ct = _coluna(cab, chave_n), _coluna(cab, chave_t)
        except KeyError:
            return []
        alto = [(int(l[cn]) >= 4, _acertou(chave_t, l)) for l in dados if l[cn].strip() and l[ct].strip()]
        a = [t for c, t in alto if c]
        b = [t for c, t in alto if not c]
        fa = f"{sum(a)} de {len(a)}" if a else "sem respostas"
        fb = f"{sum(b)} de {len(b)}" if b else "sem respostas"
        return [f"| {rotulo_n} x {rotulo_t} | {fa} | {fb} |"]

    cruz = _cruzar("N1", "N1", "T2", "T2") + _cruzar("N2", "N2", "T3", "T3")
    if cruz:
        out += ["", "## Percepção x desempenho", "",
                "| Cruzamento | Acertou a tarefa entre quem concorda (4 ou 5) | Acertou a tarefa entre quem não concorda (1 a 3) |",
                "| --- | --- | --- |"] + cruz
        presentes = [t for t in TAREFAS if any(c.strip().startswith(t + ".") for c in cab)]
        acertos = [sum(_acertou(t, l) for t in presentes) for l in dados]
        dist = ", ".join(f"{k} acertos: {acertos.count(k)}" for k in range(len(presentes) + 1))
        out += ["", f"Acertos por pessoa nas {len(presentes)} tarefas: {dist}."]

    # Abertas
    for chave, titulo in [("A1", "A1 (o que ajudou / comentários)"), ("A2", "A2 (o que confundiu ou faltou)")]:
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
