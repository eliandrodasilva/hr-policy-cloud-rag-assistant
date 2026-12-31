SELECT
    'documentos' AS tabela,
    COUNT(*) AS total_registros
FROM horizonte_tech_db.documentos
UNION ALL
SELECT
    'chunks' AS tabela,
    COUNT(*) AS total_registros
FROM horizonte_tech_db.chunks;

SELECT
    'documentos' AS tabela,
    SUM(CASE WHEN doc_id IS NULL OR TRIM(doc_id) = '' THEN 1 ELSE 0 END) AS nulos_doc_id,
    SUM(CASE WHEN titulo IS NULL OR TRIM(titulo) = '' THEN 1 ELSE 0 END) AS nulos_titulo,
    SUM(CASE WHEN area_responsavel IS NULL OR TRIM(area_responsavel) = '' THEN 1 ELSE 0 END) AS nulos_area,
    SUM(CASE WHEN vigencia_inicio IS NULL OR TRIM(vigencia_inicio) = '' THEN 1 ELSE 0 END) AS nulos_vigencia,
    SUM(CASE WHEN versao IS NULL OR TRIM(versao) = '' THEN 1 ELSE 0 END) AS nulos_versao,
    SUM(CASE WHEN status IS NULL OR TRIM(status) = '' THEN 1 ELSE 0 END) AS nulos_status,
    SUM(CASE WHEN arquivo IS NULL OR TRIM(arquivo) = '' THEN 1 ELSE 0 END) AS nulos_arquivo
FROM horizonte_tech_db.documentos;

SELECT
    'chunks' AS tabela,
    SUM(CASE WHEN doc_id IS NULL OR TRIM(doc_id) = '' THEN 1 ELSE 0 END) AS nulos_doc_id,
    SUM(CASE WHEN secao IS NULL OR TRIM(secao) = '' THEN 1 ELSE 0 END) AS nulos_secao,
    SUM(CASE WHEN texto IS NULL OR TRIM(texto) = '' THEN 1 ELSE 0 END) AS nulos_texto,
    SUM(CASE WHEN status IS NULL OR TRIM(status) = '' THEN 1 ELSE 0 END) AS nulos_status
FROM horizonte_tech_db.chunks;

SELECT
    'documentos_duplicados' AS verificacao,
    COUNT(*) AS total_duplicados
FROM (
    SELECT doc_id
    FROM horizonte_tech_db.documentos
    GROUP BY doc_id
    HAVING COUNT(*) > 1
)
UNION ALL
SELECT
    'chunks_duplicados' AS verificacao,
    COUNT(*) AS total_duplicados
FROM (
    SELECT doc_id, secao
    FROM horizonte_tech_db.chunks
    GROUP BY doc_id, secao
    HAVING COUNT(*) > 1
);

SELECT
    table_name,
    column_name,
    data_type,
    extra_info
FROM information_schema.columns
WHERE table_schema = 'horizonte_tech_db'
  AND table_name IN ('documentos', 'chunks')
ORDER BY table_name, ordinal_position;

SELECT
    COUNT(*) AS total_documentos,
    SUM(CASE WHEN TRY_CAST(vigencia_inicio AS DATE) IS NULL THEN 1 ELSE 0 END) AS datas_invalidas,
    SUM(CASE WHEN status NOT IN ('vigente', 'revogada') THEN 1 ELSE 0 END) AS status_fora_dominio
FROM horizonte_tech_db.documentos;
