import io
import json
import sys

import boto3
import pandas as pd

DEFAULT_BUCKET = "air-fellowship-d1-eliandro"


def resolve_bucket():
    if "--BUCKET" in sys.argv:
        idx = sys.argv.index("--BUCKET")
        if idx + 1 < len(sys.argv):
            return sys.argv[idx + 1]
    return DEFAULT_BUCKET


def read_s3_text(s3_client, bucket, key):
    response = s3_client.get_object(Bucket=bucket, Key=key)
    return response["Body"].read().decode("utf-8")


def write_parquet_to_s3(s3_client, df, bucket, key):
    buffer = io.BytesIO()
    df.to_parquet(buffer, index=False, engine="pyarrow")
    buffer.seek(0)
    s3_client.put_object(
        Bucket=bucket,
        Key=key,
        Body=buffer.getvalue(),
        ContentType="application/octet-stream",
    )


def parse_markdown_sections(doc_id, status, markdown_text):
    registros = []
    secao_atual = None
    linhas_secao = []

    for linha in markdown_text.splitlines():
        if linha.startswith("## "):
            if secao_atual is not None:
                registros.append({
                    "doc_id": doc_id,
                    "secao": secao_atual,
                    "texto": "\n".join(linhas_secao).strip(),
                    "status": status,
                })
            secao_atual = linha[3:].strip()
            linhas_secao = []
        elif secao_atual is not None:
            linhas_secao.append(linha)

    if secao_atual is not None:
        registros.append({
            "doc_id": doc_id,
            "secao": secao_atual,
            "texto": "\n".join(linhas_secao).strip(),
            "status": status,
        })

    return registros


def main():
    bucket = resolve_bucket()
    s3_client = boto3.client("s3")

    metadados_csv = read_s3_text(s3_client, bucket, "raw/metadados.csv")
    df_documentos = pd.read_csv(
        io.StringIO(metadados_csv),
        dtype={
            "doc_id": "string",
            "titulo": "string",
            "area_responsavel": "string",
            "vigencia_inicio": "string",
            "versao": "string",
            "status": "string",
            "arquivo": "string",
        },
    )

    colunas_esperadas = [
        "doc_id",
        "titulo",
        "area_responsavel",
        "vigencia_inicio",
        "versao",
        "status",
        "arquivo",
    ]
    df_documentos = df_documentos[colunas_esperadas]

    write_parquet_to_s3(
        s3_client,
        df_documentos,
        bucket,
        "trusted/documentos/documentos.parquet",
    )

    todos_chunks = []
    for _, row in df_documentos.iterrows():
        raw_key = f"raw/{row['arquivo']}"
        conteudo_md = read_s3_text(s3_client, bucket, raw_key)
        chunks_doc = parse_markdown_sections(
            doc_id=str(row["doc_id"]),
            status=str(row["status"]),
            markdown_text=conteudo_md,
        )
        todos_chunks.extend(chunks_doc)

    df_chunks = pd.DataFrame(todos_chunks, columns=["doc_id", "secao", "texto", "status"])
    for col in ["doc_id", "secao", "texto", "status"]:
        df_chunks[col] = df_chunks[col].astype("string")

    particoes = {}
    for status_val, grupo in df_chunks.groupby("status", sort=True):
        df_particao = grupo[["doc_id", "secao", "texto"]].reset_index(drop=True)
        chave_particao = f"trusted/chunks/status={status_val}/chunks.parquet"
        write_parquet_to_s3(s3_client, df_particao, bucket, chave_particao)
        particoes[str(status_val)] = {
            "registros": int(len(df_particao)),
            "chave_s3": chave_particao,
        }

    resumo = {
        "bucket": bucket,
        "tabela_documentos": {
            "registros": int(len(df_documentos)),
            "colunas": list(df_documentos.columns),
            "chave_s3": "trusted/documentos/documentos.parquet",
        },
        "tabela_chunks": {
            "registros": int(len(df_chunks)),
            "colunas_parquet": ["doc_id", "secao", "texto"],
            "coluna_particao": "status",
            "particoes": particoes,
        },
    }
    print(json.dumps(resumo, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
