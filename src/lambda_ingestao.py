import json
import logging
from datetime import datetime, timezone
from urllib.parse import unquote_plus

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3_client = boto3.client("s3")

MANIFEST_PREFIX = "refined/ingestao/"


def build_manifest_key(raw_key):
    relative_name = raw_key[4:] if raw_key.startswith("raw/") else raw_key
    safe_name = relative_name.replace("/", "__")
    return f"{MANIFEST_PREFIX}{safe_name}.json"


def load_existing_manifest(bucket, manifest_key):
    try:
        response = s3_client.get_object(Bucket=bucket, Key=manifest_key)
        return json.loads(response["Body"].read().decode("utf-8"))
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code", "")
        if error_code in ("NoSuchKey", "404"):
            return None
        raise


def lambda_handler(event, context):
    resultados = []

    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        raw_key = unquote_plus(record["s3"]["object"]["key"])
        event_time = record.get("eventTime") or datetime.now(timezone.utc).isoformat()

        if raw_key.endswith("/"):
            continue

        obj = record["s3"]["object"]
        size = obj.get("size")
        etag = obj.get("eTag", "").strip('"')

        if size is None or not etag:
            head = s3_client.head_object(Bucket=bucket, Key=raw_key)
            size = head["ContentLength"]
            etag = head["ETag"].strip('"')

        manifest_key = build_manifest_key(raw_key)
        existente = load_existing_manifest(bucket, manifest_key)
        agora_utc = datetime.now(timezone.utc).isoformat()

        if existente is not None and existente.get("etag") == etag:
            log_entry = {
                "acao": "ignorado_idempotente",
                "duplicado": False,
                "bucket": bucket,
                "arquivo": raw_key,
                "tamanho_bytes": size,
                "etag": etag,
                "data_hora_evento": event_time,
                "processado_em_utc": agora_utc,
                "manifesto_chave": manifest_key,
                "primeira_ingestao_utc": existente.get("primeira_ingestao_utc"),
            }
            logger.info(json.dumps(log_entry, ensure_ascii=False))
            resultados.append(log_entry)
            continue

        acao = "atualizado" if existente is not None else "registrado"
        primeira_ingestao = (
            existente.get("primeira_ingestao_utc", agora_utc)
            if existente is not None
            else agora_utc
        )

        manifesto = {
            "bucket": bucket,
            "arquivo": raw_key,
            "tamanho_bytes": size,
            "etag": etag,
            "data_hora_evento": event_time,
            "primeira_ingestao_utc": primeira_ingestao,
            "ultima_atualizacao_utc": agora_utc,
            "status": acao,
        }

        s3_client.put_object(
            Bucket=bucket,
            Key=manifest_key,
            Body=json.dumps(manifesto, ensure_ascii=False, indent=2).encode("utf-8"),
            ContentType="application/json",
        )

        log_entry = {
            "acao": acao,
            "duplicado": False,
            "bucket": bucket,
            "arquivo": raw_key,
            "tamanho_bytes": size,
            "etag": etag,
            "data_hora_evento": event_time,
            "processado_em_utc": agora_utc,
            "manifesto_chave": manifest_key,
        }
        logger.info(json.dumps(log_entry, ensure_ascii=False))
        resultados.append(log_entry)

    return {
        "statusCode": 200,
        "body": json.dumps({"processados": len(resultados), "registros": resultados}, ensure_ascii=False),
    }
