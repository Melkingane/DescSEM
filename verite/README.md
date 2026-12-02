# Vérité terrain — annotations faites à la main

Ces fichiers servent de **référence** pour évaluer le pipeline (03 pente,
03bis forêt et lacets) et, plus tard, de source d'exemples pour le LLM.
Ils sont versionnés (contrairement à `data/`).

## Un parcours = deux fichiers

```text
verite/
├── <nom>.gpx    le GPX annoté (copie de celui passé dans data/input/)
└── <nom>.csv    les annotations
```

## Format du CSV

```text
feature,start_m,end_m,commentaire
```

| colonne | contenu |
|---|---|
| `feature` | `montee`, `descente`, `pente_douce`, `forte_pente`, `lacets`, `foret` |
| `start_m`, `end_m` | distances le long du parcours, en mètres, lues dans `data/output/route_resampled.csv` (sortie du 02) |
| `commentaire` | libre, facultatif (doute, lieu, source…) |

Règles :

- une ligne par zone ; une même portion peut avoir plusieurs lignes
  (ex. `montee` et `forte_pente` sur 300–620 m) ;
- **plat = aucune ligne** de pente ; pas de `montee` et `descente` sur la même portion ;
- seuils à respecter pour la pente : plat < 3 % ≤ pente douce < 10 % ≤ forte pente ;
- annoter ce qu'on **voit sur le terrain**, pas ce que le pipeline produit ;
- en cas de doute, l'écrire dans `commentaire` plutôt que de deviner.

## Comment lire les distances

**Le plus simple : le notebook `02BIS_VERITE_TERRAIN.ipynb`** (après le 02) prépare
les fichiers, le profil quadrillé, les couches QGIS, et vérifie le CSV. Sinon, à la main :

1. Exécuter le notebook 02 sur le GPX : il produit `route_resampled.csv`
   (un point tous les 10 m, colonne `distance_m`) et le profil altimétrique.
2. **Pente, montée, descente** : lire les limites sur le profil altimétrique du 02.
3. **Forêt, lacets** : ouvrir `route_resampled.csv` dans QGIS
   (Couche → Texte délimité, X = `lon`, Y = `lat`, EPSG:4326), étiqueter par
   `distance_m`, fond orthophoto IGN ou OSM.

Attention : un GPX révèle des lieux réels. Vérifier que le dépôt peut les contenir
avant de commiter un parcours personnel.
