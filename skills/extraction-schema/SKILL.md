---
name: extraction-schema
description: Schéma JSON standard des fiches d'information (item) pour la veille outils de crochetage. À utiliser pour transformer chaque page web en fiche structurée comparable.
---

# Schéma de fiche

Produire une liste JSON de fiches. Une fiche = un fait ou un produit, pas une page entière.

```json
{
  "id": "item-001",
  "title": "titre court en français",
  "summary_fr": "2-3 phrases en français",
  "summary_en": "2-3 sentences in English",
  "category": "produit | fabricant | prix | distribution | reglementation | salon | communaute | tendance",
  "entities": ["Marque ou entreprise", "..."],
  "key_facts": ["fait chiffré ou vérifiable", "..."],
  "price": {"amount": 0, "currency": "EUR", "unit": "set de 24 pièces"},
  "source_url": "https://...",
  "source_name": "nom du site",
  "source_language": "zh|en|fr|bg|uk",
  "source_type": "fabricant|marketplace|revue|presse|juridique|forum",
  "published_date": "YYYY-MM-DD ou null",
  "image_url": "https://... ou null"
}
```

Règles : traduire en français sans déformer ; conserver les noms propres d'origine (avec translittération si zh/bg/uk) ; `price` = null s'il n'y en a pas ; ne rien inventer.
