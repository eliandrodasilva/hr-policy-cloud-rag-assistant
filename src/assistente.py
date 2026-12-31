import argparse
import io
import json
import time
from pathlib import Path

import boto3
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DEFAULT_BUCKET = "air-fellowship-d1-eliandro"
DEFAULT_REGION = "us-east-1"
DEFAULT_MODEL_ID = "amazon.nova-micro-v1:0"
DEFAULT_THRESHOLD = 0.30

PRECO_INPUT_POR_1K = 0.000035
PRECO_OUTPUT_POR_1K = 0.000140

MENSAGEM_NAO_ENCONTRADO = (
    "Não encontrei essa informação nas políticas vigentes"
)

SYSTEM_PROMPT = (
    "Você é o assistente interno de políticas da Horizonte Tech. "
    "Responda em português de forma clara, objetiva e em texto puro, sem emojis, sem listas com marcadores e sem formatação Markdown. "
    "Use exclusivamente as informações contidas no trecho fornecido. "
    "Não invente, não presuma e não acrescente detalhes que não estejam explicitamente no trecho."
)


def carregar_corpus_s3(bucket=DEFAULT_BUCKET, prefixo_raw="raw/", region=DEFAULT_REGION):
    s3_client = boto3.client("s3", region_name=region)
    meta_obj = s3_client.get_object(Bucket=bucket, Key=f"{prefixo_raw}metadados.csv")
    meta_csv = meta_obj["Body"].read().decode("utf-8")
    df = pd.read_csv(io.StringIO(meta_csv))

    textos = []
    num_palavras = []
    for arquivo in df["arquivo"]:
        doc_obj = s3_client.get_object(Bucket=bucket, Key=f"{prefixo_raw}{arquivo}")
        conteudo = doc_obj["Body"].read().decode("utf-8")
        textos.append(conteudo)
        num_palavras.append(len(conteudo.split()))

    df["texto"] = textos
    df["num_palavras"] = num_palavras

    contagem_status = df["status"].value_counts()
    num_vigentes = contagem_status.get("vigente", 0)
    num_revogadas = contagem_status.get("revogada", 0)

    assert num_vigentes == 11, f"Esperado 11 vigentes, encontrado: {num_vigentes}"
    assert num_revogadas == 1, f"Esperado 1 revogado, encontrado: {num_revogadas}"

    return df


def criar_chunks(df_corpus):
    chunks = []

    for _, linha in df_corpus.iterrows():
        doc_id = linha["doc_id"]
        titulo = linha["titulo"]
        status = linha["status"]
        texto_completo = linha["texto"]

        secao_atual = None
        linhas_secao = []

        for l in texto_completo.split("\n"):
            if l.startswith("## "):
                if secao_atual is not None:
                    chunks.append({
                        "doc_id": doc_id,
                        "titulo": titulo,
                        "nome_secao": secao_atual,
                        "status": status,
                        "texto": "\n".join(linhas_secao).strip(),
                    })
                secao_atual = l.replace("##", "").strip()
                linhas_secao = []
            elif secao_atual is not None:
                linhas_secao.append(l)

        if secao_atual is not None:
            chunks.append({
                "doc_id": doc_id,
                "titulo": titulo,
                "nome_secao": secao_atual,
                "status": status,
                "texto": "\n".join(linhas_secao).strip(),
            })

    return pd.DataFrame(chunks)


def indexar_tfidf(df_chunks):
    vetorizador = TfidfVectorizer(lowercase=True)
    matriz_chunks = vetorizador.fit_transform(df_chunks["texto"])
    return vetorizador, matriz_chunks


_CACHE_CHUNKS = None
_CACHE_VETORIZADOR = None
_CACHE_MATRIZ = None


def obter_componentes(bucket=DEFAULT_BUCKET, region=DEFAULT_REGION):
    global _CACHE_CHUNKS, _CACHE_VETORIZADOR, _CACHE_MATRIZ
    if _CACHE_MATRIZ is None:
        df_corpus = carregar_corpus_s3(bucket=bucket, region=region)
        _CACHE_CHUNKS = criar_chunks(df_corpus)
        _CACHE_VETORIZADOR, _CACHE_MATRIZ = indexar_tfidf(_CACHE_CHUNKS)
    return _CACHE_CHUNKS, _CACHE_VETORIZADOR, _CACHE_MATRIZ


def buscar(pergunta, k=3, apenas_vigentes=True, df_chunks=None, vetorizador=None, matriz_chunks=None):
    if df_chunks is None or vetorizador is None or matriz_chunks is None:
        df_chunks, vetorizador, matriz_chunks = obter_componentes()

    vetor_pergunta = vetorizador.transform([pergunta])
    similaridades = cosine_similarity(vetor_pergunta, matriz_chunks)[0]

    indices_ranqueados = similaridades.argsort()[::-1]

    resultados = []
    for idx in indices_ranqueados:
        chunk = df_chunks.iloc[idx]

        if apenas_vigentes and chunk["status"] != "vigente":
            continue

        score = float(similaridades[idx])
        resultados.append({
            "doc_id": chunk["doc_id"],
            "titulo": chunk["titulo"],
            "secao": chunk["nome_secao"],
            "nome_secao": chunk["nome_secao"],
            "status": chunk["status"],
            "texto": chunk["texto"],
            "score": round(score, 2),
            "score_bruto": score,
        })

        if len(resultados) == k:
            break

    return resultados


def formatar_saida_acessivel(pergunta, resposta, fonte, score_exibicao, status):
    return (
        f"PERGUNTA: {pergunta}\n"
        f"RESPOSTA: {resposta}\n"
        f"FONTE: {fonte}\n"
        f"SCORE: {score_exibicao:.2f}\n"
        f"STATUS: {status}"
    )


def responder_extrativo(
    pergunta,
    threshold=DEFAULT_THRESHOLD,
    apenas_vigentes=True,
    df_chunks=None,
    vetorizador=None,
    matriz_chunks=None,
):
    inicio = time.perf_counter()
    chunks = buscar(
        pergunta=pergunta,
        k=1,
        apenas_vigentes=apenas_vigentes,
        df_chunks=df_chunks,
        vetorizador=vetorizador,
        matriz_chunks=matriz_chunks,
    )

    if not chunks:
        score_exibicao = 0.00
        status = "nao_encontrado"
        resposta = MENSAGEM_NAO_ENCONTRADO
        fonte = "nenhuma"
    else:
        top = chunks[0]
        score_bruto = top.get("score_bruto", top["score"])
        score_exibicao = top["score"]

        if score_bruto < threshold:
            status = "nao_encontrado"
            resposta = MENSAGEM_NAO_ENCONTRADO
            fonte = "nenhuma"
        else:
            status = "encontrado"
            resposta = top["texto"]
            fonte = f"{top['doc_id']} | {top['titulo']} | Seção: {top['secao']}"

    latencia_ms = (time.perf_counter() - inicio) * 1000.0
    saida = formatar_saida_acessivel(pergunta, resposta, fonte, score_exibicao, status)
    return {
        "saida": saida,
        "status": status,
        "fonte": fonte,
        "score": score_exibicao,
        "resposta": resposta,
        "latencia_ms": round(latencia_ms, 2),
        "input_tokens": 0,
        "output_tokens": 0,
        "custo_usd": 0.0,
    }


def chamar_bedrock(pergunta, trecho, bedrock_client, model_id=DEFAULT_MODEL_ID):
    prompt_usuario = (
        f"Pergunta: {pergunta}\n\n"
        f"Trecho da política vigente:\n{trecho}\n\n"
        "Responda à pergunta usando somente o trecho acima."
    )

    inicio = time.perf_counter()
    response = bedrock_client.converse(
        modelId=model_id,
        system=[{"text": SYSTEM_PROMPT}],
        messages=[
            {
                "role": "user",
                "content": [{"text": prompt_usuario}],
            }
        ],
        inferenceConfig={
            "temperature": 0.0,
            "maxTokens": 200,
        },
    )
    latencia_ms = (time.perf_counter() - inicio) * 1000.0

    conteudo = response["output"]["message"]["content"]
    texto_gerado = " ".join(
        bloco.get("text", "").strip() for bloco in conteudo if "text" in bloco
    ).strip()
    texto_gerado = " ".join(texto_gerado.splitlines()).strip()

    usage = response.get("usage", {})
    input_tokens = int(usage.get("inputTokens", 0))
    output_tokens = int(usage.get("outputTokens", 0))
    custo_usd = (
        (input_tokens / 1000.0) * PRECO_INPUT_POR_1K
        + (output_tokens / 1000.0) * PRECO_OUTPUT_POR_1K
    )

    return texto_gerado, latencia_ms, input_tokens, output_tokens, custo_usd


def responder(
    pergunta,
    threshold=DEFAULT_THRESHOLD,
    apenas_vigentes=True,
    df_chunks=None,
    vetorizador=None,
    matriz_chunks=None,
    bedrock_client=None,
    model_id=DEFAULT_MODEL_ID,
    region=DEFAULT_REGION,
    retornar_metricas=False,
):
    inicio_total = time.perf_counter()
    chunks = buscar(
        pergunta=pergunta,
        k=1,
        apenas_vigentes=apenas_vigentes,
        df_chunks=df_chunks,
        vetorizador=vetorizador,
        matriz_chunks=matriz_chunks,
    )

    input_tokens = 0
    output_tokens = 0
    custo_usd = 0.0

    if not chunks:
        score_exibicao = 0.00
        status = "nao_encontrado"
        resposta = MENSAGEM_NAO_ENCONTRADO
        fonte = "nenhuma"
        latencia_ms = (time.perf_counter() - inicio_total) * 1000.0
    else:
        top = chunks[0]
        score_bruto = top.get("score_bruto", top["score"])
        score_exibicao = top["score"]

        if score_bruto < threshold:
            status = "nao_encontrado"
            resposta = MENSAGEM_NAO_ENCONTRADO
            fonte = "nenhuma"
            latencia_ms = (time.perf_counter() - inicio_total) * 1000.0
        else:
            if bedrock_client is None:
                bedrock_client = boto3.client("bedrock-runtime", region_name=region)

            status = "encontrado"
            fonte = f"{top['doc_id']} | {top['titulo']} | Seção: {top['secao']}"
            resposta, latencia_bedrock_ms, input_tokens, output_tokens, custo_usd = chamar_bedrock(
                pergunta=pergunta,
                trecho=top["texto"],
                bedrock_client=bedrock_client,
                model_id=model_id,
            )
            latencia_ms = latencia_bedrock_ms

    saida = formatar_saida_acessivel(pergunta, resposta, fonte, score_exibicao, status)

    if retornar_metricas:
        return {
            "saida": saida,
            "status": status,
            "fonte": fonte,
            "score": score_exibicao,
            "resposta": resposta,
            "latencia_ms": round(latencia_ms, 2),
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "custo_usd": custo_usd,
        }

    return saida


def executar_comparativo(bucket, region, model_id, caminho_gabarito, salvar_json=None):
    df_corpus = carregar_corpus_s3(bucket=bucket, region=region)
    df_chunks = criar_chunks(df_corpus)
    vetorizador, matriz_chunks = indexar_tfidf(df_chunks)
    bedrock_client = boto3.client("bedrock-runtime", region_name=region)

    df_gabarito = pd.read_csv(caminho_gabarito, encoding="utf-8")
    resultados = []

    for _, linha in df_gabarito.iterrows():
        pid = linha["pergunta_id"]
        pergunta = linha["pergunta"]
        doc_esperado = linha["doc_esperado"]

        ext = responder_extrativo(
            pergunta=pergunta,
            threshold=DEFAULT_THRESHOLD,
            apenas_vigentes=True,
            df_chunks=df_chunks,
            vetorizador=vetorizador,
            matriz_chunks=matriz_chunks,
        )
        ger = responder(
            pergunta=pergunta,
            threshold=DEFAULT_THRESHOLD,
            apenas_vigentes=True,
            df_chunks=df_chunks,
            vetorizador=vetorizador,
            matriz_chunks=matriz_chunks,
            bedrock_client=bedrock_client,
            model_id=model_id,
            region=region,
            retornar_metricas=True,
        )

        resultados.append({
            "pergunta_id": pid,
            "pergunta": pergunta,
            "doc_esperado": doc_esperado,
            "extrativo": ext,
            "gerado": ger,
        })

    custo_total = sum(r["gerado"]["custo_usd"] for r in resultados)
    tokens_in_total = sum(r["gerado"]["input_tokens"] for r in resultados)
    tokens_out_total = sum(r["gerado"]["output_tokens"] for r in resultados)

    resumo = {
        "bucket": bucket,
        "region": region,
        "model_id": model_id,
        "threshold": DEFAULT_THRESHOLD,
        "total_perguntas": len(resultados),
        "tokens_entrada_total": tokens_in_total,
        "tokens_saida_total": tokens_out_total,
        "custo_total_usd": custo_total,
        "resultados": resultados,
    }

    if salvar_json:
        Path(salvar_json).write_text(
            json.dumps(resumo, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    for item in resultados:
        print(f"=== {item['pergunta_id']} (EXTRATIVO) ===")
        print(item["extrativo"]["saida"])
        print()
        print(f"=== {item['pergunta_id']} (GERADO - {model_id}) ===")
        print(item["gerado"]["saida"])
        print(
            f"METRICAS: latencia_ms={item['gerado']['latencia_ms']} | "
            f"input_tokens={item['gerado']['input_tokens']} | "
            f"output_tokens={item['gerado']['output_tokens']} | "
            f"custo_usd={item['gerado']['custo_usd']:.8f}"
        )
        print()

    print(
        f"RESUMO TOTAL: perguntas={len(resultados)} | "
        f"tokens_in={tokens_in_total} | tokens_out={tokens_out_total} | "
        f"custo_total_usd={custo_total:.8f}"
    )


def main():
    gabarito_padrao = str(
        Path(__file__).resolve().parents[2] / "hr-policy-rag-assistant" / "perguntas_gabarito.csv"
    )
    parser = argparse.ArgumentParser()
    parser.add_argument("--bucket", default=DEFAULT_BUCKET)
    parser.add_argument("--region", default=DEFAULT_REGION)
    parser.add_argument("--model-id", default=DEFAULT_MODEL_ID)
    parser.add_argument("--gabarito", default=gabarito_padrao)
    parser.add_argument("--salvar-json", default=None)
    args = parser.parse_args()

    executar_comparativo(
        bucket=args.bucket,
        region=args.region,
        model_id=args.model_id,
        caminho_gabarito=args.gabarito,
        salvar_json=args.salvar_json,
    )


if __name__ == "__main__":
    main()
