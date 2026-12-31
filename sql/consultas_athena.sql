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

SELECT
    doc_id,
    secao,
    status
FROM horizonte_tech_db.chunks
WHERE LOWER(texto) LIKE '%reembolso%'
   OR LOWER(texto) LIKE '%férias%'
ORDER BY doc_id, secao;

SELECT
    doc_id,
    secao,
    texto
FROM horizonte_tech_db.chunks
ORDER BY doc_id, secao;

SELECT
    doc_id,
    secao,
    texto
FROM horizonte_tech_db.chunks
WHERE status = 'vigente'
ORDER BY doc_id, secao;
