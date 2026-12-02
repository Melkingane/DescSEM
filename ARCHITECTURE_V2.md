# ARCHITECTURE_V2.md — contraintes sémantiques + terrain OSM

## Pipeline

```text
02 — préparation GPX
profil altimétrique rééchantillonné à 10 m
        │
        ├──────────────────────────────┐
        ▼                              ▼
03 — Agent 1                    03bis — détection par IA
pente, montée, descente         forêt (A : OSM, B : vision)
LLM : choix des fenêtres        lacets (B : vision)
Python : calcul sur le profil
        │                              │
        └──────────────┬───────────────┘
                       ▼
                04 — Agent 2
        consolidation multi-échelles
        + contraintes sémantiques
                       │
                       ▼
                portions finales
                       │
                       ▼
                05 — Agent 3
                 verbalisation
```

## Répartition des caractéristiques

| feature | family | notebook | méthode |
|---|---|---|---|
| `montee`, `descente` | `slope_direction` | 03 | algorithme sur le profil altimétrique, fenêtres choisies par le LLM |
| `pente_douce`, `forte_pente` | `slope_intensity` | 03 | idem |
| `lacets` | `geometry` | 03bis-B | IA (vision) ; le détecteur algorithmique sert de référence de comparaison |
| `foret` | `terrain` | 03bis-A / 03bis-B | A : OSM (sortie officielle) ; B : IA (vision) comparée à A |

**État actuel :** `lacets` a été retiré du notebook 03 et n'est plus produit tant que
le 03bis-B ne le détecte pas ; `geometry_features` reste donc vide dans le 04.
Le détecteur algorithmique corrigé (`detect_switchbacks`, cordes de 30 m) est
conservé dans l'historique git (commit `33d235b`) pour servir de référence au 03bis.

## 03 — Agent 1 : fenêtres choisies par le LLM, détection algorithmique

Le 03 ne traite que la pente, à partir du profil altimétrique produit par le 02
(`route_resampled.csv`, colonne `elev_m`). Pour chaque caractéristique, le LLM
choisit, à partir de sa description et d'un résumé de la trace :

| paramètre | rôle |
|---|---|
| `window_m` | longueur de la fenêtre glissée le long du parcours |
| `step_m` | déplacement de la fenêtre entre deux mesures |
| `gap_m` | écart maximal entre deux détections pour qu'elles forment une même zone ; bornes relatives à la longueur du trajet (de 10 m à 5 % du parcours) |

Python fait glisser la fenêtre, calcule la pente et classe chaque position
(plat < 3 % ≤ pente douce < 10 % ≤ forte pente ; montée / descente dès 3 %).

Quand une détection est trouvée, la zone est prolongée tant qu'une nouvelle
détection apparaît à moins de `gap_m` plus loin. Deux détections séparées de
plus de `gap_m` forment deux zones distinctes qui se succèdent.

Le LLM ne voit jamais le contenu des fenêtres : il choisit l'échelle
d'observation, Python mesure. La boucle de révision (accept / select / revise,
3 cycles au plus, repli déterministe tracé) est conservée ; les variantes testées
portent sur la fenêtre, le pas et l'écart.

Chaque annotation produite est une **zone** fusionnée. Une zone recouvre aussi les
intervalles entre détections : une montée prolongée peut chevaucher une courte
descente, et c'est le 04 qui arbitre.

## 03bis — détection par IA (forêt, lacets)

Le LLM vision regarde une image et décide si le phénomène est présent.
Ce n'est pas un calcul : c'est de la perception, comparée à une référence
algorithmique (portions forêt OSM du 03bis-A, importées ; détecteur de virages pour les lacets).
L'intérêt d'une fenêtre glissante pour ces deux détections reste à évaluer.

## Caractéristiques V2

### Direction de pente

```text
montee XOR descente
```

Une portion finale ne peut avoir qu'une seule direction.

### Intensité de pente

```text
pente_douce XOR forte_pente
```

Une portion finale ne peut avoir qu'une seule intensité.

### Géométrie

```text
lacets
```

`sinuosite` est retirée de la V2.

### Terrain

```text
foret
```

La forêt est détectée indépendamment avec OpenStreetMap (03bis-A), puis par IA
vision (03bis-B, expérimental).

## Pourquoi le notebook 03bis ?

Le GPX contient latitude, longitude et altitude, mais ne décrit pas directement
l'occupation du sol.

Le terrain dépend donc d'une source géographique externe.

Le 03bis regroupe aussi la détection des lacets par IA : comme la forêt, c'est
un phénomène que le LLM vision reconnaît sur une image plutôt qu'un calcul.

Le notebook 03bis produit les mêmes objets conceptuels que le notebook 03 :

```json
{
  "feature": "foret",
  "family": "terrain",
  "start_m": 1000,
  "end_m": 1450,
  "resolution_m": 10,
  "confidence": 0.84,
  "metrics": {
    "source": "OpenStreetMap"
  }
}
```

Le notebook 04 peut donc fusionner des annotations provenant de sources différentes.

## Forêt OSM

Tags utilisés :

```text
natural=wood
landuse=forest
landcover=trees
```

Le détecteur :

1. télécharge les polygones boisés autour de la route ;
2. projette les géométries dans un CRS UTM métrique ;
3. construit un corridor de 10 m autour de chaque segment de route ;
4. calcule la proportion du corridor couverte par la forêt ;
5. classe le segment en forêt si cette proportion dépasse 50 % ;
6. fusionne les segments forestiers consécutifs.

## Résolution des contradictions dans l'Agent 2

Les détections multi-échelles peuvent se chevaucher.

Exemple :

```text
montee 100 m
descente 50 m
```

sur le même intervalle.

Le système agrège les preuves et calcule un score par caractéristique.

Un petit bonus est accordé quand plusieurs résolutions soutiennent la même
caractéristique.

Si les scores de deux caractéristiques incompatibles sont nettement différents,
le meilleur score gagne.

S'ils sont proches, la pente locale du segment sert d'arbitre déterministe.

Le LLM n'intervient pas dans cette résolution.

## Sortie structurée d'une portion

```json
{
  "start_m": 300,
  "end_m": 620,
  "slope_direction": "montee",
  "slope_intensity": "forte_pente",
  "geometry_features": ["lacets"],
  "terrain_features": ["foret"],
  "annotations": [
    "montee",
    "forte_pente",
    "lacets",
    "foret"
  ]
}
```

Cette représentation rend structurellement impossibles :

```text
montee + descente
pente_douce + forte_pente
```

## Agent 3

L'Agent 3 reçoit la structure finale et la verbalise.

Exemple :

```text
Entre 300 et 620 m, l'itinéraire effectue une forte montée en forêt
à travers une succession de lacets.
```

L'Agent 3 n'a pas le droit de déduire :

- ombre ;
- panorama ;
- nature du sentier ;
- humidité ;
- type d'essence forestière ;

sauf si une source future fournit explicitement cette information.
