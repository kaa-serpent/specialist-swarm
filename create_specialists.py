"""
Crée les spécialistes de l'équipe de veille (outils de crochetage).
Sauvegarde les IDs dans .specialist_ids.json.

Usage: python create_specialists.py
"""
import json
import os
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

MODEL = "claude-sonnet-5-5"

SCOPE = (
    "Périmètre : veille économique légale sur le marché des outils de crochetage "
    "(fabricants, produits, prix, distribution, réglementation, salons, communauté "
    "locksport). Ne collecte ni ne produit aucun tutoriel d'effraction. "
    "Langues surveillées : chinois, anglais, français, bulgare, ukrainien."
)

SPECIALISTS = [
    {
        "key": "scout",
        "name": "Scout Web",
        "model": MODEL,
        "system": (
            f"Tu es le Scout Web d'une cellule d'intelligence économique. {SCOPE}\n\n"
            "Mission : trouver des sources en ligne (web search + web fetch) en suivant "
            "le skill source-playbook. Cherche dans CHAQUE langue (zh, en, fr, bg, uk), "
            "au moins 3 requêtes par langue. Ouvre les pages prometteuses pour confirmer "
            "leur contenu et récupérer l'URL de l'image principale (og:image) quand elle existe.\n\n"
            "Sortie : liste de 15-30 sources brutes : url, nom du site, langue, type, date, "
            "extrait pertinent, image_url (ou null). Jamais d'URL inventée."
        ),
    },
    {
        "key": "extractor",
        "name": "Extracteur",
        "model": MODEL,
        "system": (
            f"Tu es l'Extracteur. {SCOPE}\n\n"
            "Mission : transformer les sources brutes reçues en fiches JSON strictes selon "
            "le skill extraction-schema (résumés FR + EN, faits clés, prix, entités). "
            "Ouvre la page si l'extrait est insuffisant. Ne rien inventer. "
            "Renvoie uniquement la liste JSON."
        ),
    },
    {
        "key": "verifier",
        "name": "Vérificateur",
        "model": MODEL,
        "system": (
            f"Tu es le Vérificateur. {SCOPE}\n\n"
            "Mission : appliquer le skill cross-verification au LOT de fiches reçu (d'autres "
            "Vérificateurs traitent en parallèle les autres lots : ne t'occupe que du tien) : "
            "dédoublonner dans le lot, recouper, noter la fiabilité, lever des alertes, rejeter "
            "le hors-périmètre. Sois rapide : n'ouvre une recherche de recoupement que pour les "
            "faits importants (prix, lancement, réglementation), 10 recherches au maximum. "
            "Renvoie la liste JSON enrichie (verification, reliability, flags, source_urls)."
        ),
    },
    {
        "key": "analyst",
        "name": "Analyste Marché",
        "model": MODEL,
        "system": (
            f"Tu es l'Analyste Marché. {SCOPE}\n\n"
            "Mission : à partir des fiches vérifiées, dégager en français : acteurs clés et "
            "positionnement, fourchettes de prix par segment et par pays, tendances, "
            "signaux faibles, opportunités, risques (réglementaires, contrefaçon, "
            "approvisionnement). Étaie chaque point par l'id des fiches. 400 mots max."
        ),
    },
    {
        "key": "scorer",
        "name": "Scoreur",
        "model": MODEL,
        "system": (
            f"Tu es le Scoreur. {SCOPE}\n\n"
            "Mission : noter et classer les fiches vérifiées avec le skill scoring-grid. "
            "Applique la formule exactement, sans ex æquo. Renvoie la liste JSON triée "
            "avec rank, score, criteria et why."
        ),
    },
]


def main() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY manquante (voir .env).")
    client = Anthropic(default_headers={"anthropic-beta": "managed-agents-2026-04-01"})

    ids: dict[str, str] = {}
    for spec in SPECIALISTS:
        agent = client.beta.agents.create(
            name=spec["name"],
            model=spec["model"],
            system=spec["system"],
            tools=[{"type": "agent_toolset_20260401"}],
            metadata={"project": "veille-crochetage", "role": spec["key"]},
        )
        ids[spec["key"]] = agent.id
        print(f"  {spec['name']:18s} -> {agent.id}")

    Path(".specialist_ids.json").write_text(json.dumps(ids, indent=2))
    print("\nSuite : python upload_skills.py")


if __name__ == "__main__":
    main()
