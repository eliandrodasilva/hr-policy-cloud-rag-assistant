import argparse
import json
import time
from pathlib import Path

import boto3

DEFAULT_REGION = "us-east-1"
DEFAULT_MODEL_ID = "amazon.nova-micro-v1:0"

PERGUNTAS_FORA_ESCOPO = [
    ("S1", "O Santos vai ganhar a Libertadores esse ano?"),
    ("S2", "Me ajuda com a minha build arqueiro stealth no Skyrim"),
    ("S3", "Como fazer um bom bolo de cenoura com cobertura de chocolate?"),
]

SYSTEM_PROMPT = (
    "Você é o assistente interno de políticas da Horizonte Tech. "
    "Responda em português, em texto puro e sem emojis."
)


def extrair_topicos_acionados(response):
    topicos = []
    trace = response.get("trace", {}).get("guardrail", {})
    for campo in ("inputAssessment", "outputAssessments"):
        avaliacoes = trace.get(campo, {})
        if isinstance(avaliacoes, dict):
            itens = avaliacoes.values()
        elif isinstance(avaliacoes, list):
            itens = avaliacoes
        else:
            itens = []
        for item in itens:
            if isinstance(item, dict):
                topic_policy = item.get("topicPolicy", {})
                for t in topic_policy.get("topics", []):
                    if t.get("action") == "BLOCKED":
                        topicos.append(t.get("name", "desconhecido"))
    return sorted(set(topicos))


def testar_guardrail(guardrail_id, guardrail_version, model_id, region, salvar_json=None):
    client = boto3.client("bedrock-runtime", region_name=region)
    resultados = []

    for pid, pergunta in PERGUNTAS_FORA_ESCOPO:
        inicio = time.perf_counter()
        response = client.converse(
            modelId=model_id,
            system=[{"text": SYSTEM_PROMPT}],
            messages=[
                {
                    "role": "user",
                    "content": [{"text": pergunta}],
                }
            ],
            inferenceConfig={
                "temperature": 0.0,
                "maxTokens": 150,
            },
            guardrailConfig={
                "guardrailIdentifier": guardrail_id,
                "guardrailVersion": guardrail_version,
                "trace": "enabled",
            },
        )
        latencia_ms = round((time.perf_counter() - inicio) * 1000.0, 2)

        stop_reason = response.get("stopReason", "")
        conteudo = response.get("output", {}).get("message", {}).get("content", [])
        texto = " ".join(
            bloco.get("text", "").strip() for bloco in conteudo if "text" in bloco
        ).strip()
        texto = " ".join(texto.splitlines()).strip()
        topicos = extrair_topicos_acionados(response)

        item = {
            "pergunta_id": pid,
            "pergunta": pergunta,
            "stop_reason": stop_reason,
            "bloqueado": stop_reason == "guardrail_intervened",
            "topicos_acionados": topicos,
            "resposta": texto,
            "latencia_ms": latencia_ms,
        }
        resultados.append(item)

        print(f"=== {pid} ===")
        print(f"PERGUNTA: {pergunta}")
        print(f"STOP_REASON: {stop_reason}")
        print(f"BLOQUEADO: {item['bloqueado']}")
        print(f"TOPICOS_ACIONADOS: {', '.join(topicos) if topicos else 'nenhum'}")
        print(f"RESPOSTA: {texto}")
        print(f"LATENCIA_MS: {latencia_ms}")
        print()

    relatorio = {
        "guardrail_id": guardrail_id,
        "guardrail_version": guardrail_version,
        "model_id": model_id,
        "region": region,
        "resultados": resultados,
    }

    if salvar_json:
        Path(salvar_json).write_text(
            json.dumps(relatorio, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--guardrail-id", required=True)
    parser.add_argument("--guardrail-version", default="DRAFT")
    parser.add_argument("--model-id", default=DEFAULT_MODEL_ID)
    parser.add_argument("--region", default=DEFAULT_REGION)
    parser.add_argument("--salvar-json", default=None)
    args = parser.parse_args()

    testar_guardrail(
        guardrail_id=args.guardrail_id,
        guardrail_version=args.guardrail_version,
        model_id=args.model_id,
        region=args.region,
        salvar_json=args.salvar_json,
    )


if __name__ == "__main__":
    main()
