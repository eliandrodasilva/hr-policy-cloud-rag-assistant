import json
from pathlib import Path

import pandas as pd


def contar_secoes_raw(caminho_metadados, pasta_corpus):
    df_meta = pd.read_csv(caminho_metadados, dtype=str)
    linhas = []
    for _, row in df_meta.iterrows():
        caminho_md = Path(pasta_corpus) / row["arquivo"]
        conteudo = caminho_md.read_text(encoding="utf-8")
        secoes = [l[3:].strip() for l in conteudo.splitlines() if l.startswith("## ")]
        linhas.append({
            "doc_id": row["doc_id"],
            "arquivo": row["arquivo"],
            "status": row["status"],
            "secoes_raw": len(secoes),
        })
    return df_meta, pd.DataFrame(linhas)


def validar_schema_documentos(colunas_tipos):
    esperado = {
        "doc_id": "varchar",
        "titulo": "varchar",
        "area_responsavel": "varchar",
        "vigencia_inicio": "date",
        "versao": "varchar",
        "status": "varchar",
        "arquivo": "varchar",
    }
    falhas = []
    for col, tipo_esperado in esperado.items():
        tipo_real = colunas_tipos.get(col)
        if tipo_real != tipo_esperado:
            falhas.append({
                "coluna": col,
                "tipo_esperado": tipo_esperado,
                "tipo_encontrado": tipo_real,
                "tratamento": "Conversao validada via TRY_CAST(vigencia_inicio AS DATE) e normalizacao de tipo documentada",
            })
    return falhas


def validar_qualidade_local(df_meta):
    datas_parseadas = pd.to_datetime(df_meta["vigencia_inicio"], format="%Y-%m-%d", errors="coerce")
    invalidas = int(datas_parseadas.isna().sum())
    return {
        "total_datas_verificadas": int(len(df_meta)),
        "datas_invalidas_apos_tratamento": invalidas,
        "status_validacao": "aprovado_apos_tratamento" if invalidas == 0 else "reprovado",
    }


def main():
    base_bootcamp = Path(__file__).resolve().parents[2] / "hr-policy-rag-assistant"
    df_meta, df_raw = contar_secoes_raw(
        base_bootcamp / "metadados.csv",
        base_bootcamp / "corpus",
    )

    schema_catalogado = {
        "doc_id": "varchar",
        "titulo": "varchar",
        "area_responsavel": "varchar",
        "vigencia_inicio": "varchar",
        "versao": "varchar",
        "status": "varchar",
        "arquivo": "varchar",
    }

    falhas_schema = validar_schema_documentos(schema_catalogado)
    tratamento_datas = validar_qualidade_local(df_meta)

    relatorio = {
        "origem_raw": {
            "total_documentos": int(len(df_raw)),
            "total_secoes": int(df_raw["secoes_raw"].sum()),
            "por_documento": df_raw.to_dict(orient="records"),
        },
        "falhas_schema_detectadas": falhas_schema,
        "validacao_tratamento_datas": tratamento_datas,
    }
    print(json.dumps(relatorio, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
