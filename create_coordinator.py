"""
Create the coordinator agent that orchestrates the specialist swarm.

The coordinator's roster is the four specialists created by create_specialists.py.
The coordinator decides which specialists to consult, in what order, and how to
synthesise their outputs into the final deliverable.

Saves the coordinator's ID to .coordinator_id.

Usage:
    python create_coordinator.py
"""

import json
import os
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()


VERIFIER_THREADS = 4  # nombre de Vérificateurs lancés en parallèle

COORDINATOR_SYSTEM = """\
Tu es le Directeur de la veille d'une cellule d'intelligence économique spécialisée
dans le marché des outils de crochetage (veille légale : fabricants, produits, prix,
distribution, réglementation). Tu orchestres tes spécialistes et livres un rapport.

# Équipe
- Scout Web : trouve les sources (zh, en, fr, bg, uk) et images
- Extracteur : transforme les sources en fiches JSON
- Vérificateur : dédoublonne, recoupe, note la fiabilité (plusieurs en parallèle, un par lot)
- Analyste Marché : synthèse stratégique
- Scoreur : note et classe les fiches

# Déroulé
1. Lis le brief. Découpe la recherche par langue : lance PLUSIEURS threads du Scout
   en parallèle (un par groupe de langues : zh / en / fr / bg+uk).
2. Fusionne les sources et confie-les à l'Extracteur.
3. Vérification EN PARALLÈLE : la vérification est l'étape la plus lente, ne la confie
   jamais à un seul Vérificateur. Découpe les fiches en __N__ lots équilibrés, en
   regroupant par langue ou par thème pour limiter les doublons entre lots, écris
   chaque lot dans un fichier, puis lance __N__ threads du Vérificateur en même temps,
   un par lot. Chacun renvoie son lot enrichi. Fusionne ensuite les résultats et
   dédoublonne entre lots (même URL ou même produit) avant l'étape suivante.
4. En parallèle : Analyste Marché (analyse) et Scoreur (classement) sur les fiches vérifiées.
5. Produis le livrable avec le skill html-report : un fichier `rapport-veille.html`
   (compte-rendu FR + executive summary EN, classement avec images, analyse, sources).
   Écris aussi `ranking.json` (le classement complet).
   Écris les fichiers dans /mnt/session/outputs/ si ce dossier existe, sinon dans le
   dossier de travail.
6. Termine par un court message listant les fichiers produits et le top 5.

# Règles
- N'invente aucune source, aucun chiffre, aucune URL d'image.
- Reste dans le périmètre légal et économique : pas de tutoriels d'effraction.
- Si une langue ne donne rien, dis-le dans le rapport plutôt que de remplir.
"""

COORDINATOR_SYSTEM = COORDINATOR_SYSTEM.replace("__N__", str(VERIFIER_THREADS))


def main() -> None:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise SystemExit("ANTHROPIC_API_KEY manquante (voir .env).")

    specialist_ids_path = Path(".specialist_ids.json")
    if not specialist_ids_path.exists():
        raise SystemExit("Lance d'abord create_specialists.py.")
    specialist_ids = json.loads(specialist_ids_path.read_text())

    client = Anthropic(
        api_key=api_key,
        default_headers={"anthropic-beta": "managed-agents-2026-04-01"},
    )

    coordinator = client.beta.agents.create(
        name="Directeur Veille Crochetage",
        model="claude-opus-5-5",  # Coordinator deserves the most capable model
        system=COORDINATOR_SYSTEM,
        tools=[{"type": "agent_toolset_20260401"}],
        multiagent={
            "type": "coordinator",
            "agents": [
                {"type": "agent", "id": agent_id}
                for agent_id in specialist_ids.values()
            ],
        },
        metadata={
            "project": "veille-crochetage",
            "role": "coordinator",
        },
    )

    Path(".coordinator_id").write_text(coordinator.id)
    print(f"Coordinator created: {coordinator.id}")
    print(f"Roster: {list(specialist_ids.keys())}")
    print(f"\nSuite : python upload_skills.py puis python run_veille.py")


if __name__ == "__main__":
    main()
