"""
Upload each skill in skills/ via the Skills API and attach to the right
specialist agent.

Uses `files_from_dir` (from anthropic.lib) to package the skill directory.
Each skill bundle must contain a SKILL.md at its root with proper YAML
frontmatter (`name` and `description`).

Usage:
    python upload_skills.py
"""

import json
import os
from pathlib import Path

from anthropic import Anthropic
from anthropic.lib import files_from_dir
from dotenv import load_dotenv

load_dotenv()


# skill -> agents (clés de .specialist_ids.json, ou "coordinator")
SKILL_TO_AGENTS = {
    "source-playbook":    ["scout"],
    "extraction-schema":  ["scout", "extractor"],
    "cross-verification": ["verifier"],
    "scoring-grid":       ["scorer"],
    "html-report":        ["coordinator"],
}


def main() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY manquante (voir .env).")
    if not Path(".specialist_ids.json").exists() or not Path(".coordinator_id").exists():
        raise SystemExit("Lance d'abord create_specialists.py puis create_coordinator.py.")

    agent_ids = json.loads(Path(".specialist_ids.json").read_text())
    agent_ids["coordinator"] = Path(".coordinator_id").read_text().strip()

    client = Anthropic()

    # display_title est unique côté API : on réutilise les skills déjà uploadés.
    existing = {s.display_name: s.id for s in client.beta.skills.list(source="custom")}
    uploaded: dict[str, str] = {}

    for skill_name, targets in SKILL_TO_AGENTS.items():
        skill_dir = Path("skills") / skill_name
        if not (skill_dir / "SKILL.md").exists():
            print(f"  skip {skill_name}: pas de SKILL.md")
            continue

        title = skill_name.replace("-", " ").title()
        if title in existing:
            skill_id = existing[title]
            print(f"Skill réutilisé : {skill_name} ({skill_id})")
        else:
            skill_id = client.beta.skills.create(
                display_name=title, files=files_from_dir(str(skill_dir))
            ).id
            print(f"Skill uploadé : {skill_name} -> {skill_id}")
        uploaded[skill_name] = skill_id

        for key in targets:
            agent_id = agent_ids[key]
            current = client.beta.agents.retrieve(agent_id)
            attached = [sk.model_dump(exclude_none=True) for sk in (current.skills or [])]
            if any(sk.get("skill_id") == skill_id for sk in attached):
                print(f"  {key}: déjà attaché")
                continue
            client.beta.agents.update(
                agent_id,
                version=current.version,
                skills=attached
                + [{"type": "custom", "skill_id": skill_id, "version": "latest"}],
            )
            print(f"  {key}: attaché")

    Path(".skill_ids.json").write_text(json.dumps(uploaded, indent=2))
    print("\nSuite : python setup_environment.py puis python run_veille.py")


if __name__ == "__main__":
    main()
