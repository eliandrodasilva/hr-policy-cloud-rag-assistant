# Evidências de Execução — Desafio 1: Do Dado ao Assistente na Nuvem

## Parte 0: Setup

### Bucket S3 e Zonas do Data Lake
- **Região AWS:** `us-east-1` (Estados Unidos — Norte da Virgínia)
- **Bucket S3:** `air-fellowship-d1-eliandro`
- **Prefixos (zonas):**
  - `raw/` (dado original — `metadados.csv` e os 12 arquivos Markdown do corpus)
  - `trusted/` (dado validado em formato Parquet para consulta via Glue/Athena)
  - `refined/` (manifestos de controle de ingestão e saídas de consultas/consumo)
- **Acesso público:** Bloqueado (*Block all public access* ativado).

### Role e Política IAM Mínima (Menor Privilégio)
- **Role IAM:** `horizonte-lambda-ingestao-role` (serviço confiável: `lambda.amazonaws.com`)
- **Política IAM anexada (única):** `horizonte-lambda-ingestao-policy` (arquivo versionado em `infra/iam-lambda-least-privilege-policy.json`; `<ACCOUNT_ID>` substituído pelo ID da conta no console).

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadRawZoneObjects",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject"
      ],
      "Resource": "arn:aws:s3:::air-fellowship-d1-eliandro/raw/*"
    },
    {
      "Sid": "ManageIdempotencyManifest",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Resource": "arn:aws:s3:::air-fellowship-d1-eliandro/refined/ingestao/*"
    },
    {
      "Sid": "ListIdempotencyPrefixOnly",
      "Effect": "Allow",
      "Action": [
        "s3:ListBucket"
      ],
      "Resource": "arn:aws:s3:::air-fellowship-d1-eliandro",
      "Condition": {
        "StringLike": {
          "s3:prefix": [
            "refined/ingestao/*"
          ]
        }
      }
    },
    {
      "Sid": "WriteLambdaCloudWatchLogs",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup"
      ],
      "Resource": "arn:aws:logs:us-east-1:<ACCOUNT_ID>:log-group:/aws/lambda/horizonte-ingestao-raw"
    },
    {
      "Sid": "WriteLambdaLogStreamsAndEvents",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:us-east-1:<ACCOUNT_ID>:log-group:/aws/lambda/horizonte-ingestao-raw:*"
    }
  ]
}
```

### Justificativa de Cada Permissão

| Ação IAM | Recurso | Justificativa |
| :--- | :--- | :--- |
| `s3:GetObject` | `arn:aws:s3:::air-fellowship-d1-eliandro/raw/*` | Permite à Lambda ler metadados/conteúdo apenas dos objetos recebidos na zona `raw/` (no S3, `GetObject` também autoriza `HeadObject`). |
| `s3:GetObject` e `s3:PutObject` | `arn:aws:s3:::air-fellowship-d1-eliandro/refined/ingestao/*` | Permite consultar e gravar o arquivo de manifesto de controle por objeto para garantir reprocessamento idempotente sem duplicação. |
| `s3:ListBucket` (com condição `s3:prefix: refined/ingestao/*`) | `arn:aws:s3:::air-fellowship-d1-eliandro` | Permite verificar a existência do manifesto apenas dentro do prefixo de controle, sem expor a listagem de `raw/` ou `trusted/`. |
| `logs:CreateLogGroup` | `arn:aws:logs:us-east-1:<ACCOUNT_ID>:log-group:/aws/lambda/horizonte-ingestao-raw` | Permite criar o grupo de logs exclusivo desta função Lambda no CloudWatch Logs. |
| `logs:CreateLogStream` e `logs:PutLogEvents` | `arn:aws:logs:us-east-1:<ACCOUNT_ID>:log-group:/aws/lambda/horizonte-ingestao-raw:*` | Permite registrar os logs de execução apenas nos streams do grupo de logs desta função. |

### Teste de Acesso Negado (IAM Policy Simulator)
- **Identidade testada:** `horizonte-lambda-ingestao-role` (com `horizonte-lambda-ingestao-policy` anexada).
- **Ferramenta:** Simulador de políticas do IAM (Console AWS, `us-east-1`).

| Serviço | Ação testada | Recurso | Estado | Detalhe registrado |
| :--- | :--- | :--- | :--- | :--- |
| S3 | `s3:DeleteObject` | `*` | Negado | Negação implícita devido à ausência de correspondência de declarações. |
| S3 | `s3:ListAllMyBuckets` | `*` | Negado | Negação implícita devido à ausência de correspondência de declarações. |

- **Conclusão do teste:** A role bloqueia por padrão (negação implícita) ações destrutivas (`DeleteObject`) e de descoberta global da conta (`ListAllMyBuckets`), comprovando a aplicação do princípio de menor privilégio.

## Parte 1: Ingestão por evento

(pendente)

## Parte 2: Catálogo e consultas

(pendente)

## Parte 3: Qualidade e reconciliação

(pendente)

## Parte 4: Assistente no Bedrock

(pendente)

## Parte 5: Custo e operação

(pendente)
