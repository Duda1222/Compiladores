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


def test_analise_completa_de_csv_sintetico(tmp_path):
    cab = [f"SUS{i}. item" for i in range(1, 11)] + ["N1. a", "N2. b", "N3. c", "N4. d", "T1. x", "A1. o que ajudou", "A2. o que confundiu"]
    linhas = [[5, 1, 5, 1, 5, 1, 5, 1, 5, 1, 5, 4, 4, 5, "Erro semântico", "ok", ""],
              [4, 2, 4, 2, 4, 2, 4, 2, 4, 2, 4, 4, 3, 4, "Erro sintático", "", "tabela"]]
    p = tmp_path / "r.csv"
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cab)
        w.writerows(linhas)
    texto = aa.analisar(p)
    assert "Respondentes: **2**" in texto
    assert "Média: **87.5**" in texto
    assert "1 de 2" in texto
