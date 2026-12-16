# AGENTS.md — DescSEM (PIR Geodata Paris)

Projet d'initiation à la recherche : **description automatique d'itinéraires par LLM** à partir d'une trace GPX.
Auteurs : Melchior Ganet, Alexandre Vergnes. Langue du projet (code, notebooks, docs, messages de commit) : **français**.

## Principe fondamental

**Le LLM ne calcule jamais.** Pentes, distances, intersections, couvertures sont calculées par du Python déterministe.
Le LLM ne fait que **décider** (03 : choix d'échelle), **percevoir** (03bis-B : forêt sur orthophoto) ou **verbaliser** (plus tard).
Toute décision LLM est validée (bornes), tracée (JSON/CSV) et a un repli explicite (`fallback`) jamais attribué au LLM.

## Notebooks (à exécuter de haut en bas, depuis la racine du dépôt)

```text
01_INSTALLATION.ipynb          installation : conda, Ollama + modèles, tests API, Overpass, GPX
02_PRETRAITEMENT_GPX.ipynb     GPX → nettoyage → rééchantillonnage 10 m (altitude obligatoire)
02BIS_VERITE_TERRAIN.ipynb     atelier vérité terrain : profil, fichiers QGIS, vérification de verite/<nom>.csv (aucun calcul d'annotation)
03_PENTE_FENETRES_LLM.ipynb    pente : le LLM choisit fenêtre, pas et gap_m ; Python détecte
03BIS_A_FORET_OSM.ipynb        forêt OSM déterministe (Overpass) — SORTIE OFFICIELLE forêt
03BIS_B_DETECTION_IA.ipynb     forêt par VISION sur orthophoto IGN — expérimental, jamais lu par le 04
04_AGREGATION_PORTIONS.ipynb   fusion des annotations → portions sans contradiction
05_VERBALISATION_LLM.ipynb     Agent 3 : verbalisation des portions du 04 en texte lisible (LLM vérifié, repli déterministe)
verite/                        vérité terrain faite à la main (CSV feature,start_m,end_m), voir verite/README.md
ancienne_version/              archives, NE PAS MODIFIER
data/                          ignoré par git : input/ (un seul .gpx), output/, cache/
```

Ordre : **02 → 03 → 03bis-A → (03bis-B) → 04 → 05**. Nouveau GPX = tout relancer depuis le 02.

### Contrats de données (`data/output/`)

```text
02      → route_resampled.csv (distance_m, lat, lon, elev_m ; pas 10 m), route_raw_clean.csv, route_quality.json
03      → agent1_annotations_atomic.json/.csv, agent1_scale_decisions.json, agent1_scale_comparisons.csv
03bis-A → terrain_forest_annotations.json/.csv (lue par le 04), forest_osm_union.geojson, forest_osm_context.json
03bis-B → experiment_b2_ortho_segments.csv, experiment_b2_ortho_result.json, ortho_b2/*.png
04      → agent2_portions.json/.csv, agent2_segment_states.csv
05      → agent3_description.md (texte final), agent3_descriptions.json/.csv (phrase par phrase, source llm/fallback)
```

Annotation atomique (sortie 03 et 03bis-A, entrée 04) :

```json
{"feature": "montee", "family": "slope_direction", "start_m": 300.0, "end_m": 400.0,
 "resolution_m": 100.0, "confidence": 0.42, "metrics": {}}
```

| feature | family | source |
|---|---|---|
| `montee`, `descente` | `slope_direction` | 03 |
| `pente_douce`, `forte_pente` | `slope_intensity` | 03 |
| `foret` | `terrain` | 03bis-A |
| `lacets` | `geometry` | prévu (03bis-B, vision) — pas encore produit |

Seuils de pente : plat < 3 % ≤ pente douce < 10 % ≤ forte pente. Plat = aucune annotation.

## Ce que fait chaque notebook (état actuel)

- **02** : lit `<trk>` (repli `<rte>`), refuse les segments séparés de plus de 50 m (`ALLOW_DISCONNECTED_SEGMENTS`), refuse 0 ou plusieurs GPX.
- **03** : par caractéristique de pente, le LLM (`llama3.1:8b`, température 0.35, seed 42, num_ctx 8192) propose `window_m`, `step_m`, `gap_m` (écart max pour prolonger une zone, borné entre 10 m et 5 % de la longueur) ; boucle ≤ 3 cycles accept / select / revise / fallback ; une annotation = une zone ; chaque fenêtre n'étiquette que son centre (± pas/2) pour éviter le débordement. Ollama injoignable → repli déterministe (`source: fallback`), sans erreur.
- **03bis-A** : Overpass (3 serveurs, retries, cache 30 jours dans `data/cache/`), bbox + `is_in`/`pivot`, secours bbox élargie (relations seules, non bloquant) ; corridor ±10 m, forêt si couverture ≥ 50 % ; zones séparées de ≤ 50 m fusionnées (`FOREST_GAP_M`, fixe : pas de LLM ici).
- **03bis-B** : **vision uniquement, aucune donnée vectorielle montrée au modèle.** Trace découpée en tronçons de 100 m numérotés, 5 par image ; orthophoto IGN (WMS Géoplateforme public, France uniquement, cache `data/cache/ortho/`) + tracé magenta ; `qwen3-vl:4b-instruct` (température 0, seed 42, num_ctx 16384) répond par tronçon `{numero, abords, foret, confiance}` ; réponse invalide → tronçon non classé, exclu de l'évaluation. Évaluation (précision / rappel / IoU en longueur, `null` si indéfini) contre le 03bis-A importé et la vérité terrain si `VERITE_CSV_PATH` est renseigné. `MAX_IMAGES` pour un essai rapide.
- **04** : état par intervalle de 10 m ; montée XOR descente et douce XOR forte garantis par assertions ; conflit serré tranché par la pente à l'échelle de la plus grande fenêtre (|pente| < 3 % → plat) ; pas d'intensité sans direction ; fusion des intervalles consécutifs de même état. Refuse un `agent1_annotations_atomic.json` d'une ancienne version du 03.

## LLM (Ollama local)

- API `http://localhost:11434/api/chat`, `"format": "json"`, `"stream": false`.
- Modèles : `ollama pull llama3.1:8b` (texte, 03) et `ollama pull qwen3-vl:4b-instruct` (vision, 03bis-B). Comparaison prévue avec `qwen3-vl:8b-instruct` : changer seulement `VISION_MODEL`.
- Règles de prompt : réponse JSON uniquement ; **aucune valeur d'exemple dans les schémas** (ancrage) ; **ne jamais donner au modèle la réponse** (ni OSM, ni référence, ni vérité terrain).

## Conventions

- Mètres, pentes en %, distances `*_m` curvilignes depuis le départ.
- Chaque notebook vérifie ses entrées et lève une erreur explicite (« Exécute d'abord le notebook XX »).
- Le code expérimental n'écrase jamais une sortie officielle (`terrain_forest_annotations.json`).
- Pas de framework agentique (LangChain…), pas de base de données : Python + pandas + numpy + shapely + pyproj + pydantic + requests + matplotlib.
- `display()` est utilisé : les notebooks supposent Jupyter.
- Environnement : conda `pir-route` (`environment.yml`, Python 3.15.2), kernel « Python 3.15.2 — PIR ».

## Tester sans LLM

- Un `OLLAMA_URL` injoignable fait passer le 03 par le repli déterministe et marque le 03bis-B en erreur sans planter.
- Tester la partie déterministe (02 → 03 → 04) sur un GPX synthétique dont les pentes sont connues.
- Overpass renvoie souvent 429/502/504 quand il est saturé : temporaire, relancer (le cache évite de refaire les requêtes réussies).

## Problèmes connus restants

- **04** : fragmentation possible en nombreuses petites portions ; aucune vérification que les fichiers d'entrée viennent du même GPX ; bonus multi-échelle jamais déclenché (une seule résolution par caractéristique).
- **03bis-B** : qualité réelle de `qwen3-vl` jamais mesurée ; orthophotos d'hiver (feuillus sans feuilles) plus difficiles ; lacets pas encore implémentés (détecteur algorithmique de virages récupérable dans le commit `33d235b`).
- Replats et faux-plats : prévus dans une version ultérieure.
- Docs obsolètes : `README_NOTEBOOKS_V1.md`, `MULTISCALE_AGGREGATION.md`.

## Règles de travail

- Lire le notebook concerné et ses fichiers d'entrée/sortie avant de modifier ; préserver les schémas JSON ci-dessus.
- Travailler sur une branche ; **ne jamais commiter ni pousser sur `main` sans accord explicite** ; ne pas commiter `data/`, `.DS_Store`, ni de GPX personnel sans vérifier que le dépôt peut le contenir.
- Ne pas recréer le notebook 06 (pipeline complet), retiré volontairement.
