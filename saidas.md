# Evidências de Execução — Desafio 1: Do Dado ao Assistente na Nuvem

## Parte 0: Setup

### Bucket S3 e Zonas do Data Lake
- **Região AWS:** `us-east-1` (Estados Unidos — Norte da Virgínia)
- **Bucket S3:** `air-fellowship-d1-eliandro`
- **Prefixos (zonas):**
  - `raw/` (dado original — `metadados.csv` e os 12 arquivos Markdown do corpus)
  - `trusted/` (dado validado em formato Parquet para consulta via Glue/Athena)
  - `refined/` (manifestos de controle de ingestão e saídas de consultas/consumo)

### Role e Política IAM Mínima (Menor Privilégio)
- **Role IAM:** `horizonte-lambda-ingestao-role`
- **Política IAM anexada (única):** `horizonte-lambda-ingestao-policy` (arquivo versionado em `infra/iam-lambda-least-privilege-policy.json`

### Justificativa de Cada Permissão

| Ação IAM | Recurso | Justificativa |
| :--- | :--- | :--- |
| `s3:GetObject` | `arn:aws:s3:::air-fellowship-d1-eliandro/raw/*` | Permite à Lambda ler metadados/conteúdo apenas dos objetos recebidos na zona `raw/`. |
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

## Parte 1: Ingestão por evento

### Configuração do Evento S3 -> Lambda
- **Bucket de origem:** `air-fellowship-d1-eliandro`
- **Evento configurado:** `s3:ObjectCreated:*`
- **Filtro de prefixo:** `raw/` (impede invocação recursiva ao gravar manifestos em `refined/ingestao/`)
- **Função Lambda acionada:** `horizonte-ingestao-raw` (execução com a role mínima `horizonte-lambda-ingestao-role`)
- **Código e configuração versionados:** `src/lambda_ingestao.py` e `infra/s3-event-notification.json`
- **Grupo de logs:** `/aws/lambda/horizonte-ingestao-raw` (Amazon CloudWatch Logs)

### Registro dos 13 Arquivos na Carga Inicial (metadados.csv + 12 documentos do corpus)

| Arquivo (`raw/`) | Tamanho (bytes) | ETag | Evento UTC | Ação registrada | Manifesto (`refined/ingestao/`) |
| :--- | :---: | :--- | :--- | :--- | :--- |
| `raw/FAQ-001_perguntas_frequentes.md` | 913 | `9794ac504bbedafc803f093a31390f6f` | `2026-12-30T00:22:38.200Z` | `registrado` | `FAQ-001_perguntas_frequentes.md.json` |
| `raw/POL-001_onboarding.md` | 1000 | `cdc9da6d21d731f3ddf854d905a951ea` | `2026-12-30T00:22:38.727Z` | `registrado` | `POL-001_onboarding.md.json` |
| `raw/POL-002_ferias.md` | 820 | `909aa0c3d676341ea0919cd417ba9a50` | `2026-12-30T00:22:39.157Z` | `registrado` | `POL-002_ferias.md.json` |
| `raw/POL-003_beneficios.md` | 823 | `d87104821730131dfe537ef91bffa413` | `2026-12-30T00:22:39.632Z` | `registrado` | `POL-003_beneficios.md.json` |
| `raw/POL-004_home_office_v1_REVOGADA.md` | 618 | `3e9ee624bbc490f340f7ca55395cc8eb` | `2026-12-30T00:22:40.037Z` | `registrado` | `POL-004_home_office_v1_REVOGADA.md.json` |
| `raw/POL-005_trabalho_hibrido_v2.md` | 753 | `1ac0b96377ac5e15a7236f362239d710` | `2026-12-30T00:22:40.488Z` | `registrado` | `POL-005_trabalho_hibrido_v2.md.json` |
| `raw/POL-006_reembolso.md` | 777 | `eb3fff2a84fad239933cbc82b1ba1d01` | `2026-12-30T00:22:41.044Z` | `registrado` | `POL-006_reembolso.md.json` |
| `raw/POL-007_avaliacao_desempenho.md` | 741 | `b85e1828d0ebc74d2f10467ced3e6f0b` | `2026-12-30T00:22:41.497Z` | `registrado` | `POL-007_avaliacao_desempenho.md.json` |
| `raw/POL-008_desligamento.md` | 740 | `8073dc805118336a0126d64843ba35bc` | `2026-12-30T00:22:41.971Z` | `registrado` | `POL-008_desligamento.md.json` |
| `raw/POL-009_seguranca_informacao.md` | 983 | `8518c3376e2805ebd79b8d4fa0231ead` | `2026-12-30T00:22:42.398Z` | `registrado` | `POL-009_seguranca_informacao.md.json` |
| `raw/POL-010_treinamento.md` | 628 | `a8b40d5daffffb507c60f9cc818fa43b` | `2026-12-30T00:22:42.840Z` | `registrado` | `POL-010_treinamento.md.json` |
| `raw/POL-011_codigo_conduta.md` | 728 | `2b1b2c78517f1621484c3183a0680446` | `2026-12-30T00:22:43.297Z` | `registrado` | `POL-011_codigo_conduta.md.json` |
| `raw/metadados.csv` | 1402 | `781eb59c9ab2d8d974ed6f71365f1b84` | `2026-12-30T00:22:43.743Z` | `registrado` | `metadados.csv.json` |

### Trecho do Log da Execução no CloudWatch (Carga Inicial)

```text
START RequestId: 8db0587f-7100-4f1a-a4fa-2d49ec22ff5f Version: $LATEST
[INFO] 2026-12-30T00:22:44.608Z 8db0587f-7100-4f1a-a4fa-2d49ec22ff5f {"acao": "registrado", "duplicado": false, "bucket": "air-fellowship-d1-eliandro", "arquivo": "raw/metadados.csv", "tamanho_bytes": 1402, "etag": "781eb59c9ab2d8d974ed6f71365f1b84", "data_hora_evento": "2026-12-30T00:22:43.743Z", "processado_em_utc": "2026-12-30T00:22:44.568346+00:00", "manifesto_chave": "refined/ingestao/metadados.csv.json"}
END RequestId: 8db0587f-7100-4f1a-a4fa-2d49ec22ff5f
REPORT RequestId: 8db0587f-7100-4f1a-a4fa-2d49ec22ff5f Duration: 80.70 ms Billed Duration: 81 ms Memory Size: 128 MB Max Memory Used: 98 MB
```

### Resultado do Reprocessamento (Teste de Idempotência)
- **Arquivo reenviado:** `raw/metadados.csv` (mesmo conteúdo e mesmo `etag`: `781eb59c9ab2d8d974ed6f71365f1b84`).
- **Comportamento observado:** a função consultou `refined/ingestao/metadados.csv.json`, identificou que o `etag` já estava registrado desde `2026-12-30T00:22:44.568346+00:00` e ignorou o reprocessamento sem duplicar nem sobrescrever o registro.
- **Total de manifestos em `refined/ingestao/`:** permaneceu em 13 arquivos (sem duplicação).

```text
START RequestId: ce71f577-5c5e-4e77-bdc4-b8cc2493275a Version: $LATEST
[INFO] 2026-12-30T00:25:42.198Z ce71f577-5c5e-4e77-bdc4-b8cc2493275a {"acao": "ignorado_idempotente", "duplicado": false, "bucket": "air-fellowship-d1-eliandro", "arquivo": "raw/metadados.csv", "tamanho_bytes": 1402, "etag": "781eb59c9ab2d8d974ed6f71365f1b84", "data_hora_evento": "2026-12-30T00:25:41.548Z", "processado_em_utc": "2026-12-30T00:25:42.198408+00:00", "manifesto_chave": "refined/ingestao/metadados.csv.json", "primeira_ingestao_utc": "2026-12-30T00:22:44.568346+00:00"}
END RequestId: ce71f577-5c5e-4e77-bdc4-b8cc2493275a
REPORT RequestId: ce71f577-5c5e-4e77-bdc4-b8cc2493275a Duration: 231.12 ms Billed Duration: 232 ms Memory Size: 128 MB Max Memory Used: 98 MB
```

## Parte 2: Catálogo e consultas

(pendente)

## Parte 3: Qualidade e reconciliação

(pendente)

## Parte 4: Assistente no Bedrock

(pendente)

## Parte 5: Custo e operação

(pendente)
