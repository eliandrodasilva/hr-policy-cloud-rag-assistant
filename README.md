# HR Policy Cloud RAG Assistant

**Desafio 1 — Fellowship AWS AI FDE Foundations (Turma SEP26):** do dado ao assistente na nuvem para as políticas internas fictícias da **Horizonte Tech**.

## Arquitetura da Solução (`us-east-1`)

A solução migra o corpus (12 documentos Markdown + `metadados.csv`) e o assistente de perguntas e respostas do Desafio Bootcamp para uma arquitetura serverless na AWS:

1. **Data Lake em zonas (Amazon S3 — `air-fellowship-d1-eliandro`):** `raw/` (arquivos originais), `trusted/` (tabelas Parquet validadas e particionadas) e `refined/` (manifestos de ingestão, scripts e saídas temporárias).
2. **Ingestão orientada a eventos (S3 Event Notification -> AWS Lambda `horizonte-ingestao-raw`):** ao receber qualquer arquivo em `raw/`, a Lambda registra metadados (nome, tamanho, `eTag`, data/hora) no CloudWatch Logs e controla idempotência por manifesto determinístico em `refined/ingestao/`.
3. **ETL serverless e Catálogo (AWS Glue Python Shell `0.0625 DPU` + Glue Data Catalog + Amazon Athena):** transforma `raw/` em duas tabelas Parquet na `trusted/` (`documentos` com 7 colunas e `chunks` com 46 seções particionadas por `status` em estilo Hive), catalogadas no database `horizonte_tech_db` e consultadas via SQL no Athena.
4. **Qualidade e Reconciliação:** 4 verificações SQL/Python (contagem, nulos/vazios, duplicidade e schema/domínio) e reconciliação integral `raw` x `trusted` (12/12 documentos e 46/46 seções), incluindo detecção e tratamento da tipagem de `vigencia_inicio`.
5. **Assistente RAG no Amazon Bedrock (`amazon.nova-micro-v1:0`):** lê o corpus direto do S3, mantém `buscar()` inalterada (TF-IDF + regra de vigência excluindo `POL-004` revogada + `threshold = 0.30`) e gera o campo `RESPOSTA` via API `converse`, preservando o formato de saída acessível (5 campos em maiúsculas, sem cores ou emojis).
6. **Stretch (Amazon Bedrock Guardrail — `horizonte-politicas-guardrail`):** camada de tópicos negados testada e ajustada em duas rodadas com 3 perguntas fora do escopo das políticas internas.

## Estrutura do Repositório

```text
hr-policy-cloud-rag-assistant/
├── README.md
├── saidas.md                                 # Evidências textuais completas (Partes 0 a 5 + Stretch)
├── reflexao.md                               # Reflexão por escrito (3 perguntas)
├── requirements.txt                          # Dependências Python locais
├── infra/
│   ├── iam-lambda-trust-policy.json          # Trust policy da Lambda
│   ├── iam-lambda-least-privilege-policy.json# Política IAM mínima da Lambda (sem wildcards amplos)
│   ├── iam-glue-policy.json                  # Política IAM mínima do Glue (reduzida para v2 na Parte 5)
│   └── s3-event-notification.json            # Configuração do gatilho S3 -> Lambda (prefixo raw/)
├── src/
│   ├── lambda_ingestao.py                    # Função Lambda de ingestão idempotente por evento
│   ├── etl_trusted.py                        # Script AWS Glue Python Shell (0.0625 DPU) raw -> trusted
│   ├── qualidade_reconciliacao.py            # Reconciliação raw x trusted e validador de schema
│   ├── assistente.py                         # Assistente RAG lendo do S3 + Amazon Bedrock
│   ├── teste_guardrail.py                    # Script de teste do Bedrock Guardrail (Stretch)
│   └── limpeza_parte5.py                     # Automação de limpeza seletiva e redução IAM
└── sql/
    ├── consultas_athena.sql                  # 3 consultas Athena + experimento de particionamento
    └── qualidade_reconciliacao.sql           # 4 verificações de qualidade no Athena
```

## Decisões Técnicas e Trade-offs (Perdas e Ganhos)

| Decisão Técnica | Ganhos | Perdas / Riscos Assumidos |
| :--- | :--- | :--- |
| **Idempotência por manifesto JSON no S3 (`refined/ingestao/`) em vez de DynamoDB** | Custo praticamente zero, menos serviços para gerenciar/limpar e política IAM mais enxuta (sem permissões de DynamoDB). | Em cenários de altíssima concorrência simultânea no mesmo arquivo (milhares de eventos/segundo), o S3 não oferece lock transacional tão forte quanto um `PutItem` condicional no DynamoDB. |
| **ETL em AWS Glue Python Shell (`0.0625 DPU`) em vez de script local ou Glue Spark** | Pipeline 100% serverless dentro da AWS, reproduzível sem depender da máquina local e custo ínfimo (~USD 0.001 por execução, muito abaixo do mínimo de 2 DPUs do Spark). | Exige criar e manter Role IAM adicional e subir o script para o S3; não escala para dezenas de gigabytes como o Spark, o que não é problema para um corpus corporativo em Markdown. |
| **Particionamento Hive da tabela `chunks` por `status` (`vigente` / `revogada`)** | Redução imediata e medida de 13,8% nos dados varridos no Athena (`5.74 KB` -> `4.95 KB`) e 12,6% na latência, alinhada ao padrão real de consulta (apenas políticas vigentes). | Exige não duplicar a coluna `status` dentro do schema interno do Parquet para evitar conflito no Glue/Athena; em corpora muito pequenos, o ganho absoluto em KB ainda é modesto. |
| **Amazon Bedrock `amazon.nova-micro-v1:0` (`temperature = 0.0`) vs versão extrativa** | Respostas mais naturais e diretas ao custo de apenas USD 0.00008264 para 9 perguntas, com zero alucinações e bloqueio prévio de `P10` pelo threshold (custo zero fora de escopo). | Latência ~200x maior (`501.92 ms` vs `2.42 ms` extrativo) e perda de detalhes operacionais adjacentes em respostas muito concisas (ex.: omissão dos dias presenciais obrigatórios na `P02` e de itens adicionais na `P07`). |
| **Limpeza seletiva na Parte 5 (remover Crawler/temporários e manter núcleo serverless + Guardrail)** | Elimina o principal risco de custo acidental (Glue Crawler com mínimo faturável de 10 min) e reduz permissões IAM (`v2`), mantendo o sistema pronto para novas políticas em `raw/` e o Guardrail como defesa em profundidade a custo parado ~USD 0.00. | Requer atenção periódica no Billing caso novas cargas ou testes sejam disparados no futuro. |

## Custo Estimado e Gasto Real

- **Estimativa mensal (AWS Pricing Calculator — `us-east-1`, sem descontos de Free Tier):** **USD 0.24 / mês** (**USD 2.88 / ano**).
  - AWS Glue (Python Shell `0.0625 DPU` 10x/mês + Crawler `2 DPU` sob demanda 1x/mês com mínimo de 10 min): **USD 0.15** (62,5% do total).
  - Amazon CloudWatch Logs (`0.1 GB` + retenção 1 mês): **USD 0.05**.
  - Amazon S3 Standard (`1 GB` + `1.000 PUT` + `5.000 GET`): **USD 0.03**.
  - Amazon Bedrock (`amazon.nova-micro-v1:0`, ~`1.000` perguntas/mês): **USD 0.01**.
  - AWS Lambda (`100` reqs × `200 ms` × `128 MB`) e Amazon Athena (`100` queries × `10 MB` mínimo): **USD 0.00** (menos de meio centavo cada).
- **Gasto real acumulado durante o desafio (AWS Billing `Month-to-date cost`):** **USD 0.41**, muito abaixo do limite de USD 5.00/mês do desafio e da trava de USD 10.00/mês da conta.

## Como Executar Localmente (com Credenciais Temporárias SSO)

1. Crie o ambiente virtual e instale as dependências:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\pip.exe install -r requirements.txt
   ```
2. Exporte no terminal PowerShell as credenciais temporárias de 4 horas obtidas no portal SSO (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`). Nunca salve credenciais em arquivos versionados.
3. Execute o comparativo do assistente (lendo o corpus do S3 e chamando o Amazon Bedrock em `us-east-1`):
   ```powershell
   .\.venv\Scripts\python.exe src\assistente.py
   ```
4. (Opcional — Stretch) Execute o teste do Bedrock Guardrail:
   ```powershell
   .\.venv\Scripts\python.exe src\teste_guardrail.py --guardrail-id 1bzbpp4kir8h --guardrail-version DRAFT
   ```

## Como usei IA

Utilizei o assistente de IA de forma guiada, parte por parte, sempre revisando cada código, política IAM e evidência antes de executar na AWS e, depois, como uma avaliação final:

- **Parte 0 (Setup e IAM):** Pedi a elaboração de uma política IAM mínima sem `Resource: "*"` para a Lambda, a fim de inseri-la manualmente no console. Validei cada permissão no console IAM e comprovei o bloqueio de `s3:DeleteObject` e `s3:ListAllMyBuckets` no Simulador de Políticas da AWS.
- **Parte 1 (Ingestão por Evento):** Pedi que a função Lambda tivesse controle de idempotência por `eTag` usando manifestos no S3, conforme recomendado pela própria ferramenta. Validei enviando os 13 arquivos originais para `raw/`, conferindo os logs estruturados no CloudWatch e reenviando `raw/metadados.csv` para confirmar `"acao": "ignorado_idempotente"` sem duplicação.
- **Parte 2 (Catálogo e Consultas):** Pedi o script de ETL em Parquet particionado e a revisão de algumas das queries que fiz para o Athena. Validei rodando o job no AWS Glue e conferindo o schema via `DESCRIBE` no Athena.
- **Parte 3 (Qualidade e Reconciliação):** Pedi consultas SQL junto à avaliação de outras que eu mesmo escrevi. Validei executando todas as 6 queries no Athena e conferindo que a divergência de tipo de `vigencia_inicio` (`varchar` vs `date`) era real e que `TRY_CAST` retornou 0 datas inválidas.
- **Parte 4 (Assistente no Bedrock):** Pedi auxílio sobre como testar os modelos liberados no próprio console da AWS e também sobre os impactos de usar o modelo mais barato (o Nova Micro, que foi o escolhido) neste projeto, avaliando se seria suficiente ou se um modelo mais robusto seria mais adequado, visto que foi apresentado algumas omições nas respostas do modelo, mas ditos pela IA que não eram frutos de má configuração do modelo.
- **Stretch e Parte 5 (Guardrail, Custos e Limpeza):** Pedi um sumário junto a uma estimativa de tudo o que foi desenvolvido durante o desafio para poder utilizar o AWS Pricing Calculator e projetar um cenário de uso com 100 requisições de usuários.

### Sugestões da IA Aceitas
- **Idempotência com manifesto por `eTag` em `refined/ingestao/`:** aceita por resolver o requisito de não duplicação sem adicionar custos ou complexidade de um banco de dados extra (como DynamoDB).
- **Remoção da coluna `status` do schema interno dos arquivos Parquet de `chunks`:** aceita para evitar conflito de schema duplicado no Glue Crawler/Athena ao usar particionamento Hive (`status=vigente/` e `status=revogada/`).
- **Redução da política IAM `horizonte-glue-policy` para `v2` após remover o Crawler:** aceita por reduzir concretamente a superfície de permissões sem impactar o ETL (eu havia mantido como estava, mas a IA apontou que seria interessante remover tais permissões por não terem mais uso).

### Sugestões da IA Rejeitadas (com Motivo)
- **ETL local em Python na Parte 2:** a IA inicialmente sugeriu rodar o `etl_trusted.py` localmente para evitar custo de Glue Job. **Rejeitei** porque o objetivo do desafio é operar o pipeline de dados serverless na nuvem e também porque queria testar manualmente no console da AWS; optei pelo **AWS Glue Python Shell (`0.0625 DPU`)**, que manteve o ETL 100% na AWS por ~USD 0.001 por execução.
- **Remoção total do Glue ETL Job e do Bedrock Guardrail na Parte 5:** ao avaliar inicialmente o que eu havia removido, a IA sugeriu apagar todos os recursos, incluindo o Job do Glue e o Guardrail. **Rejeitei** porque, se novas políticas ou revogações entrarem em `raw/`, o Glue Job sem agendamento (custo parado USD 0.00) permite reprocessar `trusted/`, e o Guardrail (também USD 0.00 parado) atua como defesa em profundidade importante para o assistente. Removi apenas o Crawler (risco de cobrança mínima de 10 min), arquivos temporários do Athena e logs antigos do Glue.

### Revisão Final da Documentação

Por fim, pedi também para que todos os documentos Markdown deste desafio fossem revisados e avaliados quanto à aderência ao que foi solicitado, além de um polimento visual para melhor apresentação dos mesmos.