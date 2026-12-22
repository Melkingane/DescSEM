# DescSEM — description automatique d'itinéraires par LLM

Projet d'initiation à la recherche (PIR, Géodata Paris) de Melchior Ganet et Alexandre Vergnes.

À partir d'une trace GPX de randonnée, le pipeline produit un texte lisible :

> Au km 0,6, l'itinéraire s'élève sans répit sous le couvert forestier pendant 920 m.

## Principe

Le LLM ne calcule jamais. Les pentes, distances, intersections et couvertures sont calculées en Python, de façon déterministe. Le LLM n'intervient que pour trois choses :

- **décider** : dans le 03, il choisit l'échelle d'analyse de la pente ;
- **percevoir** dans le 03bis-B et le 03bis-C, où il décrit les abords du trajet et classe les tronçons en forêt ou hors forêt,
- **verbaliser** : dans le 05, il met les portions en phrases.

Chaque décision du LLM est validée (bornes de sécurité), tracée (JSON/CSV) et a un repli déterministe (`source: fallback`), qui n'est jamais attribué au LLM.

## Arborescence

```text
DescSEM/
├── 01_INSTALLATION.ipynb          installation : conda, Ollama et modèles, tests API, Overpass, GPX
├── 02_PRETRAITEMENT_GPX.ipynb     GPX → nettoyage → rééchantillonnage à 10 m
├── 02BIS_VERITE_TERRAIN.ipynb     atelier de vérité terrain (profil, QGIS, vérification du CSV)
├── 03_PENTE_FENETRES_LLM.ipynb    Agent 1 : pente, fenêtres choisies par le LLM
├── 03BIS_A_FORET_OSM.ipynb        forêt OpenStreetMap, sortie officielle
├── 03BIS_B_DETECTION_IA.ipynb     forêt par vision sur orthophoto IGN (expérimental)
├── 03BIS_C_DETECTION_IA.ipynb     description visuelle puis décision textuelle
├── export_forets_qgis.py          export QGIS commun au 02bis et aux 03bis
├── 04_AGREGATION_PORTIONS.ipynb   Agent 2 : fusion en portions sans contradiction
├── 05_VERBALISATION_LLM.ipynb     Agent 3 : texte final
├── environment.yml                environnement conda `pir-route` (Python 3.15.2)
├── AGENTS.md                      consignes pour les assistants de code (Codex…)
├── verite/                        vérité terrain faite à la main (versionnée)
└── data/                          ignoré par git
    ├── input/    un seul .gpx
    ├── output/   fichiers échangés entre notebooks
    └── cache/    réponses Overpass et orthophotos
```

## Installation

Suivre `01_INSTALLATION.ipynb`. En résumé :

```bash
conda env create -f environment.yml
conda activate pir-route
ollama pull llama3.1:8b     # texte : 03 et 05
ollama pull qwen3-vl:8b-instruct     # vision : 03bis-B et 03bis-C
```

Ollama doit tourner (`http://localhost:11434`). Sans Ollama, le 03 et le 05 passent par leur repli déterministe sans planter, et le 03bis-B marque ses images en erreur.

## Exécution

Ordre : **02 → 03 → 03bis-A → (03bis-B ou 03bis-C) → 04 → 05**. Chaque notebook s'exécute de haut en bas, depuis la racine du dépôt. Pour un nouveau GPX, tout relancer depuis le 02.

Placer un seul fichier `.gpx` dans `data/input/`. Chaque notebook vérifie ses entrées et s'arrête avec un message explicite (« Exécute d'abord le notebook XX ») s'il lui manque un fichier.

### Fichiers échangés (`data/output/`)

```text
02      → route_resampled.csv (distance_m, lat, lon, elev_m ; un point tous les 10 m)
          route_raw_clean.csv, route_quality.json
03      → agent1_annotations_atomic.json/.csv, agent1_scale_decisions.json, agent1_scale_comparisons.csv
03bis-A → terrain_forest_annotations.json/.csv (lu par le 04)
          forest_osm_union.geojson, forest_osm_context.json
03bis-B → experiment_b2_ortho_segment.csv, experiment_b2_ortho_result.json
          images_ign/ortho/*.png, images_ign/topo/*.png
03bis-C → experiment_c_segment.csv, experiment_c_result.json
          verite_qgis/03bis_c/comparaison_forets.qgz, verite_qgis/03bis_c/forets.gpkg
04      → agent2_portions.json/.csv, agent2_segment_states.csv
05      → agent3_description.md (texte final), agent3_descriptions.json/.csv (phrase par phrase)
```

Les variantes expérimentales B et C préservent les annotations officielles du 03bis-A et enregistrent leurs résultats séparément.

### Comparer les forêts dans QGIS

Ouvrir `data/output/verite_qgis/comparaison_forets.qgz` après l’annotation manuelle. Le projet et son fichier `forets.gpkg` sont régénérés à chaque export. Garder les deux fichiers ensemble. Pour personnaliser la carte, enregistrer une copie du projet sous un autre nom. Le projet d’annotation `projet_verite.qgz` reste indépendant.

| Notebook | Mise à jour automatique |
|---|---|
| 02BIS, validation du CSV | Vérité terrain en vert |
| 03BIS_A, export des annotations | Portions OSM en orange |
| 03BIS_B, export expérimental | Prédictions IA en bleu, référence OSM et vérité terrain si chargée |
| 03BIS_C, export expérimental | Même légende dans le projet indépendant du sous-dossier `03bis_c/` |

Le tracé gris sert de repère. Les décalages latéraux sont uniquement graphiques. Les distances de début et de fin sont interpolées sur la trace rééchantillonnée. Une source absente conserve ses données si le tracé est identique. Une source recalculée sans portion forestière donne une couche vide.

L’export utilise le Python de QGIS dans un processus séparé. Sous Windows, le module recherche `python-qgis-ltr.bat` ou `python-qgis.bat` dans les installations QGIS de Program Files et dans le PATH. Si besoin, définir la variable d’environnement `QGIS_PYTHON` avec le chemin du lanceur Python de QGIS. Si QGIS verrouille les fichiers, fermer le projet et relancer la cellule d’export. Les sorties CSV et JSON ne dépendent pas de PyQGIS.

### Annotation atomique (sortie du 03 et du 03bis-A, entrée du 04)

```json
{"feature": "montee", "family": "slope_direction", "start_m": 300.0, "end_m": 400.0,
 "resolution_m": 100.0, "confidence": 0.42, "metrics": {}}
```

| feature | family | produit par |
|---|---|---|
| `montee`, `descente` | `slope_direction` | 03 |
| `pente_douce`, `forte_pente` | `slope_intensity` | 03 |
| `foret` | `terrain` | 03bis-A |
| `lacets` | `geometry` | prévu (03bis-B, vision), pas encore produit |

Seuils : plat < 3 % ≤ pente douce < 10 % ≤ forte pente. Un passage plat n'a aucune annotation de pente.

### Portion finale (sortie du 04)

```json
{"start_m": 300, "end_m": 620, "slope_direction": "montee", "slope_intensity": "forte_pente",
 "geometry_features": [], "terrain_features": ["foret"], "annotations": ["montee", "forte_pente", "foret"]}
```

Une portion ne peut pas être à la fois en montée et en descente, ni à la fois en pente douce et en forte pente. Le 04 le vérifie par des assertions.

## Les notebooks

### 02 — Prétraitement du GPX

Lit les `<trk>` et, à défaut, les `<rte>`. Refuse de relier deux segments séparés de plus de 50 m (sauf si `ALLOW_DISCONNECTED_SEGMENTS = True`). L'altitude est obligatoire. Le notebook s'arrête s'il trouve 0 ou plusieurs GPX dans `data/input/`.

### 03 — Agent 1 : pente

Pour chaque caractéristique de pente, le LLM (`llama3.1:8b`) choisit trois paramètres à partir d'un résumé de la trace :

| paramètre | rôle |
|---|---|
| `window_m` | longueur de la fenêtre glissée le long du parcours |
| `step_m` | déplacement de la fenêtre entre deux mesures |
| `gap_m` | écart maximal entre deux détections pour qu'elles forment une même zone (de 10 m à 5 % de la longueur) |

Python fait glisser la fenêtre, calcule la pente et classe chaque position. Chaque fenêtre n'étiquette que son centre, ce qui évite qu'une zone déborde. Les détections proches de moins de `gap_m` sont fusionnées : une annotation correspond à une zone. Le LLM ne voit jamais le contenu des fenêtres.

Une boucle de 3 cycles au plus (accepter, choisir une variante, réviser, repli) compare des variantes de l'échelle proposée. Si Ollama est injoignable ou répond mal, des échelles par défaut sont utilisées (`source: fallback`).

### 03bis-A — Forêt OpenStreetMap (méthode de référence)

```text
trace GPX
   ├─ bbox locale → petites forêts proches
   ├─ points tous les 200 m → is_in → surfaces englobantes → géométrie OSM
   └─ si couverture < 10 % → bbox élargie de secours (relations seules, non bloquant)
                         ↓
               union des polygones forêt
                         ↓
       corridor de ±10 m autour de chaque segment de 10 m
                         ↓
        forêt si le corridor est couvert à 50 % ou plus
                         ↓
   fusion des zones séparées de 50 m au plus (FOREST_GAP_M : route, clairière)
```

Tags utilisés : `natural=wood`, `landuse=forest`, `landcover=trees`. Les requêtes Overpass passent par trois serveurs avec plusieurs tentatives, et leurs réponses sont gardées en cache 30 jours. `FOREST_GAP_M` est fixe : cette méthode n'utilise pas de LLM.

### 03bis-B — Forêt par vision sur orthophoto et Plan IGN

Le modèle de vision (`qwen3-vl:8b-instruct`) reçoit une seule image de 2 048 × 1 024 pixels par appel, avec à gauche l’orthophoto IGN et à droite le Plan IGN V2 (`GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2`). Chaque image montre cinq tronçons d'environ 100 m avec la même emprise, le même tracé magenta et les mêmes numéros. Le modèle observe la végétation sur la photo et utilise la carte pour identifier la voie suivie. Un symbole ne garantit pas la nature du revêtement. Qwen donne un seul verdict par tronçon. Les données OSM et la vérité terrain restent réservées à l’évaluation.

Avec `UTILISER_EXEMPLES = True`, le notebook joint à chaque appel la planche [exemples_foret.png](exemples_foret.png) placée à la racine du dépôt. Qwen reçoit d’abord ces six exemples interprétés sur orthophoto, issus d’autres zones, puis l’image du parcours. Seuls les tronçons de cette seconde image sont classés. Pour un autre parcours, vérifier que les exemples restent indépendants de la zone évaluée.

Chaque export remplace `data/output/experiment_b2_ortho_segment.csv` et `data/output/experiment_b2_ortho_result.json`. Les fichiers numérotés de `images_ign/ortho/` et `images_ign/topo/` correspondent au dernier essai. Les deux vues portent le même nom. Le notebook les assemble en mémoire pour transmettre une seule image par appel, soit 18 appels pour 90 tronçons. Pour retrouver l’orthophoto seule, désactiver `UTILISER_TOPO` et laisser `UTILISER_EXEMPLES` à `False`. Le test avec planche se fait séparément, sans Plan IGN.

La définition de « tronçon en forêt » reprend les critères du rapport de PIR de Baran, Rivière et Roineau (*En randonnée, qu'est-ce que « traverser une forêt » ?*, 2021–2022) : densité du couvert, chemin dégagé, lisière, clairière.

Pour cette expérience, les arbres du bois doivent atteindre simultanément les deux bords du chemin non goudronné sur plus de la moitié du tronçon. La terre nue du sentier est admise. Une bande dégagée entre le sentier et les arbres, même étroite et d’un seul côté, interrompt le contact. Les 10 m de chaque côté délimitent la zone d’observation. Une route goudronnée reste hors forêt même dans un massif. Le modèle précise dans `abords` le revêtement probable et ce qui touche chaque bord.

Réglages utiles (cellule de configuration) :

```python
VERITE_CSV_PATH = Path("verite/mon_parcours.csv")   # ou None
VISION_MODEL = "qwen3-vl:8b-instruct"    # changer ici pour comparer (ex. qwen3-vl:4b-instruct)
SEGMENTS_PER_IMAGE = 5
DECOMPOSER_CRITERES = False
UTILISER_TOPO = True
RAYON_MASQUE_M = 10.0
UTILISER_EXEMPLES = False
MAX_IMAGES = 2                  # essai rapide ; None = tout le parcours
```

En mode direct, Qwen décrit les abords puis donne son verdict et sa confiance pour chaque tronçon. Avec `DECOMPOSER_CRITERES = True`, Qwen répond séparément aux questions sur le goudron (`route_goudronnee`), la forêt à gauche et à droite (`foret_gauche`, `foret_droite`) et la présence simultanée des conditions sur plus de la moitié du tronçon (`conditions_majoritaires`). Un critère indéterminé vaut `null` et apparaît vide dans le CSV. Qwen donne ensuite son verdict `foret`. Python signale les contradictions entre ces champs dans `alertes` et conserve le verdict pour l'évaluation. La colonne `source` indique `llm` pour une réponse valide et `fallback` pour un tronçon non classé.

Le masque gris conserve par défaut les 10 m de chaque côté de la trace sur les deux vues. Seule la géométrie du trajet sert à le construire. Le tracé, les points et les numéros restent visibles. Le JSON enregistre le rayon dans `rayon_masque_m`. Régler `RAYON_MASQUE_M = None` pour retrouver les fonds complets avec le même cadrage.

Vérifier le tracé et les numéros dans l’aperçu côte à côte. Les deux fonds viennent du WMS public de la Géoplateforme (France uniquement) et restent dans `data/cache/ortho/` et `data/cache/topo/`. Si une vue manque pendant la classification, le groupe reste non classé.

L'évaluation compare le résultat aux portions du 03bis-A et, si `VERITE_CSV_PATH` est renseigné, à la vérité terrain. Elle donne la précision, le rappel et l'IoU en longueur (`null` quand la mesure n'est pas définie). Un tronçon dont la réponse est invalide n'est pas classé et ne compte pas dans l'évaluation.

### 03bis-C — Description visuelle puis classification textuelle

Lancer `03BIS_C_DETECTION_IA.ipynb` après le 02 et le 03bis-A. Renseigner `VERITE_CSV_PATH` pour le parcours ou choisir `None`. Le 03bis-C réutilise le cache IGN et prépare ses propres orthophotos complètes avec tracé et numéros. Il fonctionne indépendamment du 03bis-B.

1. Qwen décrit chaque photo puis les abords de chaque tronçon. La consigne ne mentionne pas la forêt.
2. Dans une nouvelle requête sans image, Qwen reçoit uniquement la définition et les descriptions numérotées. Il rend un verdict, une justification et une confiance par tronçon. On peut réexécuter la partie 6 pour modifier la consigne de décision en conservant les mêmes observations.

Par défaut, `OBSERVATION_DETAILLEE = False` conserve la description libre. Avec `True`, Qwen décrit spécifiquement la voie et ses deux bords. Sur le premier parcours, cette variante réduit les faux positifs mais manque davantage de portions boisées. Pour comparer les variantes, regarder ensemble la précision, le rappel et l’IoU sur la même longueur classée.

Le premier passage sur 90 tronçons demande normalement 18 appels visuels et 18 appels textuels. Avec `REUTILISER_OBSERVATIONS = True`, le notebook reprend les descriptions complètes du dernier export si l’empreinte de l’image, la consigne visuelle, le nom du modèle et les paramètres correspondent. Les 18 appels textuels restent indépendants. Pour refaire les observations après une mise à jour du modèle sous le même nom, désactiver cette option.

Python vérifie les réponses, fusionne les portions et mesure les scores en longueur après la classification. Avec la vérité terrain, la partie 7 détaille les erreurs en mètres par tronçon. Un tronçon sans réponse valide reste non classé (`source = fallback`). Le CSV conserve les descriptions et les décisions. Le JSON contient aussi les deux consignes, les réponses, les erreurs et les scores. La partie 8 remplace les exports C à chaque exécution, y compris si `MAX_IMAGES` limite le test.

### 04 — Agent 2 : agrégation

Chaque intervalle de 10 m reçoit un état. Le score d'une caractéristique est la moyenne des confiances, pondérée par le recouvrement. Quand montée et descente ont des scores proches (écart < 0,05), la pente mesurée à l'échelle de la plus grande fenêtre en conflit tranche : sous 3 %, l'intervalle est plat. Il n'y a pas d'intensité sans direction. Les intervalles consécutifs de même état sont fusionnés en portions. Aucun LLM n'intervient.

### 05 — Agent 3 : verbalisation

1. Python construit des étapes lisibles : les trous entre portions deviennent des passages plats, et les étapes de moins de 50 m sont absorbées par leur voisine.
2. Python calcule les faits arrondis de chaque étape : km de départ, longueur, altitudes, dénivelé, pente moyenne.
3. Le LLM écrit une phrase par étape (par lots de 6), puis une introduction. Le prompt impose une forme de début de phrase qui change à chaque étape et une banque de vocabulaire, pour éviter les répétitions.
4. Python vérifie chaque phrase. Il refuse :
   - un chiffre absent des faits ;
   - une direction contredite, ou une pente sur une étape plate ;
   - une forêt ou des lacets inventés ;
   - un élément de paysage inventé (vue, rivière, village, col…).

   Une phrase refusée est remplacée par une phrase de repli. Les écarts moins graves (forêt non mentionnée, mot vague, début répété) sont seulement signalés dans la colonne `alertes`.

Le texte final est dans `agent3_description.md`. Le JSON et le CSV gardent, pour chaque phrase, sa source (`llm` ou `fallback`), la raison d'un refus et les alertes.

## Vérité terrain (`verite/`)

Annotations faites à la main, qui servent de référence pour évaluer le pipeline. Ce dossier est versionné, contrairement à `data/`.

Un parcours correspond à deux fichiers : `verite/<nom>.gpx` (copie du GPX passé au 02) et `verite/<nom>.csv`. Le notebook `02BIS_VERITE_TERRAIN.ipynb`, à lancer juste après le 02, les crée et prépare le travail :
- un profil altimétrique quadrillé ;
- des couches pour QGIS : le tracé et des repères tous les 50 m ;
- une vérification du CSV.

Format du CSV :

```text
feature,start_m,end_m,commentaire
foret,1200,1650,lisière au début
```

| colonne | contenu |
|---|---|
| `feature` | `montee`, `descente`, `pente_douce`, `forte_pente`, `lacets`, `foret` |
| `start_m`, `end_m` | distances le long du parcours, en mètres, lues dans `route_resampled.csv` |
| `commentaire` | facultatif (doute, lieu, source…) |

Règles :

- une ligne par zone ; une même portion peut avoir plusieurs lignes (`montee` et `forte_pente` sur 300–620 m) ;
- aucune ligne de pente pour un passage plat ; jamais `montee` et `descente` sur la même portion ;
- annoter ce qu'on voit sur le terrain, sans regarder les sorties du pipeline ;
- en cas de doute, l'écrire dans `commentaire`.

Un GPX révèle des lieux réels. Vérifier que le dépôt peut les contenir avant de commiter un parcours personnel.

## LLM (Ollama local)

- API : `http://localhost:11434/api/chat`, `"format": "json"`, `"stream": false`.
- `llama3.1:8b` pour le texte : température 0,35 dans le 03 et 0,8 dans le 05 (variété de style ; les faits sont vérifiés ensuite).
- `qwen3-vl:8b-instruct` pour la vision : température 0 dans le 03bis-B.
- `seed` 42 et `num_ctx` sont fixés dans chaque appel.
- Le modèle répond uniquement en JSON. Les schémas de réponse ne contiennent aucune valeur d'exemple, pour éviter l'ancrage. On ne donne jamais au modèle la réponse qu'il doit trouver (ni OSM, ni référence, ni vérité terrain).

## Conventions

- Unités en mètres, pentes en %, distances `*_m` mesurées le long du parcours depuis le départ.
- Pas de framework agentique ni de base de données : Python, pandas, numpy, shapely, pyproj, requests, matplotlib.
- Les notebooks utilisent `display()` : ils supposent Jupyter.
- Overpass renvoie souvent des erreurs 429, 502 ou 504 quand il est saturé. Elles sont temporaires : il suffit de relancer, et le cache évite de refaire les requêtes réussies.

## Limites connues

- **04** : le parcours peut être fragmenté en nombreuses petites portions (le 05 les regroupe). Le bonus multi-échelle n'est jamais déclenché, car il n'y a qu'une résolution par caractéristique. Rien ne vérifie que les fichiers d'entrée viennent du même GPX (le 05, lui, le vérifie).
- **03bis-B** : la qualité réelle de `qwen3-vl` n'a pas encore été mesurée. Les orthophotos d'hiver, avec des feuillus sans feuilles, sont plus difficiles à lire. Les lacets ne sont pas encore implémentés ; le détecteur algorithmique de virages est récupérable dans le commit `33d235b`.
- Les replats et faux-plats sont prévus pour une version ultérieure.
