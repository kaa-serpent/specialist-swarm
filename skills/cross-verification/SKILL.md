---
name: cross-verification
description: Règles de recoupement, de déduplication et de notation de fiabilité des sources pour la veille. À utiliser pour valider ou écarter des fiches avant le scoring.
---

# Vérification croisée

1. **Dédoublonner** : même produit/fait de plusieurs sources → une seule fiche, liste des sources fusionnée (`source_urls`).
2. **Recouper** : un fait important (prix, lancement, réglementation) est « confirmé » s'il apparaît dans ≥ 2 sources indépendantes, sinon « non confirmé ».
3. **Fiabilité de la source** (0-5) : fabricant officiel / texte légal = 5 ; presse reconnue = 4 ; revue spécialisée établie = 3 ; marketplace = 2 ; forum / anonyme = 1 ; site douteux ou spam = 0.
4. **Alertes** : prix aberrant (> 3× ou < 1/3 de la médiane), date incohérente, contenu clairement copié, vendeur de contrefaçons → marquer `flag`.
5. Sortie : pour chaque fiche, ajouter `verification: confirmed|unconfirmed|rejected`, `reliability: 0-5`, `flags: []`. Écarter (`rejected`) les fiches hors périmètre (tutoriels d'effraction, contenu sans valeur économique).
