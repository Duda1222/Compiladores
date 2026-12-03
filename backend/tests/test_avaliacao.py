"""Testes do script de análise da avaliação (fórmula do SUS e faixas).
Os dados abaixo são sintéticos e servem só para testar o cálculo; não são
resultados de avaliação com pessoas."""

import csv
import importlib.util
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("analisar_avaliacao", RAIZ / "scripts" / "analisar_avaliacao.py")
aa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aa)


def test_sus_melhor_resposta_possivel_e_100():
    assert aa.pontuar_sus([5, 1, 5, 1, 5, 1, 5, 1, 5, 1]) == 100


def test_sus_pior_resposta_possivel_e_0():
    assert aa.pontuar_sus([1, 5, 1, 5, 1, 5, 1, 5, 1, 5]) == 0


def test_sus_tudo_neutro_e_50():
    assert aa.pontuar_sus([3] * 10) == 50


def test_sus_exige_dez_respostas_validas():
    with pytest.raises(ValueError):
        aa.pontuar_sus([3] * 9)
    with pytest.raises(ValueError):
        aa.pontuar_sus([3] * 9 + [6])


@pytest.mark.parametrize("media,faixa", [(10, "pior imaginável"), (30, "pobre"), (45, "média"),
                                          (60, "boa"), (80, "excelente"), (90, "melhor imaginável")])
def test_faixas_da_versao_brasileira(media, faixa):
    assert aa.faixa_sus(media) == faixa


def test_ic_nao_e_calculado_com_5_ou_menos_respondentes():
    assert aa.intervalo_confianca([70, 75, 80, 85, 90]) is None


def test_ic_n_6_a_8_usa_bootstrap_expandido_dentro_de_0_a_100():
    v = [60, 70, 75, 80, 85, 90, 100]
    lo, hi, metodo = aa.intervalo_confianca(v)
    assert "expandido" in metodo
    assert 0 <= lo <= sum(v) / 7 <= hi <= 100
    assert (lo, hi, metodo) == aa.intervalo_confianca(v)  # determinístico


def test_ic_n_9_ou_mais_usa_t_e_respeita_os_limites():
    v = [95, 100, 97.5, 100, 92.5, 100, 97.5, 100, 95, 100]
    lo, hi, metodo = aa.intervalo_confianca(v)
    assert metodo == "distribuição t"
    assert hi <= 100 and lo < hi


def test_analise_completa_de_csv_sintetico_no_formato_de_grade(tmp_path):
    """Cabeçalho no formato que o Google Forms exporta para grades."""
    cab = ["T2. Digite x = y + 1 ...", "T3. No Impacto em Cascata ..."]
    cab += [f"Sobre as novidades (1 = ...) [N{i}. texto]" for i in (1, 2)]
    cab += [f"Usabilidade (1 = ...) [SUS{i}. texto]" for i in range(1, 11)]
    cab += ["A1. Algo que ajudou?"]
    linhas = [["Identificador y", "Numero (de 1 para 2)", 5, 4] + [5, 1, 5, 1, 5, 1, 5, 1, 5, 1] + ["ok"],
              ["Programa", "Numero (de 1 para 2)", 4, 3] + [4, 2, 4, 2, 4, 2, 4, 2, 4, 2] + [""]]
    p = tmp_path / "r.csv"
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cab)
        w.writerows(linhas)
    texto = aa.analisar(p)
    assert "Respondentes: **2**" in texto
    assert "Média: **87.5**" in texto
    assert "| T2 | 1 de 2 | 50% |" in texto
    assert "| T3 | 2 de 2 | 100% |" in texto
    assert "N1:" in texto and "N2:" in texto
    assert "N3" not in texto


def test_sus1_nao_se_confunde_com_sus10():
    cab = ["Usabilidade [SUS10. x]", "Usabilidade [SUS1. y]"]
    assert aa._coluna(cab, "SUS1") == 1
    assert aa._coluna(cab, "SUS10") == 0


def test_cruzamento_percepcao_x_desempenho(tmp_path):
    cab = ["T2. a", "N1. b"] + [f"SUS{i}. x" for i in range(1, 11)]
    ok = [3] * 10
    linhas = [["Identificador y", 5] + ok, ["Programa", 5] + ok, ["Identificador y", 2] + ok]
    p = tmp_path / "r.csv"
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cab)
        w.writerows(linhas)
    texto = aa.analisar(p)
    assert "| N1 x T2 | 1 de 2 | 1 de 1 |" in texto
