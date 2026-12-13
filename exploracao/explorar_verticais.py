"""Exploração: o CEMPRE (IBGE, agregado 9528) cobre as seis verticais do Radar?

Script descartável de análise. Não faz parte do pipeline e não grava no banco.
Uso: uv run python exploracao/explorar_verticais.py
"""
import re
import time

import requests

BASE = "https://servicodados.ibge.gov.br/api/v3/agregados/9528"
TIMEOUT = 180
ANOS = "2022|2023|2024"

# Classe do CNAE escolhida para cada vertical (id na classificação 12762).
CLASSES = {
    117471: "farmacia 47.71-7",
    117856: "academia 93.13-1",
    117551: "alimentacao 56.11-2",
    117808: "idiomas 85.93-7",
    117818: "odontologia 86.30-5 (medicos e odontologos)",
    117713: "petshop 75.00-1 (veterinarias)",
    117481: "descartada 47.89-0 (varejo de outros produtos)",
}
TERMOS = r"farmac|condicionamento|restaurante|odontol|veterin|idioma|47\.89"


def listar_classes():
    """Mostra os níveis da classificação e as classes que citam as verticais."""
    meta = requests.get(f"{BASE}/metadados", timeout=TIMEOUT).json()
    print(meta["nome"])
    print("periodos:", meta["periodicidade"])
    for classificacao in meta["classificacoes"]:
        niveis = {}
        for categoria in classificacao["categorias"]:
            niveis[categoria["nivel"]] = niveis.get(categoria["nivel"], 0) + 1
        print("classificacao", classificacao["id"], "| categorias por nivel:", niveis)
        for categoria in classificacao["categorias"]:
            if re.search(TERMOS, categoria["nome"], re.I):
                print("  ", categoria["id"], "nivel", categoria["nivel"], "|", categoria["nome"])


def buscar(localidades):
    """Uma chamada com todas as classes e os três anos."""
    parametros = {
        "localidades": localidades,
        "classificacao": "12762[" + ",".join(str(i) for i in CLASSES) + "]",
    }
    inicio = time.time()
    resposta = requests.get(f"{BASE}/periodos/{ANOS}/variaveis/706", params=parametros, timeout=TIMEOUT)
    resposta.raise_for_status()
    print(f"{localidades}: HTTP {resposta.status_code}, {time.time() - inicio:.1f} s, {len(resposta.content) / 1e6:.1f} MB")
    return resposta.json()[0]["resultados"]


def id_da_classe(resultado):
    return int(list(resultado["classificacoes"][0]["categoria"])[0])


def main():
    listar_classes()

    print("\nBrasil, unidades locais por ano")
    for resultado in buscar("N1[all]"):
        print(f"  {CLASSES[id_da_classe(resultado)]:<48}", resultado["series"][0]["serie"])

    print("\nMinas Gerais, 2024, por municipio")
    for resultado in buscar("N6[N3[31]]"):
        valores = [serie["serie"]["2024"] for serie in resultado["series"]]
        com_unidades = sum(1 for v in valores if v.isdigit() and int(v) > 0)
        outros = sorted({v for v in valores if not v.isdigit() and v not in ("-", "X")})
        print(
            f"  {CLASSES[id_da_classe(resultado)]:<48} municipios={len(valores)} com_unidades={com_unidades} "
            f"'-'={valores.count('-')} 'X'={valores.count('X')} outros={outros}"
        )


if __name__ == "__main__":
    try:
        main()
    except requests.RequestException as erro:
        print("Falha na chamada ao IBGE:", erro)
