import argparse
import json
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

DEFAULT_BUCKET = "air-fellowship-d1-eliandro"
DEFAULT_REGION = "us-east-1"
CRAWLER_NAME = "horizonte-trusted-crawler"
GLUE_POLICY_NAME = "horizonte-glue-policy"
ATHENA_RESULTS_PREFIX = "refined/athena-results/"
LAMBDA_LOG_GROUP = "/aws/lambda/horizonte-ingestao-raw"
GLUE_LOG_GROUPS = [
    "/aws-glue/crawlers",
    "/aws-glue/python-jobs/output",
    "/aws-glue/python-jobs/error",
]


def remover_crawler(glue_client, crawler_name):
    try:
        glue_client.delete_crawler(Name=crawler_name)
        return {"recurso": crawler_name, "status": "removido"}
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") == "EntityNotFoundException":
            return {"recurso": crawler_name, "status": "ja_removido"}
        raise


def reduzir_politica_glue(iam_client, account_id, policy_name, caminho_json):
    policy_arn = f"arn:aws:iam::{account_id}:policy/{policy_name}"
    documento_texto = Path(caminho_json).read_text(encoding="utf-8")
    documento_texto = documento_texto.replace("<ID_DA_MINHA_CONTA>", account_id)
    documento_texto = documento_texto.replace("<ACCOUNT_ID>", account_id)

    versoes = iam_client.list_policy_versions(PolicyArn=policy_arn).get("Versions", [])
    nao_padrao = [v for v in versoes if not v.get("IsDefaultVersion")]
    if len(versoes) >= 5 and nao_padrao:
        mais_antiga = sorted(nao_padrao, key=lambda v: v["CreateDate"])[0]
        iam_client.delete_policy_version(
            PolicyArn=policy_arn,
            VersionId=mais_antiga["VersionId"],
        )

    nova = iam_client.create_policy_version(
        PolicyArn=policy_arn,
        PolicyDocument=documento_texto,
        SetAsDefault=True,
    )
    return {
        "recurso": policy_name,
        "status": "reduzida",
        "nova_versao": nova["PolicyVersion"]["VersionId"],
        "permissoes_removidas": [
            "glue:* (GlueCatalogScopedDatabase)",
            "logs:* em /aws-glue/crawlers*",
        ],
    }


def limpar_resultados_athena(s3_client, bucket, prefix):
    removidos = []
    paginator = s3_client.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        chaves = [
            obj["Key"]
            for obj in page.get("Contents", [])
            if obj["Key"] != prefix
        ]
        if chaves:
            s3_client.delete_objects(
                Bucket=bucket,
                Delete={"Objects": [{"Key": k} for k in chaves]},
            )
            removidos.extend(chaves)
    return {
        "recurso": f"s3://{bucket}/{prefix}",
        "objetos_removidos": len(removidos),
        "status": "limpo" if removidos else "ja_vazio",
    }


def gerenciar_logs_cloudwatch(logs_client, glue_log_groups, lambda_log_group):
    grupos_removidos = []
    for lg in glue_log_groups:
        try:
            logs_client.delete_log_group(logGroupName=lg)
            grupos_removidos.append({"log_group": lg, "status": "removido"})
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ResourceNotFoundException":
                grupos_removidos.append({"log_group": lg, "status": "nao_encontrado"})
            else:
                raise

    retencao_lambda = {"log_group": lambda_log_group, "status": "nao_encontrado"}
    try:
        logs_client.put_retention_policy(
            logGroupName=lambda_log_group,
            retentionInDays=7,
        )
        retencao_lambda = {
            "log_group": lambda_log_group,
            "status": "retencao_ajustada",
            "retencao_dias": 7,
        }
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") != "ResourceNotFoundException":
            raise

    return {
        "glue_log_groups": grupos_removidos,
        "lambda_log_group": retencao_lambda,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bucket", default=DEFAULT_BUCKET)
    parser.add_argument("--region", default=DEFAULT_REGION)
    parser.add_argument("--salvar-json", default=None)
    args = parser.parse_args()

    sts_client = boto3.client("sts", region_name=args.region)
    account_id = sts_client.get_caller_identity()["Account"]

    glue_client = boto3.client("glue", region_name=args.region)
    iam_client = boto3.client("iam", region_name=args.region)
    s3_client = boto3.client("s3", region_name=args.region)
    logs_client = boto3.client("logs", region_name=args.region)

    caminho_policy = (
        Path(__file__).resolve().parents[1] / "infra" / "iam-glue-policy.json"
    )

    relatorio = {
        "region": args.region,
        "bucket": args.bucket,
        "crawler": remover_crawler(glue_client, CRAWLER_NAME),
        "politica_iam_glue": reduzir_politica_glue(
            iam_client, account_id, GLUE_POLICY_NAME, caminho_policy
        ),
        "athena_results_s3": limpar_resultados_athena(
            s3_client, args.bucket, ATHENA_RESULTS_PREFIX
        ),
        "cloudwatch_logs": gerenciar_logs_cloudwatch(
            logs_client, GLUE_LOG_GROUPS, LAMBDA_LOG_GROUP
        ),
    }

    saida = json.dumps(relatorio, ensure_ascii=False, indent=2)
    print(saida)

    if args.salvar_json:
        Path(args.salvar_json).write_text(saida, encoding="utf-8")


if __name__ == "__main__":
    main()
