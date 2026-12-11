---
name: scoring-grid
description: Grille de notation pondérée pour classer les informations de veille outils de crochetage par importance. À utiliser pour produire le ranking final.
---

# Grille de scoring (score final sur 100)

Chaque critère noté de 0 à 5 :

| Critère | Poids | Question |
| --- | --- | --- |
| Pertinence | 30 % | Touche-t-elle directement le marché des outils de crochetage ? |
| Impact business | 25 % | Change-t-elle prix, concurrence, offre, opportunité ou risque ? |
| Fiabilité | 20 % | Reprendre `reliability` et `verification` (non confirmé : max 3) |
| Fraîcheur | 15 % | < 1 mois = 5 ; < 6 mois = 4 ; < 12 mois = 3 ; < 24 mois = 2 ; sinon 1 |
| Actionnabilité | 10 % | Peut-on agir dessus (contacter, comparer, positionner) ? |

`score = 20 × (0.30·P + 0.25·I + 0.20·F + 0.15·Fr + 0.10·A)`

Sortie : liste triée par score décroissant, avec `rank`, `score`, `criteria` (les 5 notes) et une phrase `why` expliquant le classement. Pas d'ex æquo : départager par impact business.
