# AGENTS.md — consignes pour les assistants de code

Tout le projet est décrit dans `README.md` : lis-le avant de modifier quoi que ce soit.
Langue du projet (code, notebooks, docs, messages de commit) : français.

## Règles

- Le LLM ne calcule jamais : tout calcul reste en Python déterministe. Toute décision LLM est validée, tracée et a un repli (`source: fallback`) jamais attribué au LLM.
- Lire le notebook concerné et ses fichiers d'entrée et de sortie avant de modifier ; préserver les schémas JSON décrits dans le README.
- Prompts : réponse JSON uniquement, aucune valeur d'exemple dans les schémas, ne jamais donner au modèle la réponse qu'il doit trouver (OSM, référence, vérité terrain).
- Le code expérimental (03bis-B) n'écrase jamais une sortie officielle (`terrain_forest_annotations.json`).
- Tester sans Ollama : un `OLLAMA_URL` injoignable fait passer le 03 et le 05 par leur repli. Tester 02 → 03 → 04 → 05 sur un GPX synthétique dont les pentes sont connues.
- Travailler sur une branche ; ne jamais commiter ni pousser sur `main` sans accord explicite. Ne pas commiter `data/`, `.DS_Store`, ni de GPX personnel sans vérifier que le dépôt peut le contenir.
- Pas de framework agentique ni de base de données. Ne pas recréer le notebook 06 (pipeline complet), retiré volontairement.
- Un seul fichier de documentation : `README.md`. Le mettre à jour plutôt que d'en créer un autre.
