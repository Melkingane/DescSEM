# Test rapide — 03bis-B (détection visuelle)

Le 03bis-B ne contient que la partie vision (le test vectoriel A a été retiré).

Prérequis : avoir exécuté `03BIS_A_FORET_OSM.ipynb`, Ollama lancé, et :

```bash
ollama pull qwen3-vl:4b
```

Puis lancer le notebook du haut vers le bas. Réglages de la cellule de configuration :

```python
RUN_VISUAL_OSM_TEST = True      # test B1 : carte abstraite route + polygones OSM
VISION_MODEL = "qwen3-vl:4b"    # changer ici pour comparer (ex. qwen3-vl:8b)
```

Sans Ollama ou sans le modèle, le test est marqué `llm_error` et n'est pas évalué ;
le notebook va jusqu'au bout.

La référence est la sortie officielle du 03bis-A (`terrain_forest_annotations.json`),
importée sans recalcul. Elle mesure précision, rappel et IoU linéaire
(`null` quand la mesure n'a pas de sens, par ex. rien à trouver).
