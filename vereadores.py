"""Vereadores eleitos em 2024 em cada município de Goiás (dados abertos do TSE), para as câmaras
que não publicam a composição no SAPL do Interlegis.

A cópia fica em dados/vereadores_eleitos.json. Para atualizar, baixe o
consulta_cand_2024.zip do Portal de Dados Abertos do TSE
(https://cdn.tse.jus.br/estatistica/sead/odsele/consulta_cand/consulta_cand_2024.zip) e rode
`python vereadores.py --atualizar consulta_cand_2024.zip`.
"""
import csv
import io
import json
import sys
import unicodedata
import zipfile
from pathlib import Path

ARQUIVO = Path(__file__).with_name("dados") / "vereadores_eleitos.json"
ARQUIVO_IBGE = Path(__file__).with_name("dados") / "ibge_municipios.json"
FONTE = "TSE, resultado das eleições municipais de 2024 (dados abertos)"
_cache = None


def _chave(nome):
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    return " ".join(sem_acento.replace("'", " ").replace("-", " ").split())


def _nome_proprio(nome):
    pequenas = {"de", "da", "do", "das", "dos", "e"}
    return " ".join(p.lower() if p.lower() in pequenas and i else p.capitalize() for i, p in enumerate(nome.split()))


def eleitos(cidade):
    """[{"nome", "partido"}] dos vereadores eleitos na cidade, ou None."""
    global _cache
    if _cache is None:
        try:
            _cache = json.loads(ARQUIVO.read_text(encoding="utf-8"))["municipios"]
        except (OSError, ValueError, KeyError):
            _cache = {}
    return _cache.get(cidade)


def atualizar(caminho_zip):
    municipios = [m["municipio-nome"] for m in json.loads(ARQUIVO_IBGE.read_text(encoding="utf-8"))["goias"]]
    por_chave = {_chave(m): m for m in municipios}
    resultado, sem_par = {}, set()
    with zipfile.ZipFile(caminho_zip) as z, z.open("consulta_cand_2024_GO.csv") as f:
        for linha in csv.DictReader(io.TextIOWrapper(f, encoding="latin-1"), delimiter=";"):
            situacao = linha["DS_SIT_TOT_TURNO"]
            if linha["DS_CARGO"] != "VEREADOR" or not situacao.startswith("ELEITO"):
                continue
            cidade = por_chave.get(_chave(linha["NM_UE"]))
            if not cidade:
                sem_par.add(linha["NM_UE"])
                continue
            resultado.setdefault(cidade, []).append({
                "nome": _nome_proprio(linha["NM_URNA_CANDIDATO"]),
                "partido": linha["SG_PARTIDO"],
            })
    for lista in resultado.values():
        lista.sort(key=lambda v: _chave(v["nome"]))
    faltam = [m for m in municipios if m not in resultado]
    if sem_par or faltam:
        print(f"[vereadores] Sem par no IBGE: {sorted(sem_par)}; municípios sem eleitos: {faltam}")
    ARQUIVO.write_text(json.dumps({"fonte": FONTE, "municipios": resultado}, ensure_ascii=False, separators=(",", ":")),
                       encoding="utf-8")
    print(f"[vereadores] {sum(map(len, resultado.values()))} vereadores em {len(resultado)} municípios")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) == 3 and sys.argv[1] == "--atualizar":
        atualizar(sys.argv[2])
    else:
        print(__doc__)
