# Nouvelle organisation du 03bis

Le 03bis est la partie **détection par IA** du pipeline : forêt et lacets.
Le notebook 03 ne traite plus que la pente (voir `ARCHITECTURE_V2.md`).

## 03bis-A — Méthode 0 stable

Source fonctionnelle : `03_BIS_TERRAIN_FOREST_OSM_CORRIGE.ipynb` du GitHub.

Rôle :
- récupérer les surfaces forêt OSM ;
- gérer les grandes forêts englobantes ;
- reconstruire les polygones ;
- mesurer la couverture du corridor ;
- produire les annotations officielles pour le notebook 04.

Sorties :
- `terrain_forest_annotations.json` — sortie officielle ;
- `forest_osm_union.geojson` — géométrie partagée avec les expériences ;
- `forest_osm_context.json` — métadonnées de récupération.

## 03bis-B — Détection visuelle par IA

Ne refait pas Overpass et ne modifie jamais la sortie officielle.

Contient :
- référence : portions forêt du 03bis-A importées (mesure uniquement, jamais montrées au modèle) ;
- forêt sur orthophoto IGN : le modèle vision voit l'image aérienne avec le tracé
  découpé en tronçons de 100 m numérotés, et dit pour chacun « forêt » ou non
  (aucune donnée OSM ne lui est montrée) ;
- évaluation contre le 03bis-A et contre la vérité terrain (`verite/`) ;
- Lacets (prévu) : LLM vision sur une image du tracé, comparé au détecteur
  algorithmique de virages `detect_switchbacks`, retiré du notebook 03 et
  récupérable dans l'historique git (commit `33d235b`).

## Pourquoi deux notebooks ?

La méthode 0 est déjà fonctionnelle. Les expériences IA sont encore exploratoires.
Les séparer évite qu'une expérience :
- casse la récupération OSM ;
- remplace accidentellement `terrain_forest_annotations.json` ;
- oblige à refaire les appels réseau ;
- rende difficile la comparaison scientifique.

Le lien entre les deux est explicite :

```text
03bis-A
  └── forest_osm_union.geojson
           ↓
03bis-B
```
