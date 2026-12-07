# Atlas de fugas

Mapa do custo real habitual por pessoa de fugas a partir de Lisboa (voo, casa a
dividir por 4, transportes e comida), por número de noites e mês.

Em construção. Os preços são habituais (medianas semanais), não ao vivo, e cada
um guarda a fonte e a data em que se viu.

## Como funciona

- `dados/atlas.db`: a base SQLite (destinos, voos, casas, recolhas). Esquema em `atlas/esquema.sql`.
- `dados/semente/`: os preços vistos à mão a 6/12/2026, a primeira medição.
- `scripts/recolher_voos.py`: Travelpayouts (Aviasales Data API), ida e volta de Lisboa.
- `scripts/recolher_casas.py`: Google Hotels pela SerpApi, casas de férias com 2 quartos para 4.
- `scripts/gerar_json.py`: junta tudo em `docs/atlas.json`, que o mapa lê.
- `scripts/construir_pagina.py`: monta `docs/index.html` (o mapa, com o `atlas.json` embutido) e `docs/sw.js` a partir de `pagina/atlas.tpl.html`. No GitHub Pages a página busca ainda o `atlas.json` mais recente e funciona como app (manifesto, ícones e service worker em `docs/`). Os ícones desenham-se com `scripts/gerar_icones.py`.
- `.github/workflows/recolha-semanal.yml`: corre às segundas e guarda o resultado aqui.
- `consultas/exercicios.sql`: exercícios de SQL sobre a base.

Comida e transportes são estimativas por cidade (cabaz em `dados/destinos.csv`), com fonte e data.
