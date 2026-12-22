#!/usr/bin/env python3
"""
Refresh report data from BigQuery.

Usage:
  python refresh.py          # atualiza data.json (passo padrão)
  python refresh.py --push   # atualiza + git add/commit/push — só com ok do André
                             # (repo público; revisar o diff antes)

Queries rodam via cliente Python do BigQuery (ADC, igual ao ~/bin/bqq).
Nunca usar `bq query`: a credencial do bq CLI expira e quebra em sessão não-interativa.

Copiar este arquivo para a pasta do relatório e adaptar:
  1. Mudar TABLE e TAG (ou remover TAG se não for campanha)
  2. Escrever as queries em Q_xxx
  3. Preencher build() com a lógica de transformação
  4. Garantir que build() retorna um dict compatível com o que initCharts(D) espera no index.html
"""

import json, subprocess, sys, datetime, warnings
from pathlib import Path

# ─── config ──────────────────────────────────────────────────────────────────
TABLE = "bp-datawarehouse.datamart.dtm_analytics_lead_conversion"
TAG   = "XXX"    # sigla da campanha (nm_tag), ou remover se não for campanha
OUT   = Path(__file__).parent / "data.json"

# ─── BQ helper ───────────────────────────────────────────────────────────────
_CLIENT = None

def bq(sql: str, max_rows: int = 5000) -> list[dict]:
    """Executa query no BQ (ADC, como o bqq) e retorna lista de dicts.

    Valores vêm como str (None fica None) — mesma interface do antigo `bq --format=json`.
    """
    global _CLIENT
    if _CLIENT is None:
        warnings.filterwarnings("ignore")
        from google.cloud import bigquery
        _CLIENT = bigquery.Client(project="bp-datawarehouse")
    rows = _CLIENT.query(sql).result(max_results=max_rows)
    return [{k: (None if v is None else str(v)) for k, v in r.items()} for r in rows]

def fi(v) -> float:
    """Cast seguro para float."""
    try: return float(v) if v not in (None, "", "null") else 0.0
    except: return 0.0

def ii(v) -> int:
    """Cast seguro para int."""
    try: return int(v) if v not in (None, "", "null") else 0
    except: return 0

# ─── queries ─────────────────────────────────────────────────────────────────
# Definir uma constante por query. Usar f-strings com TABLE e TAG.
# Exemplo:
#
# Q_CONVERSAO = f"""
# SELECT
#   DATE_TRUNC(DATE(dt_registered_at), WEEK(MONDAY)) AS semana,
#   COUNT(*) AS leads,
#   COUNTIF(EXISTS (
#     SELECT 1 FROM UNNEST(arr_st_approved_transactions) t
#     WHERE t.days_to_purchase BETWEEN 0 AND 30
#   )) AS compradores
# FROM `{TABLE}`
# WHERE nm_tag = "{TAG}"
# GROUP BY 1 ORDER BY 1
# """

# ─── build ───────────────────────────────────────────────────────────────────
def build() -> dict:
    """Roda as queries e monta o dict que será salvo em data.json."""
    # Exemplo:
    # print("  conversão semanal...", flush=True)
    # conv_rows = bq(Q_CONVERSAO)
    #
    # return {
    #     "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
    #     "campaign": TAG,
    #     "periodo": {"inicio": "2026-01-01", "fim": "2026-01-31"},   # vai no cabeçalho
    #     # todo KPI do topo leva a base de comparação (mesmo nº de dias que o período)
    #     "kpis": {
    #         "leads": {"valor": ii(tot["leads"]), "base": ii(ant["leads"]), "base_label": "mês anterior"},
    #         "conv":  {"valor": fi(tot["conv"]),  "base": fi(ant["conv"]),  "base_label": "mês anterior"},
    #     },
    #     "serie": {   # realizado × meta × anterior, mesma quantidade de pontos nas três
    #         "labels":    [str(r["semana"]) for r in conv_rows],
    #         "realizado": [ii(r["leads"]) for r in conv_rows],
    #         "anterior":  [ii(r["leads_ant"]) for r in conv_rows], "anterior_label": "Mês anterior",
    #         "meta":      [META_SEMANAL] * len(conv_rows),
    #     },
    #     "semanal": {
    #         "labels": [str(r["semana"]) for r in conv_rows],
    #         "leads":  [ii(r["leads"])   for r in conv_rows],
    #         "conv":   [fi(r["conv_pct"]) for r in conv_rows],
    #     },
    # }
    raise NotImplementedError("Preencher build() com as queries e transformações")

# ─── main ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    push = "--push" in sys.argv
    print(f"Refreshing {TAG} report data from BigQuery...")
    try:
        data = build()
        OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"✓ {OUT.name} — {data['updated_at']}")
        if push:
            subprocess.run(["git", "add", str(OUT)], check=True)
            subprocess.run(["git", "commit", "-m", f"data: {TAG} refresh {datetime.date.today()}"], check=True)
            subprocess.run(["git", "push", "origin", "main"], check=True)
            print("✓ pushed to GitHub Pages")
    except Exception as e:
        print(f"✗ Erro: {e}", file=sys.stderr)
        sys.exit(1)
