-- Relações tipadas da sessão: abt_lojas, abt_origens, abt_horizontes e abt_vendas.
-- O executor valida chaves e modos antes da consulta. A saída contém só entradas.
WITH grade AS (
    SELECT l.loja, o.origem, h.horizonte,
           date_add(o.origem, h.horizonte) AS data_alvo,
           o.atraso, o.recuo, o.decisao_us
    FROM abt_lojas AS l
    CROSS JOIN abt_origens AS o
    CROSS JOIN abt_horizontes AS h
),
defasagens AS (
    SELECT 42 AS dias UNION ALL SELECT 49 AS dias
),
ordenadas AS (
    SELECT g.loja, g.origem, g.data_alvo, g.horizonte, k.dias, v.valor,
           ROW_NUMBER() OVER (
               PARTITION BY g.loja, g.origem, g.data_alvo, k.dias
               ORDER BY v.publicado_us DESC
           ) AS ordem
    FROM grade AS g
    CROSS JOIN defasagens AS k
    LEFT JOIN abt_vendas AS v
      ON v.loja = g.loja
     AND v.dia = date_add(g.data_alvo, -k.dias)
     AND k.dias >= g.horizonte + g.atraso + g.recuo
     AND (
         (g.decisao_us IS NULL AND v.publicado_us IS NULL)
         OR (
             g.decisao_us IS NOT NULL
             AND v.publicado_us <= g.decisao_us
             AND v.publicado_dia BETWEEN v.dia AND date_add(g.origem, -g.recuo)
         )
     )
)
SELECT loja, origem, data_alvo, horizonte,
       (dayofweek(data_alvo) + 5) % 7 + 1 AS dia_semana,
       month(data_alvo) AS mes,
       MAX(CASE WHEN dias = 42 THEN valor END) AS venda_lag_42,
       MAX(CASE WHEN dias = 49 THEN valor END) AS venda_lag_49
FROM ordenadas
WHERE ordem = 1
GROUP BY loja, origem, data_alvo, horizonte
