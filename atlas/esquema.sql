-- Base do Atlas de fugas. Cada preço guarda a fonte e a data em que se viu.
-- Valores em euros, por pessoa no voo e para os 4 na casa.

CREATE TABLE IF NOT EXISTS destinos (
  codigo          TEXT PRIMARY KEY,   -- código de cidade IATA (MAD, LON, MIL...)
  cidade          TEXT NOT NULL,
  pais            TEXT NOT NULL,
  iata_cidade     TEXT NOT NULL,      -- o que se pede à Travelpayouts
  lat REAL, lon REAL,
  transporte_eur  REAL,               -- aeroporto ida e volta e casa-centro, por pessoa, por viagem
  comida_dia_eur  REAL,               -- por pessoa e por dia
  eta_eur         REAL DEFAULT 0,     -- autorização de entrada (Reino Unido)
  passaporte      INTEGER DEFAULT 0,  -- 1 se o cartão de cidadão não chega
  fonte_cabaz     TEXT,
  data_cabaz      TEXT
);

CREATE TABLE IF NOT EXISTS recolhas (
  id          INTEGER PRIMARY KEY,
  quando      TEXT NOT NULL,          -- data e hora UTC
  tipo        TEXT NOT NULL,          -- semente, voos, casas
  fonte       TEXT NOT NULL,
  registos    INTEGER NOT NULL,
  erros       INTEGER NOT NULL DEFAULT 0,
  notas       TEXT
);

CREATE TABLE IF NOT EXISTS voos (
  id          INTEGER PRIMARY KEY,
  recolha_id  INTEGER NOT NULL REFERENCES recolhas(id),
  destino     TEXT NOT NULL REFERENCES destinos(codigo),
  aeroporto   TEXT,                   -- aeroporto de chegada (BGY, STN...)
  ida         TEXT NOT NULL,          -- data e hora de partida
  volta       TEXT,                   -- data e hora da volta (NULL se só ida)
  noites      INTEGER,
  preco_eur   REAL NOT NULL,          -- ida e volta, por pessoa
  companhia   TEXT,                   -- código IATA (FR = Ryanair)
  escalas     INTEGER,
  fonte       TEXT NOT NULL,
  visto_em    TEXT NOT NULL,          -- data em que a fonte o mostrou
  link        TEXT
);

CREATE TABLE IF NOT EXISTS casas (
  id          INTEGER PRIMARY KEY,
  recolha_id  INTEGER NOT NULL REFERENCES recolhas(id),
  destino     TEXT NOT NULL REFERENCES destinos(codigo),
  entrada     TEXT NOT NULL,
  saida       TEXT NOT NULL,
  noites      INTEGER NOT NULL,
  total_eur   REAL NOT NULL,          -- para os 4, pela estadia toda
  nome        TEXT,
  tipo        TEXT,                   -- casa inteira, hotel...
  quartos     INTEGER,
  nota        REAL,
  nota_escala INTEGER,                -- 5 ou 10
  distancia   TEXT,
  fonte       TEXT NOT NULL,
  visto_em    TEXT NOT NULL,
  link        TEXT
);

CREATE INDEX IF NOT EXISTS voos_dest ON voos(destino, noites, ida);
CREATE INDEX IF NOT EXISTS casas_dest ON casas(destino, noites, entrada);

-- Voos ida e volta com o mês da partida, prontos para as medianas.
-- O mesmo voo visto em semanas seguidas conta uma vez por semana (DISTINCT).
-- noites de 1 a 14 desde 8/12 (antes 1 a 7); recria-se sempre para mudanças como esta valerem na base
DROP VIEW IF EXISTS voos_mes;
CREATE VIEW voos_mes AS
SELECT DISTINCT destino, substr(ida, 1, 7) AS mes, noites, ida, volta, preco_eur, companhia, fonte,
       strftime('%Y-%W', visto_em) AS semana
FROM voos
WHERE volta IS NOT NULL AND noites BETWEEN 1 AND 14;

-- Casa por noite, para os 4.
-- quartos desde 8/12 (casas de 1, 2 e 3+ quartos)
DROP VIEW IF EXISTS casas_noite;
CREATE VIEW casas_noite AS
SELECT destino, substr(entrada, 1, 7) AS mes, noites, total_eur * 1.0 / noites AS noite_eur, quartos,
       nota, nota_escala, fonte, visto_em
FROM casas
WHERE noites > 0;
