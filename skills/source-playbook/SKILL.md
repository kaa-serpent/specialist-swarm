---
name: source-playbook
description: Playbook de veille multilingue sur le marché des outils de crochetage (lock picks, tension wrenches, bump keys, pick guns, locksport). À utiliser pour décider où chercher, avec quelles requêtes, dans quelle langue (zh, en, fr, bg, uk), et comment récupérer des images produit.
---

# Playbook de sources — outils de crochetage (marché & concurrence)

Périmètre : veille économique légale (fabricants, produits, prix, distribution, réglementation, salons, communauté locksport). On ne collecte PAS de tutoriels d'effraction ni d'informations visant des cibles réelles.

## Langues de recherche
| Langue | Pourquoi | Exemples de requêtes |
| --- | --- | --- |
| zh | Principaux fabricants / OEM | 开锁工具 厂家, 撬锁工具套装 批发, 锁匠工具 出口, 1688 开锁工具 |
| en | Marché mondial, communauté locksport, revues produit | lock pick set review 2026, locksport manufacturer, Sparrows / Peterson / SouthOrd / Covert Instruments new release |
| fr | Marché français, réglementation, serruriers | crochets de serrurier vente, outils d'ouverture serrurerie fournisseur, législation crochetage France |
| bg | Distributeurs et quincaillerie Balkans | комплект шперхаки, инструменти за ключари, шперц за брави цена |
| uk | Marché ukrainien, importateurs | відмички набір купити, інструменти для слюсаря замків, відмички ціна |

## Types de sources (par ordre de valeur)
1. Sites fabricants / catalogues / communiqués (nouveautés, gammes, prix)
2. Marketplaces et grossistes (Alibaba, 1688, AliExpress, Amazon, eBay, Prom.ua, OLX, emag.bg) : prix, volumes, vendeurs
3. Revues produit et chaînes spécialisées (blogs locksport, forums type r/lockpicking, vidéos)
4. Presse économique / sécurité, salons (Security Essen, Intersec, Milipol)
5. Textes juridiques et douanes (restrictions de vente, import)

## Règles
- Pour chaque langue, lancer au moins 3 requêtes différentes (produit, entreprise, prix/réglementation).
- Garder l'URL exacte, la langue d'origine, la date de publication.
- Pour chaque résultat utile, récupérer UNE URL d'image représentative (balise `og:image` ou image produit principale). Ne jamais inventer d'URL d'image : si introuvable, mettre `null`.
- Ignorer le contenu périmé de plus de 24 mois sauf s'il s'agit d'une référence de marché.
