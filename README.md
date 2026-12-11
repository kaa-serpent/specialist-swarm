# Specialist Swarm — Veille économique : outils de crochetage

Fork de [rosscrooke/specialist-swarm](https://github.com/rosscrooke/specialist-swarm), adapté en équipe d'**intelligence économique** basée sur [Claude Managed Agents multi-agent](https://platform.claude.com/docs/en/managed-agents/multi-agent) (research preview : votre workspace doit y avoir accès).

Un **Directeur de veille** (coordinateur) répartit le travail à 5 spécialistes, puis livre une **page HTML** : compte-rendu (FR + executive summary EN), classement par score, sources et images.

| Agent | Rôle | Skill |
| --- | --- | --- |
| Scout Web | cherche en zh / en / fr / bg / uk, récupère les images | `source-playbook`, `extraction-schema` |
| Extracteur | pages → fiches JSON | `extraction-schema` |
| Vérificateur | déduplique, recoupe, note la fiabilité | `cross-verification` |
| Analyste Marché | acteurs, prix, tendances, risques | — |
| Scoreur | classement sur 100 | `scoring-grid` |
| Directeur (coordinateur) | orchestre, produit le HTML | `html-report` |

Périmètre : veille légale (fabricants, produits, prix, distribution, réglementation, salons). Aucun tutoriel d'effraction.

## Utilisation

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env        # puis renseigner ANTHROPIC_API_KEY (jamais commité)

# Une seule fois (les IDs sont stockés dans des fichiers .*_id ignorés par git)
.venv/bin/python create_specialists.py
.venv/bin/python create_coordinator.py
.venv/bin/python upload_skills.py
.venv/bin/python setup_environment.py

# À chaque veille
.venv/bin/python run_veille.py --sujet "nouveaux fabricants de lock picks" --periode "6 mois" --top 15
```

Résultats dans `outputs/` : `rapport-veille.html`, `ranking.json`, `coordinator-transcript.txt`.

## Application web (visuelle)

```bash
.venv/bin/python server.py        # puis ouvrir http://127.0.0.1:8000
```

- **Lancer la veille** : brief → les agents apparaissent en direct (nœuds, délégations, requêtes qui flottent, flux d'événements, compteurs, phases) puis une galerie du classement avec images, scores et lien vers le rapport HTML complet.
- **Rejouer la dernière session** : rediffuse une session terminée, accélérée, **sans coût** (idéal pour une démo). `http://127.0.0.1:8000/?demo=1` la lance automatiquement.
- **Maquette hors-ligne** : `http://127.0.0.1:8000/?mock=1` joue une session scénarisée locale (aucune API).
- **Rapports précédents** : un clic rouvre la galerie d'un ancien run.
- Le serveur n'écoute qu'en local (127.0.0.1) : la clé API reste côté serveur, jamais envoyée au navigateur.

## Personnaliser
- Sources, langues, requêtes : `skills/source-playbook/SKILL.md`
- Critères et pondérations du classement : `skills/scoring-grid/SKILL.md`
- Mise en page du rapport : `skills/html-report/SKILL.md`
- Après modification d'un skill ou d'un prompt, relancer `upload_skills.py` / recréer les agents.
