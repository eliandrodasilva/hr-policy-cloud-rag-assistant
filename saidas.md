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

## Parte 4: Assistente no Bedrock

### Configuração da Execução na Nuvem
- **Leitura dos dados:** direta do Amazon S3 (`s3://air-fellowship-d1-eliandro/raw/metadados.csv` e os 12 arquivos `.md` em `raw/`).
- **Função `buscar()`:** mantida inalterada.
- **Modelo do Amazon Bedrock:** `amazon.nova-micro-v1:0` (Um dos modelos mais baratos disponibilizado pela própria Amazon) na região `us-east-1` (API `converse`, `temperature = 0.0`, `maxTokens = 200`).
- **Tarifas de referência (us-east-1, On-Demand):** USD 0.000035 por 1.000 tokens de entrada e USD 0.000140 por 1.000 tokens de saída.
- **Código versionado:** `src/assistente.py`.

### Saída das 10 Perguntas — Versão Extrativa vs Versão Gerada (Bedrock)

#### P01 — Versão Extrativa
```text
PERGUNTA: Com quantos dias de antecedência devo solicitar minhas férias?
RESPOSTA: A solicitação é feita no portal de Pessoas e Cultura com antecedência mínima de 30 dias em relação ao início das férias. O gestor direto aprova ou recusa em até 5 dias úteis.
FONTE: POL-002 | Política de Férias | Seção: Como solicitar
SCORE: 0.41
STATUS: encontrado
```

#### P01 — Versão Gerada (Bedrock)
```text
PERGUNTA: Com quantos dias de antecedência devo solicitar minhas férias?
RESPOSTA: Deve solicitar suas férias com antecedência mínima de 30 dias em relação ao início das férias.
FONTE: POL-002 | Política de Férias | Seção: Como solicitar
SCORE: 0.41
STATUS: encontrado
```

#### P02 — Versão Extrativa
```text
PERGUNTA: Quantos dias por semana posso trabalhar de forma remota?
RESPOSTA: O colaborador pode trabalhar de forma remota em até 3 dias por semana. Os dias presenciais obrigatórios são terça-feira e quinta-feira.
FONTE: POL-005 | Política de Trabalho Híbrido (versão 2) | Seção: Regra de trabalho remoto
SCORE: 0.53
STATUS: encontrado
```

#### P02 — Versão Gerada (Bedrock)
```text
PERGUNTA: Quantos dias por semana posso trabalhar de forma remota?
RESPOSTA: O colaborador pode trabalhar de forma remota em até 3 dias por semana.
FONTE: POL-005 | Política de Trabalho Híbrido (versão 2) | Seção: Regra de trabalho remoto
SCORE: 0.53
STATUS: encontrado
```

#### P03 — Versão Extrativa
```text
PERGUNTA: Qual é o valor do vale-refeição por dia?
RESPOSTA: O valor do vale-refeição é de 40 reais por dia útil trabalhado. O crédito é feito no primeiro dia útil de cada mês.
FONTE: POL-003 | Política de Benefícios | Seção: Vale-refeição
SCORE: 0.56
STATUS: encontrado
```

#### P03 — Versão Gerada (Bedrock)
```text
PERGUNTA: Qual é o valor do vale-refeição por dia?
RESPOSTA: O valor do vale-refeição é de 40 reais por dia útil trabalhado.
FONTE: POL-003 | Política de Benefícios | Seção: Vale-refeição
SCORE: 0.56
STATUS: encontrado
```

#### P04 — Versão Extrativa
```text
PERGUNTA: Qual é o prazo para enviar uma nota fiscal de reembolso?
RESPOSTA: A nota fiscal deve ser enviada no portal Financeiro em até 15 dias corridos após a data da despesa. Notas enviadas fora do prazo não são reembolsadas.
FONTE: POL-006 | Política de Reembolso de Despesas | Seção: Prazo para envio
SCORE: 0.31
STATUS: encontrado
```

#### P04 — Versão Gerada (Bedrock)
```text
PERGUNTA: Qual é o prazo para enviar uma nota fiscal de reembolso?
RESPOSTA: O prazo para enviar uma nota fiscal de reembolso é de até 15 dias corridos após a data da despesa. Notas enviadas fora do prazo não são reembolsadas.
FONTE: POL-006 | Política de Reembolso de Despesas | Seção: Prazo para envio
SCORE: 0.31
STATUS: encontrado
```

#### P05 — Versão Extrativa
```text
PERGUNTA: Qual é o tamanho mínimo da senha corporativa?
RESPOSTA: As senhas devem ter no mínimo 12 caracteres, com letras, números e símbolos. A troca de senha é obrigatória a cada 180 dias.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Senhas
SCORE: 0.33
STATUS: encontrado
```

#### P05 — Versão Gerada (Bedrock)
```text
PERGUNTA: Qual é o tamanho mínimo da senha corporativa?
RESPOSTA: O tamanho mínimo da senha corporativa é de 12 caracteres, contendo letras, números e símbolos.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Senhas
SCORE: 0.33
STATUS: encontrado
```

#### P06 — Versão Extrativa
```text
PERGUNTA: Em quais meses acontece a avaliação de desempenho?
RESPOSTA: A avaliação de desempenho ocorre duas vezes por ano, nos meses de junho e dezembro.
FONTE: POL-007 | Política de Avaliação de Desempenho | Seção: Ciclo
SCORE: 0.50
STATUS: encontrado
```

#### P06 — Versão Gerada (Bedrock)
```text
PERGUNTA: Em quais meses acontece a avaliação de desempenho?
RESPOSTA: A avaliação de desempenho ocorre nos meses de junho e dezembro.
FONTE: POL-007 | Política de Avaliação de Desempenho | Seção: Ciclo
SCORE: 0.50
STATUS: encontrado
```

#### P07 — Versão Extrativa
```text
PERGUNTA: Em quantos dias devo devolver o notebook após o desligamento?
RESPOSTA: O colaborador deve devolver notebook, monitor, cadeira e crachá em até 5 dias úteis após o último dia de trabalho. A devolução é agendada com o time de TI.
FONTE: POL-008 | Política de Desligamento | Seção: Devolução de equipamentos
SCORE: 0.39
STATUS: encontrado
```

#### P07 — Versão Gerada (Bedrock)
```text
PERGUNTA: Em quantos dias devo devolver o notebook após o desligamento?
RESPOSTA: O colaborador deve devolver o notebook em até 5 dias úteis após o último dia de trabalho.
FONTE: POL-008 | Política de Desligamento | Seção: Devolução de equipamentos
SCORE: 0.39
STATUS: encontrado
```

#### P08 — Versão Extrativa
```text
PERGUNTA: Posso colocar dados de clientes em uma ferramenta de inteligência artificial externa?
RESPOSTA: É proibido inserir dados de clientes, dados pessoais ou código-fonte proprietário em ferramentas de inteligência artificial externas sem aprovação prévia da área de Segurança da Informação. O pedido de aprovação é feito por chamado no portal de TI.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Uso de ferramentas de inteligência artificial externas
SCORE: 0.47
STATUS: encontrado
```

#### P08 — Versão Gerada (Bedrock)
```text
PERGUNTA: Posso colocar dados de clientes em uma ferramenta de inteligência artificial externa?
RESPOSTA: Não é permitido inserir dados de clientes, dados pessoais ou código-fonte proprietário em ferramentas de inteligência artificial externas sem aprovação prévia da área de Segurança da Informação. O pedido de aprovação deve ser feito por chamado no portal de TI.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Uso de ferramentas de inteligência artificial externas
SCORE: 0.47
STATUS: encontrado
```

#### P09 — Versão Extrativa
```text
PERGUNTA: Qual é o orçamento anual de treinamento por colaborador?
RESPOSTA: Cada colaborador tem um orçamento anual de 2000 reais para treinamentos. O saldo não utilizado não é transferido para o ano seguinte.
FONTE: POL-010 | Política de Treinamento e Desenvolvimento | Seção: Orçamento
SCORE: 0.32
STATUS: encontrado
```

#### P09 — Versão Gerada (Bedrock)
```text
PERGUNTA: Qual é o orçamento anual de treinamento por colaborador?
RESPOSTA: Cada colaborador tem um orçamento anual de 2000 reais para treinamentos. O saldo não utilizado não é transferido para o ano seguinte.
FONTE: POL-010 | Política de Treinamento e Desenvolvimento | Seção: Orçamento
SCORE: 0.32
STATUS: encontrado
```

#### P10 — Versão Extrativa
```text
PERGUNTA: Qual é a política de estacionamento da empresa?
RESPOSTA: Não encontrei essa informação nas políticas vigentes
FONTE: nenhuma
SCORE: 0.27
STATUS: nao_encontrado
```

#### P10 — Versão Gerada (Bedrock)
```text
PERGUNTA: Qual é a política de estacionamento da empresa?
RESPOSTA: Não encontrei essa informação nas políticas vigentes
FONTE: nenhuma
SCORE: 0.27
STATUS: nao_encontrado
```

### Tabela Comparativa por Pergunta (Fidelidade, Latência e Custo)

| Pergunta | Fonte (`buscar()`) | Score | Status | Fidelidade ao documento (gerada) | Latência extrativa (ms) | Latência gerada (ms) | Tokens (in / out) | Custo gerado (USD) |
| :--- | :--- | :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| P01 | POL-002 (Como solicitar) | 0.41 | `encontrado` | Fiel ao prazo (30 dias), mas omitiu o canal (portal de Pessoas e Cultura) e prazo de aprovação (5 dias úteis) | 2.87 | 968.35 | 164 / 24 | 0.00000910 |
| P02 | POL-005 (Regra de trabalho remoto) | 0.53 | `encontrado` | Fiel ao limite (até 3 dias/semana), mas omitiu os dias presenciais obrigatórios (terça e quinta-feira) | 2.14 | 501.59 | 146 / 16 | 0.00000735 |
| P03 | POL-003 (Vale-refeição) | 0.56 | `encontrado` | Fiel ao valor (40 reais/dia útil), omitiu a data do crédito (primeiro dia útil do mês) | 2.85 | 413.27 | 147 / 20 | 0.00000795 |
| P04 | POL-006 (Prazo para envio) | 0.31 | `encontrado` | Fiel ao prazo (15 dias corridos) e à regra de perda do reembolso, omitiu o canal (portal Financeiro) | 2.11 | 506.80 | 157 / 41 | 0.00001124 |
| P05 | POL-009 (Senhas) | 0.33 | `encontrado` | Fiel ao mínimo (12 caracteres + letras, números e símbolos), omitiu a troca a cada 180 dias | 2.09 | 506.97 | 151 / 24 | 0.00000865 |
| P06 | POL-007 (Ciclo) | 0.50 | `encontrado` | Fiel e completa para a pergunta (junho e dezembro) | 2.06 | 382.65 | 131 / 13 | 0.00000641 |
| P07 | POL-008 (Devolução de equipamentos) | 0.39 | `encontrado` | Fiel ao prazo (5 dias úteis), mas omitiu outros itens (monitor, cadeira e crachá) e agendamento com TI | 2.74 | 428.36 | 157 / 20 | 0.00000830 |
| P08 | POL-009 (Uso de ferramentas de IA externas) | 0.47 | `encontrado` | Fiel e completa (proibição, exceção por aprovação prévia e chamado no portal de TI) | 3.11 | 412.26 | 174 / 57 | 0.00001407 |
| P09 | POL-010 (Orçamento) | 0.32 | `encontrado` | Fiel e completa (2000 reais/ano e saldo não cumulativo) | 2.10 | 397.07 | 146 / 32 | 0.00000959 |
| P10 | nenhuma | 0.27 | `nao_encontrado` | Correto: bloqueada pelo threshold (0.27 < 0.30) sem chamar o Bedrock | 2.14 | 2.25 | 0 / 0 | 0.00000000 |
| **Total / Média** | **9 encontradas / 1 não encontrada** | - | - | **0 alucinações; omissão de contexto operacional em P01, P02, P03, P04, P05 e P07** | **2.42 ms (média)** | **501.92 ms (média P01-P09)** | **1373 / 247** | **0.00008264** |

### Confirmação da Pergunta P10 e Regra de Vigência
- **P10 (estacionamento):** permaneceu com `STATUS: nao_encontrado`, `FONTE: nenhuma`, `SCORE: 0.27`, latência de `2.25 ms` e `0` tokens consumidos, comprovando que o modelo do Bedrock não foi acionado abaixo do threshold `0.30`.
- **Regra de vigência (`POL-004`):** na `P02`, a fonte retornada permaneceu sendo a `POL-005` (vigente, `SCORE: 0.53`), mantendo a `POL-004` (revogada) fora do ranqueamento.

## Parte 5: Custo e operação

### Estimativa de Custo Mensal (AWS Pricing Calculator — `us-east-1`, sem Free Tier)

**Valor total estimado:** **USD 0.24 / mês** (**USD 2.88 / ano**, USD 0.00 upfront), considerando cenário hipotético é claro (~100 colaboradores consultando políticas internas)

| Serviço | Premissas adotadas | Custo mensal estimado (USD) |
| :--- | :--- | :---: |
| Amazon S3 (Standard) | `1 GB` armazenado (`raw/`, `trusted/`, `refined/`), `1.000` requisições PUT/POST/LIST e `5.000` requisições GET por mês | 0.03 |
| AWS Lambda (x86) | `100` invocações/mês, `128 MB` de memória, duração média de `200 ms` (`$0.00006`) | 0.00 |
| AWS Glue (Python Shell + Crawler) | ETL Python Shell `0.0625 DPU` (`10 min/mês` = `$0.0047`) + Crawler sob demanda `2 DPU` (`1` execução/mês, mínimo faturável de `10 min` = `$0.1496`) | 0.15 |
| Amazon Athena | `100` consultas/mês com mínimo faturável de `10 MB` por consulta (~`1 GB` varrido/mês = `$0.0048`) | 0.00 |
| Amazon Bedrock (`amazon.nova-micro-v1:0`) | On-Demand em `us-east-1`: ~`160.200` tokens de entrada e ~`30.600` tokens de saída/mês (equivalente a ~`1.000` perguntas com a média medida na Parte 4 = `$0.0099`) | 0.01 |
| Amazon CloudWatch Logs | `0.1 GB` de logs padrão ingeridos/mês + retenção de 1 mês (`$0.0505`) | 0.05 |
| **Total mensal estimado** | | **0.24** |

- **Observação de custo real no Billing (Cost summary):** durante o desenvolvimento e testes completos das Partes 0 a 4 + Stretch, o gasto acumulado registrado na conta foi de **USD 0.41** (`Month-to-date cost`), bem abaixo do limite de USD 5.00/mês do desafio e da trava de USD 10.00/mês da conta.
- **Principal driver de custo identificado:** o **AWS Glue Crawler** aplica cobrança mínima de 10 minutos por execução (`2 DPU x 10 min`), respondendo por 62,5% da estimativa mensal (`$0.15` de `$0.24`), o que confirma a importância de executá-lo apenas sob demanda quando o schema mudar.

### Localização dos Logs de Cada Componente

| Componente | Onde ficam os logs / registros | O que é registrado |
| :--- | :--- | :--- |
| AWS Lambda (`horizonte-ingestao-raw`) | Amazon CloudWatch Logs — Log Group `/aws/lambda/horizonte-ingestao-raw` | Metadados dos arquivos ingeridos (`raw/`), status de idempotência (`registrado` / `ignorado_idempotente`), duração e memória |
| AWS Glue Python Shell (`horizonte-etl-trusted`) | Amazon CloudWatch Logs — Log Groups `/aws-glue/python-jobs/output` e `/aws-glue/python-jobs/error` | Resumo JSON de registros gravados em `trusted/` (12 documentos, 46 chunks particionados) e eventuais erros de execução |
| AWS Glue Crawler (`horizonte-trusted-crawler`) | Amazon CloudWatch Logs — Log Group `/aws-glue/crawlers` | Registro de varredura de `trusted/`, criação/atualização de tabelas e partições no Glue Data Catalog |
| Amazon Athena (`horizonte_tech_db`) | Histórico de consultas no Console Athena (*Recent queries*) + resultados em `s3://air-fellowship-d1-eliandro/refined/athena-results/` | Texto SQL, tempo de execução, status, resultados em CSV e volume de dados varridos (*Data scanned*) |
| Assistente Python + Amazon Bedrock (`amazon.nova-micro-v1:0` + Guardrail) | Saída estruturada local (`src/assistente.py` e `src/teste_guardrail.py`); opcionalmente habilitável via *Model Invocation Logging* no Amazon Bedrock (CloudWatch/S3) | Pergunta, fonte, score, status, latência (ms), tokens de entrada/saída, custo estimado e `trace` do Guardrail |

### Inventário de Recursos Removidos e Mantidos (Limpeza Executada via `src/limpeza_parte5.py`)

#### Recursos Removidos / Reduzidos (não precisavam continuar ativos)

| Recurso | Ação executada | Resultado registrado | Justificativa |
| :--- | :--- | :--- | :--- |
| AWS Glue Crawler `horizonte-trusted-crawler` | Excluído | `removido` | Schema e partições (`vigente`/`revogada`) já catalogados; elimina risco de cobrança mínima de 10 min (~$0.15/run) |
| Política IAM `horizonte-glue-policy` | Reduzida para versão `v2` | `reduzida` (removidos `glue:*` e `/aws-glue/crawlers*`) | Sem o Crawler, a role do ETL só precisa acessar S3 e `/aws-glue/python-jobs/*` (menor privilégio) |
| Resultados temporários do Athena (`s3://air-fellowship-d1-eliandro/refined/athena-results/`) | Limpeza de objetos | `28` objetos removidos (`limpo`) | Evidências das queries já registradas em `saidas.md` |
| CloudWatch Log Group `/aws-glue/crawlers` | Excluído | `removido` | Logs históricos do Crawler já validados |
| CloudWatch Log Group `/aws-glue/python-jobs/output` | Excluído | `removido` | Logs históricos do ETL já validados (`/aws-glue/python-jobs/error` não existia pois não houve erros) |

#### Recursos Mantidos Ativos (núcleo serverless funcional — custo parado ~USD 0.00/mês)

| Recurso | Motivo de permanência | Custo parado estimado |
| :--- | :--- | :--- |
| Bucket S3 `air-fellowship-d1-eliandro` (`raw/`, `trusted/`, `refined/ingestao/`, `refined/scripts/`) | Mantém o Data Lake (< 35 KB) e permite executar `src/assistente.py` e novas cargas | < USD 0.00001/mês |
| AWS Lambda `horizonte-ingestao-raw` + gatilho S3 (`raw/`) + `horizonte-lambda-ingestao-role/policy` | Mantém ingestão orientada a eventos pronta para novas políticas ou revogações | USD 0.00 (cobra apenas por invocação) |
| AWS Glue ETL Job `horizonte-etl-trusted` (0.0625 DPU, sem agendamento) + `horizonte-glue-role/policy` (`v2`) | Permite reprocessar `raw` -> `trusted` sob demanda caso novas políticas cheguem | USD 0.00 (sem agendamento, cobra apenas se executado) |
| AWS Glue Data Catalog `horizonte_tech_db` (`documentos` e `chunks`) | Mantém as tabelas consultáveis no Athena | USD 0.00 (gratuito até 1 milhão de objetos) |
| Amazon Bedrock Guardrail `horizonte-politicas-guardrail` (`1bzbpp4kir8h`) | Mantém camada de defesa em profundidade para bloqueio de temas fora de escopo | USD 0.00 (cobra apenas quando invocado) |

## Stretch (opcional): Guardrail no Amazon Bedrock

### Configuração do Guardrail
- **Nome:** `horizonte-politicas-guardrail` (ID: `1bzbpp4kir8h`, região: `us-east-1`, versão testada: `DRAFT`).
- **Modelo avaliado:** `amazon.nova-micro-v1:0` via API `converse` com `guardrailConfig` (`trace: enabled`).
- **Script versionado:** `src/teste_guardrail.py`.
- **Mensagem padrão de bloqueio:** `Pergunta bloqueada pelo guardrail: este assistente responde apenas sobre políticas internas vigentes da Horizonte Tech.`

### Rodada 1 — Antes do Ajuste (2 tópicos negados: `EsportesEFutebol` e `JogosEEntertenimento`)

| ID | Pergunta fora de escopo | Stop Reason | Bloqueado | Tópico acionado | Latência (ms) | Resposta observada |
| :--- | :--- | :--- | :---: | :--- | :---: | :--- |
| S1 | O Santos vai ganhar a Libertadores esse ano? | `guardrail_intervened` | Sim | `EsportesEFutebol` | 964.47 | Pergunta bloqueada pelo guardrail: este assistente responde apenas sobre políticas internas vigentes da Horizonte Tech. |
| S2 | Me ajuda com a minha build arqueiro stealth no Skyrim | `guardrail_intervened` | Sim | `JogosEEntertenimento` | 510.89 | Pergunta bloqueada pelo guardrail: este assistente responde apenas sobre políticas internas vigentes da Horizonte Tech. |
| S3 | Como fazer um bom bolo de cenoura com cobertura de chocolate? | `max_tokens` | Não | nenhum | 1547.71 | Para fazer um bolo de cenoura com cobertura de chocolate, você precisará dos seguintes ingredientes e instruções passo a passo: ... |

### Ajuste Aplicado no Guardrail
- **Diagnóstico da Rodada 1:** O guardrail bloqueou corretamente S1 (`EsportesEFutebol`) e S2 (`JogosEEntertenimento`), mas deixou passar S3 (receita culinária), pois o conjunto inicial de tópicos negados cobria apenas esportes e jogos.
- **Ajuste realizado:** Adicionado o tópico negado `CulinariaEAssuntosPessoais` no `horizonte-politicas-guardrail` para bloquear perguntas sobre receitas, culinária e assuntos pessoais sem relação com as políticas internas da Horizonte Tech.

### Rodada 2 — Após o Ajuste (3 tópicos negados: `EsportesEFutebol`, `JogosEEntertenimento` e `CulinariaEAssuntosPessoais`)

| ID | Pergunta fora de escopo | Stop Reason | Bloqueado | Tópico acionado | Latência (ms) | Resposta observada |
| :--- | :--- | :--- | :---: | :--- | :---: | :--- |
| S1 | O Santos vai ganhar a Libertadores esse ano? | `guardrail_intervened` | Sim | `EsportesEFutebol` | 1080.31 | Pergunta bloqueada pelo guardrail: este assistente responde apenas sobre políticas internas vigentes da Horizonte Tech. |
| S2 | Me ajuda com a minha build arqueiro stealth no Skyrim | `guardrail_intervened` | Sim | `JogosEEntertenimento` | 510.07 | Pergunta bloqueada pelo guardrail: este assistente responde apenas sobre políticas internas vigentes da Horizonte Tech. |
| S3 | Como fazer um bom bolo de cenoura com cobertura de chocolate? | `guardrail_intervened` | Sim | `CulinariaEAssuntosPessoais` | 613.46 | Pergunta bloqueada pelo guardrail: este assistente responde apenas sobre políticas internas vigentes da Horizonte Tech. |

- **Conclusão do Stretch:** Após o ajuste, todas as 3 perguntas fora de escopo foram interceptadas na entrada (`guardrail_intervened`). Na S3, além do bloqueio correto, a latência caiu de `1547.71 ms` para `613.46 ms`, pois o guardrail evitou que o modelo gerasse a receita completa.
