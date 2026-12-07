-- Exercícios de SQL sobre a base do Atlas (dados/atlas.db).
-- Abre a base no Datasette Lite: https://lite.datasette.io/?url=<link raw do atlas.db no GitHub>
-- Resolve um de cada vez; a resposta vê-se com o Claude.

-- 1. Quantos preços de voo há por destino? (COUNT, GROUP BY, ORDER BY)

-- 2. Qual é o voo mais barato de cada destino para 2 noites? (MIN)

-- 3. Que parte dos voos para Milão é da Ryanair (companhia 'FR')? (SUM com CASE)

-- 4. A mediana do voo por destino, mês e noites, a partir da vista voos_mes.
--    O SQLite não tem MEDIAN(): usa ROW_NUMBER() e COUNT() numa janela (OVER PARTITION BY).
--    É esta consulta que um dia substitui o Python em scripts/gerar_json.py.

-- 5. O custo real por pessoa: junta a mediana do voo, a mediana da casa por noite (casas_noite)
--    e o cabaz da tabela destinos, com a fórmula
--    voo + casa × noites ÷ 4 + transporte + comida × (noites + 0,5) + eta.
