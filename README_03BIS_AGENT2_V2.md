# Test rapide — 03bis-B (forêt sur orthophoto)

Le 03bis-B ne fait que de la reconnaissance visuelle : le modèle vision regarde
l'orthophoto IGN avec le tracé dessiné dessus. Aucune donnée vectorielle (OSM) ne lui est montrée.

Prérequis : avoir exécuté `02_PRETRAITEMENT_GPX` et `03BIS_A_FORET_OSM`, Internet
(orthophotos IGN, France uniquement), Ollama lancé, et :

```bash
ollama pull qwen3-vl:4b
```

Réglages de la cellule de configuration :

```python
VERITE_CSV_PATH = Path("verite/mon_parcours.csv")   # ou None
VISION_MODEL = "qwen3-vl:4b"    # changer ici pour comparer (ex. qwen3-vl:8b)
MAX_IMAGES = 2                  # essai rapide ; None = tout le parcours
SEGMENT_M = 100.0               # un verdict forêt / pas forêt par tronçon
SEGMENTS_PER_IMAGE = 5          # 500 m de trace par image
```

Vérifier l'aperçu de la première image (tracé magenta, numéros) avant de laisser tourner.

Sorties (jamais la sortie officielle du 03bis-A) :

- `data/output/experiment_b2_ortho_segments.csv` : verdict, confiance et description par tronçon ;
- `data/output/experiment_b2_ortho_result.json` : portions forêt, journal des images, évaluation ;
- `data/output/ortho_b2/` : les images exactement envoyées au modèle.

Les orthophotos sont en cache (`data/cache/ortho/`) : changer de modèle ne les retélécharge pas.
