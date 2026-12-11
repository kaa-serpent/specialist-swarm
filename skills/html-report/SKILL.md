---
name: html-report
description: Gabarit et règles pour produire le rapport de veille en une page HTML autonome, lisible, avec compte-rendu, classement, sources et images. À utiliser pour le livrable final.
---

# Rapport HTML

Produire UN fichier `rapport-veille.html` autonome (CSS inline dans `<style>`, aucun JS requis, aucune dépendance externe hormis les images distantes).

## Structure
1. **En-tête** : titre, date, périmètre, langues surveillées (zh/en/fr/bg/uk).
2. **Compte-rendu exécutif** (français) : 5-8 puces, suivi d'un bloc « Executive summary » en anglais (3-5 puces).
3. **Chiffres clés** : nombre de sources, d'informations retenues, répartition par langue et par catégorie (simples barres CSS).
4. **Classement** : cartes numérotées par rang, avec : image (`<img loading="lazy" alt="...">` si `image_url` non null, sinon pas d'image), titre, score /100, badge catégorie, badge « confirmé » / « non confirmé », résumé FR, faits clés, lien vers la source (nom + URL + langue d'origine).
5. **Analyse** : tendances, concurrents, opportunités, risques/réglementation.
6. **Sources** : liste complète numérotée, groupée par langue.
7. **Méthodologie** : une courte note sur la grille de scoring.

## Style
Police système, largeur max 960 px, fond clair, cartes avec ombre légère, contraste AA, responsive (grille CSS), `<img>` avec `onerror="this.style.display='none'"`. Ne jamais afficher d'image dont l'URL n'a pas été fournie par une fiche.
