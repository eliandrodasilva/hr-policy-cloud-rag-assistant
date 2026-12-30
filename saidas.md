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

### Pipeline de Transformação (AWS Glue Python Shell) e Catálogo (Glue Data Catalog)
- **Processamento ETL:** AWS Glue Python Shell, executado com a role mínima `horizonte-glue-role` (`infra/iam-glue-policy.json`). Script em `src/etl_trusted.py`.
- **Arquivos Parquet gerados na zona `trusted/`:**
  - `s3://air-fellowship-d1-eliandro/trusted/documentos/documentos.parquet` (12 registros)
  - `s3://air-fellowship-d1-eliandro/trusted/chunks/status=vigente/chunks.parquet` (43 registros)
  - `s3://air-fellowship-d1-eliandro/trusted/chunks/status=revogada/chunks.parquet` (3 registros)
- **Catalogação:** Database `horizonte_tech_db` no AWS Glue Data Catalog, populado por 1 única execução sob demanda do crawler `horizonte-trusted-crawler` sobre `s3://air-fellowship-d1-eliandro/trusted/`.

### Nomes das Tabelas e Esquemas (`DESCRIBE` no Athena)

**Tabela `horizonte_tech_db.documentos`:**

| Coluna | Tipo | Papel |
| :--- | :--- | :--- |
| `doc_id` | `string` | Coluna de dados |
| `titulo` | `string` | Coluna de dados |
| `area_responsavel` | `string` | Coluna de dados |
| `vigencia_inicio` | `string` | Coluna de dados |
| `versao` | `string` | Coluna de dados |
| `status` | `string` | Coluna de dados |
| `arquivo` | `string` | Coluna de dados |

**Tabela `horizonte_tech_db.chunks`:**

| Coluna | Tipo | Papel |
| :--- | :--- | :--- |
| `doc_id` | `string` | Coluna de dados |
| `secao` | `string` | Coluna de dados |
| `texto` | `string` | Coluna de dados |
| `status` | `string` | Chave de partição (`Partition Information`) |

### Consultas Executadas no Amazon Athena (v3)

#### Consulta 1 — Contagem de seções por documento (`JOIN documentos` x `chunks`)
- **Dados verificados:** `1.86 KB` | **Tempo de execução:** `2.231 s` | **Linhas retornadas:** `12`

```sql
SELECT
    d.doc_id,
    d.titulo,
    d.status,
    COUNT(c.secao) AS total_secoes
FROM horizonte_tech_db.documentos d
JOIN horizonte_tech_db.chunks c
    ON d.doc_id = c.doc_id
GROUP BY d.doc_id, d.titulo, d.status
ORDER BY d.doc_id;
```

| doc_id | titulo | status | total_secoes |
| :--- | :--- | :--- | :---: |
| FAQ-001 | Perguntas Frequentes de Novos Colaboradores | vigente | 6 |
| POL-001 | Política de Onboarding | vigente | 3 |
| POL-002 | Política de Férias | vigente | 4 |
| POL-003 | Política de Benefícios | vigente | 4 |
| POL-004 | Política de Home Office (versão 1) | revogada | 3 |
| POL-005 | Política de Trabalho Híbrido (versão 2) | vigente | 3 |
| POL-006 | Política de Reembolso de Despesas | vigente | 4 |
| POL-007 | Política de Avaliação de Desempenho | vigente | 4 |
| POL-008 | Política de Desligamento | vigente | 4 |
| POL-009 | Política de Segurança da Informação | vigente | 4 |
| POL-010 | Política de Treinamento e Desenvolvimento | vigente | 3 |
| POL-011 | Código de Conduta e Canal de Denúncias | vigente | 4 |

#### Consulta 2 — Documentos e seções vigentes por área responsável (`JOIN`)
- **Dados verificados:** `1.28 KB` | **Tempo de execução:** `690 ms` | **Linhas retornadas:** `4`

```sql
SELECT
    d.area_responsavel,
    COUNT(DISTINCT d.doc_id) AS total_documentos,
    COUNT(c.secao) AS total_secoes
FROM horizonte_tech_db.documentos d
JOIN horizonte_tech_db.chunks c
    ON d.doc_id = c.doc_id
WHERE c.status = 'vigente'
GROUP BY d.area_responsavel
ORDER BY total_secoes DESC;
```

| area_responsavel | total_documentos | total_secoes |
| :--- | :---: | :---: |
| Pessoas e Cultura | 8 | 31 |
| Segurança da Informação | 1 | 4 |
| Compliance | 1 | 4 |
| Financeiro | 1 | 4 |

#### Consulta 3 — Busca de chunks por palavras-chave (`reembolso` ou `férias`)
- **Dados verificados:** `5.53 KB` | **Tempo de execução:** `621 ms` | **Linhas retornadas:** `6`

```sql
SELECT
    doc_id,
    secao,
    status
FROM horizonte_tech_db.chunks
WHERE LOWER(texto) LIKE '%reembolso%'
   OR LOWER(texto) LIKE '%férias%'
ORDER BY doc_id, secao;
```

| doc_id | secao | status |
| :--- | :--- | :--- |
| POL-002 | Como solicitar | vigente |
| POL-002 | Direito a férias | vigente |
| POL-002 | Fracionamento | vigente |
| POL-002 | Venda de dias | vigente |
| POL-006 | Pagamento | vigente |
| POL-010 | Certificações | vigente |

### Experimento de Particionamento (Com e Sem Filtro `status`)

**Consulta sem filtro de partição:**
```sql
SELECT doc_id, secao, texto
FROM horizonte_tech_db.chunks
ORDER BY doc_id, secao;
```

**Consulta com filtro de partição:**
```sql
SELECT doc_id, secao, texto
FROM horizonte_tech_db.chunks
WHERE status = 'vigente'
ORDER BY doc_id, secao;
```

| Cenário | Linhas retornadas | Dados verificados (Athena) | Tempo de execução |
| :--- | :---: | :---: | :---: |
| Sem filtro de partição | 46 | 5.74 KB | 659 ms |
| Com filtro `WHERE status = 'vigente'` | 43 | 4.95 KB | 576 ms |
| Diferença (economia medida) | -3 linhas (POL-004 ignorada) | -0.79 KB (-13,8%) | -83 ms (-12,6%) |

**Justificativa da coluna de partição pelo padrão de consulta:**
O padrão principal de acesso da Horizonte Tech, tanto no assistente de perguntas e respostas quanto em relatórios operacionais, consulta exclusivamente políticas **vigentes** (`status = 'vigente'`), excluindo documentos revogados como a `POL-004`. Particionar `chunks` por `status` permite ao Athena aplicar *partition pruning* (poda de partição), ignorando completamente os objetos em `trusted/chunks/status=revogada/`. Mesmo no corpus reduzido de 12 documentos, a poda já reduziu os dados varridos em 13,8% (de 5.74 KB para 4.95 KB), em produção, à medida que versões históricas revogadas se acumulam ao longo dos anos, essa escolha evita crescimento linear do custo de varredura no Athena.

## Parte 3: Qualidade e reconciliação

### Verificações de Qualidade sobre a Zona `trusted/` (Athena + Validador Python)

Consultas versionadas em `sql/qualidade_reconciliacao.sql` e validador em `src/qualidade_reconciliacao.py`.

#### 1. Contagem de registros

| Tabela | Esperado | Encontrado | Resultado |
| :--- | :---: | :---: | :--- |
| `documentos` | 12 | 12 | Aprovado |
| `chunks` | 46 | 46 | Aprovado |

#### 2. Valores nulos ou vazios (`NULL` ou `TRIM(col) = ''`)

| Tabela | Colunas verificadas | Nulos/vazios encontrados | Resultado |
| :--- | :--- | :---: | :--- |
| `documentos` | `doc_id`, `titulo`, `area_responsavel`, `vigencia_inicio`, `versao`, `status`, `arquivo` | 0 em todas as 7 colunas | Aprovado |
| `chunks` | `doc_id`, `secao`, `texto`, `status` | 0 em todas as 4 colunas | Aprovado |

#### 3. Duplicidade

| Verificação | Chave avaliada | Duplicados encontrados | Resultado |
| :--- | :--- | :---: | :--- |
| `documentos_duplicados` | `doc_id` | 0 | Aprovado |
| `chunks_duplicados` | `(doc_id, secao)` | 0 | Aprovado |

#### 4. Schema (colunas, tipos e domínio via `information_schema.columns`)

| Tabela | Coluna | Tipo encontrado | Extra |
| :--- | :--- | :--- | :--- |
| `chunks` | `doc_id` | `varchar` | - |
| `chunks` | `secao` | `varchar` | - |
| `chunks` | `texto` | `varchar` | - |
| `chunks` | `status` | `varchar` | `partition key` |
| `documentos` | `doc_id` | `varchar` | - |
| `documentos` | `titulo` | `varchar` | - |
| `documentos` | `area_responsavel` | `varchar` | - |
| `documentos` | `vigencia_inicio` | `varchar` | divergência de tipo (esperado: `date`) |
| `documentos` | `versao` | `varchar` | - |
| `documentos` | `status` | `varchar` | - |
| `documentos` | `arquivo` | `varchar` | - |

### Falha de Qualidade Detectada e Tratamento Aplicado
- **Falha detectada:** Na verificação de schema (`information_schema.columns` e `src/qualidade_reconciliacao.py`), a coluna `vigencia_inicio` da tabela `documentos` foi armazenada e catalogada como `varchar` (`string`) em vez do tipo temporal `date`, pois o ETL leu `metadados.csv` com `dtype=string` para evitar coerção implícita de versão (`2.0`).
- **Risco:** Consultas analíticas com ordenação ou comparação temporal ficariam dependentes de comparação lexicográfica de texto, sem garantia de que todas as datas respeitam o formato ISO `YYYY-MM-DD`.
- **Tratamento aplicado e validado:** Adicionada validação explícita de conversão temporal via `TRY_CAST(vigencia_inicio AS DATE)` no Athena (`sql/qualidade_reconciliacao.sql`) e `pd.to_datetime(..., format="%Y-%m-%d", errors="coerce")` no validador Python (`src/qualidade_reconciliacao.py`), junto à verificação do domínio estrito de `status` (`vigente`, `revogada`).
- **Resultado pós-tratamento (Athena):** `total_documentos = 12`, `datas_invalidas = 0`, `status_fora_dominio = 0` (estado: aprovado após tratamento).

### Tabela de Reconciliação `raw` x `trusted`

| doc_id | Arquivo (`raw/`) | Status | Seções na `raw` | Seções na `trusted` | Diferença | Explicação |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| FAQ-001 | `FAQ-001_perguntas_frequentes.md` | vigente | 6 | 6 | 0 | Reconciliado integralmente |
| POL-001 | `POL-001_onboarding.md` | vigente | 3 | 3 | 0 | Reconciliado integralmente |
| POL-002 | `POL-002_ferias.md` | vigente | 4 | 4 | 0 | Reconciliado integralmente |
| POL-003 | `POL-003_beneficios.md` | vigente | 4 | 4 | 0 | Reconciliado integralmente |
| POL-004 | `POL-004_home_office_v1_REVOGADA.md` | revogada | 3 | 3 | 0 | Reconciliado integralmente (partição `status=revogada`) |
| POL-005 | `POL-005_trabalho_hibrido_v2.md` | vigente | 3 | 3 | 0 | Reconciliado integralmente |
| POL-006 | `POL-006_reembolso.md` | vigente | 4 | 4 | 0 | Reconciliado integralmente |
| POL-007 | `POL-007_avaliacao_desempenho.md` | vigente | 4 | 4 | 0 | Reconciliado integralmente |
| POL-008 | `POL-008_desligamento.md` | vigente | 4 | 4 | 0 | Reconciliado integralmente |
| POL-009 | `POL-009_seguranca_informacao.md` | vigente | 4 | 4 | 0 | Reconciliado integralmente |
| POL-010 | `POL-010_treinamento.md` | vigente | 3 | 3 | 0 | Reconciliado integralmente |
| POL-011 | `POL-011_codigo_conduta.md` | vigente | 4 | 4 | 0 | Reconciliado integralmente |
| **Total** | **12 documentos** | **11 vigentes / 1 revogada** | **46** | **46** | **0** | **100% reconciliado (12/12 docs e 46/46 seções)** |

**Nota de reconciliação:** Os cabeçalhos administrativos no topo de cada arquivo Markdown (`# <doc_id> <titulo>` e a linha de metadados de empresa/área/vigência/versão) não constituem seções de conteúdo (`## `) e são descartados propositalmente na geração de `chunks`, pois já estão estruturados na tabela `documentos`. Por isso a contagem de 46 seções na `raw` coincide exatamente com os 46 registros na `trusted`.

## Parte 4: Assistente no Bedrock

(pendente)

## Parte 5: Custo e operação

(pendente)
