WITH controle AS (
    SELECT 1 AS valor UNION ALL SELECT 2
)
SELECT COUNT(*) AS linhas, SUM(valor) AS total, 'ação' AS texto
FROM controle;
