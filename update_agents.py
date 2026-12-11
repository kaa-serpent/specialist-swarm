"""
Pousse les prompts actuels (create_specialists.py / create_coordinator.py) vers les
agents DÉJÀ créés, sans les recréer : leurs IDs, skills et roster sont conservés.

Usage: python update_agents.py
"""
import json
import os
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

import create_coordinator
import create_specialists

load_dotenv()


def main() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY manquante (voir .env).")
    ids = json.loads(Path(".specialist_ids.json").read_text())
    ids["coordinator"] = Path(".coordinator_id").read_text().strip()
    prompts = {s["key"]: s["system"] for s in create_specialists.SPECIALISTS}
    prompts["coordinator"] = create_coordinator.COORDINATOR_SYSTEM

    client = Anthropic(default_headers={"anthropic-beta": "managed-agents-2026-04-01"})
    for key, agent_id in ids.items():
        cur = client.beta.agents.retrieve(agent_id)
        if cur.system == prompts[key]:
            print(f"  {key:12s} déjà à jour")
            continue
        client.beta.agents.update(agent_id, version=cur.version, system=prompts[key])
        print(f"  {key:12s} mis à jour")


if __name__ == "__main__":
    main()
