"""Export commun aux notebooks 02bis et 03bis."""

import bisect
import csv
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


COUCHES = {
    "ia": ("IA", "#0067C5", 1.45),
    "osm": ("OSM", "#DC5700", -1.45),
    "terrain": ("Vérité terrain", "#00804A", 0),
}


def _python_qgis():
    if os.environ.get("QGIS_PYTHON"):
        return os.environ["QGIS_PYTHON"]
    if os.name == "nt":
        racine = Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        for nom in ("python-qgis-ltr.bat", "python-qgis.bat"):
            candidats = sorted(racine.glob(f"QGIS */bin/{nom}"))
            if candidats:
                return str(candidats[-1])
            if shutil.which(nom):
                return shutil.which(nom)
        return None
    return sys.executable


def exporter_forets(route_csv, *, ia=None, osm=None, terrain=None, modele="IA", dossier_sortie=None):
    """Une source omise conserve sa couche sur le même trajet. Une liste vide la vide."""
    route_csv = Path(route_csv).resolve()
    dossier = Path(dossier_sortie).resolve() if dossier_sortie else route_csv.parent / "verite_qgis"
    dossier.mkdir(parents=True, exist_ok=True)
    sources = {}
    if ia is not None:
        sources["ia"] = [(float(a), float(b), modele) for a, b in ia]
    if osm is not None:
        sources["osm"] = [(float(a), float(b), "OpenStreetMap") for a, b in osm]
    if terrain is not None:
        sources["terrain"] = [
            (float(r.start_m), float(r.end_m), str(getattr(r, "commentaire", "")))
            for r in terrain.fillna("").itertuples() if str(r.feature).strip() == "foret"
        ]
    python = _python_qgis()
    if not python:
        print("Export QGIS ignoré. Indiquer le chemin du Python de QGIS dans QGIS_PYTHON.")
        return
    # PyQGIS utilise son propre Python. Attendre la fermeture des fichiers avant publication.
    with tempfile.TemporaryDirectory(dir=dossier) as travail:
        tmp = Path(travail)
        (tmp / "sources.json").write_text(json.dumps(sources, allow_nan=False), encoding="utf-8")
        shutil.copyfile(__file__, tmp / "export_forets_qgis.py")
        shutil.copyfile(route_csv, tmp / "route.csv")
        try:
            resultat = subprocess.run(
                [python, "export_forets_qgis.py"], cwd=tmp, capture_output=True,
                env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONUTF8": "1"},
                encoding="utf-8", errors="replace", timeout=120,
            )
            if resultat.returncode:
                print("Échec de l’export QGIS. Vérifier QGIS_PYTHON.", resultat.stderr[-900:])
                return
            try:
                (tmp / "forets.gpkg").replace(dossier / "forets.gpkg")
            except PermissionError:
                # Windows peut bloquer le remplacement lorsque la carte est affichée.
                maj = subprocess.run(
                    [python, "export_forets_qgis.py", "--mettre-a-jour"], cwd=tmp,
                    capture_output=True, encoding="utf-8", errors="replace", timeout=120,
                    env={**os.environ, "PYTHONUTF8": "1"},
                )
                if maj.returncode:
                    print("GeoPackage verrouillé. Fermer le projet puis relancer l’export.",
                          maj.stderr[-600:])
                    return
                print("Couches actualisées sur place. Recharger la carte dans QGIS.")
            (tmp / "comparaison_forets.qgz").replace(dossier / "comparaison_forets.qgz")
        except (OSError, subprocess.TimeoutExpired) as exc:
            print("Export QGIS incomplet. Vérifier QGIS_PYTHON et fermer le projet ouvert.", exc)
            return
        print(resultat.stdout.strip())
        print("Projet QGIS mis à jour :", dossier / "comparaison_forets.qgz")


def _creer_projet():
    from qgis.core import (
        QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsFeature,
        QgsField, QgsGeometry, QgsLineSymbol, QgsPointXY, QgsProject, QgsReferencedRectangle,
        QgsSingleSymbolRenderer, QgsVectorFileWriter, QgsVectorLayer, Qgis,
    )
    from qgis.PyQt.QtCore import QVariant

    app = QgsApplication([], False)
    if os.environ.get("QGIS_PREFIX_PATH"):
        app.setPrefixPath(os.environ["QGIS_PREFIX_PATH"], True)
    app.initQgis()
    tmp = Path.cwd()
    gpkg = tmp / "forets.gpkg"
    ancien = tmp.parent / gpkg.name
    projet = QgsProject.instance()
    projet.setFilePathStorage(Qgis.FilePathType.Relative)
    projet.setTitle("Comparaison des traversées forestières")
    projet.setCrs(QgsCoordinateReferenceSystem("EPSG:2154"))
    sources = json.loads((tmp / "sources.json").read_text(encoding="utf-8"))
    with (tmp / "route.csv").open(encoding="utf-8-sig", newline="") as fichier:
        route = list(csv.DictReader(fichier))
    distances = [float(r["distance_m"]) for r in route]
    points = [QgsPointXY(float(r["lon"]), float(r["lat"])) for r in route]
    if len(points) < 2 or any(a >= b for a, b in zip(distances, distances[1:])):
        raise ValueError("La trace doit comporter au moins deux distances croissantes.")

    def point(m):
        i = min(bisect.bisect_right(distances, m) - 1, len(points) - 2)
        t = (m - distances[i]) / (distances[i + 1] - distances[i])
        a, b = points[i:i + 2]
        return QgsPointXY(a.x() + t * (b.x() - a.x()), a.y() + t * (b.y() - a.y()))

    def portion(a, b):
        milieu = points[bisect.bisect_right(distances, a):bisect.bisect_left(distances, b)]
        return QgsGeometry.fromPolylineXY([point(a), *milieu, point(b)])

    # Le fond gris est intégré au GeoPackage pour détecter les changements de GPX.
    if ancien.exists() and set(sources) != set(COUCHES):
        trace = QgsVectorLayer(f"{ancien}|layername=itineraire", "trace", "ogr")
        if not trace.isValid():  # Premier projet, créé avec une trace GeoJSON séparée.
            trace = QgsVectorLayer(str(tmp.parent / "trace.geojson"), "trace", "ogr")
        ligne = next(trace.getFeatures(), None) if trace.isValid() else None
        if ligne and ligne.geometry().asPolyline() == points:
            for cle in COUCHES.keys() - sources.keys():
                couche = QgsVectorLayer(f"{ancien}|layername=foret_{cle}", cle, "ogr")
                if couche.isValid():
                    sources[cle] = [(f["debut_m"], f["fin_m"], str(f["commentaire"] or ""))
                                    for f in couche.getFeatures()]

    def style(couche, couleur, decalage=0, largeur=1.1):
        symbole = QgsLineSymbol.createSimple({
            "line_color": couleur, "line_width": str(largeur),
            "capstyle": "round", "joinstyle": "round",
        })
        symbole.symbolLayer(0).setOffset(decalage)
        couche.setRenderer(QgsSingleSymbolRenderer(symbole))

    def enregistrer(memoire, nom):
        options = QgsVectorFileWriter.SaveVectorOptions()
        options.driverName = "GPKG"
        options.layerName = nom
        if gpkg.exists():
            options.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
        code, erreur, *_ = QgsVectorFileWriter.writeAsVectorFormatV3(
            memoire, str(gpkg), projet.transformContext(), options)
        if code != QgsVectorFileWriter.NoError:
            raise RuntimeError(erreur)
        couche = QgsVectorLayer(f"{gpkg}|layername={nom}", memoire.name(), "ogr")
        if not couche.isValid() or couche.featureCount() != memoire.featureCount():
            raise RuntimeError(f"Couche incomplète : {nom}")
        projet.addMapLayer(couche)
        return couche

    fond = QgsVectorLayer("LineString?crs=EPSG:4326", "Itinéraire", "memory")
    ligne = QgsFeature()
    ligne.setGeometry(QgsGeometry.fromPolylineXY(points))
    if not fond.dataProvider().addFeature(ligne):
        raise RuntimeError("Échec de création du tracé")
    fond.updateExtents()
    trace = enregistrer(fond, "itineraire")
    style(trace, "#777E89", largeur=0.5)
    for cle, (titre, couleur, decalage) in COUCHES.items():
        memoire = QgsVectorLayer("LineString?crs=EPSG:4326", f"Forêt · {titre}", "memory")
        fournisseur = memoire.dataProvider()
        fournisseur.addAttributes([
            QgsField("portion", QVariant.Int), QgsField("source", QVariant.String),
            QgsField("debut_m", QVariant.Double), QgsField("fin_m", QVariant.Double),
            QgsField("longueur_m", QVariant.Double), QgsField("commentaire", QVariant.String),
        ])
        memoire.updateFields()
        for numero, (a, b, commentaire) in enumerate(sources.get(cle, []), 1):
            if not (math.isfinite(a) and math.isfinite(b) and distances[0] <= a < b <= distances[-1] + 20):
                raise ValueError(f"Portion {titre} invalide : {a}–{b} m")
            b = min(b, distances[-1])
            if a >= b:
                continue
            entite = QgsFeature(memoire.fields())
            entite.setAttributes([numero, titre, a, b, b - a, commentaire])
            entite.setGeometry(portion(a, b))
            if not fournisseur.addFeature(entite):
                raise RuntimeError(f"Échec d’écriture de {titre}, portion {numero}")
        memoire.updateExtents()
        couche = enregistrer(memoire, "foret_" + cle)
        style(couche, couleur)
        erreur = couche.saveStyleToDatabase(cle, titre, True, "")
        if erreur:
            raise RuntimeError(erreur)
        style(couche, couleur, decalage)
        print(f"{titre} : {couche.featureCount()} portion(s)")
    emprise = QgsCoordinateTransform(trace.crs(), projet.crs(), projet.transformContext()).transformBoundingBox(trace.extent())
    emprise.scale(1.15)
    projet.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(emprise, projet.crs()))
    if not projet.write(str(tmp / "comparaison_forets.qgz")):
        raise RuntimeError(projet.error())
    projet.clear()


def _mettre_a_jour():
    """Conserver les couches ouvertes par QGIS et remplacer leurs entités ensemble."""
    from osgeo import ogr

    ogr.UseExceptions()
    source = ogr.Open("forets.gpkg")
    destination = ogr.Open(str(Path.cwd().parent / "forets.gpkg"), 1)
    if not source or not destination:
        raise RuntimeError("Ouverture du GeoPackage impossible")
    destination.StartTransaction()
    try:
        for nom in ["itineraire", *("foret_" + cle for cle in COUCHES)]:
            entree = source.GetLayerByName(nom)
            sortie = destination.GetLayerByName(nom)
            if sortie is None:
                # Le premier projet utilisait une trace GeoJSON extérieure.
                if nom != "itineraire":
                    raise ValueError(f"Couche manquante : {nom}")
                sortie = destination.CreateLayer(nom, entree.GetSpatialRef(), entree.GetGeomType())
            else:
                for identifiant in [f.GetFID() for f in sortie]:
                    sortie.DeleteFeature(identifiant)
            for f in entree:
                entite = ogr.Feature(sortie.GetLayerDefn())
                entite.SetFrom(f)
                sortie.CreateFeature(entite)
            if sortie.GetFeatureCount() != entree.GetFeatureCount():
                raise RuntimeError(f"Mise à jour incomplète : {nom}")
        destination.CommitTransaction()
    except Exception:
        destination.RollbackTransaction()
        raise


if __name__ == "__main__":
    if "--mettre-a-jour" in sys.argv:
        _mettre_a_jour()
    else:
        _creer_projet()
