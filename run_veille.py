"""
Lance l'équipe de veille sur un brief et télécharge les livrables
(rapport-veille.html, ranking.json) dans outputs/.

Usage:
    python run_veille.py
    python run_veille.py --sujet "nouveaux fabricants de lock picks" --top 15
"""
import argparse
import os
import time
from pathlib import Path

from anthropic import Anthropic, APIConnectionError, APITimeoutError
from dotenv import load_dotenv

load_dotenv()
OUTPUT_DIR = Path("outputs")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sujet", default="marché mondial des outils de crochetage : fabricants, nouveautés, prix, distribution, réglementation")
    ap.add_argument("--periode", default="12 derniers mois")
    ap.add_argument("--reprendre", action="store_true", help="se rattacher à la dernière session")
    ap.add_argument("--top", type=int, default=20)
    args = ap.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY manquante (voir .env).")
    for f in (".coordinator_id", ".environment_id"):
        if not Path(f).exists():
            raise SystemExit(f"{f} manquant : suis l'ordre du README.")

    coordinator_id = Path(".coordinator_id").read_text().strip()
    environment_id = Path(".environment_id").read_text().strip()
    client = Anthropic(timeout=600.0)

    text_parts: list[str] = []

    def follow(session_id: str) -> None:
        """Suit le flux d'événements; se reconnecte si le flux est coupé."""
        while True:
            try:
                with client.beta.sessions.events.stream(session_id) as stream:
                    for event in stream:
                        t = event.type
                        if t == "session.thread_created":
                            print(f"  [thread]  {event.agent_name}", flush=True)
                        elif t == "agent.thread_message_sent":
                            print(f"  [->]      {event.to_agent_name}", flush=True)
                        elif t == "agent.thread_message_received":
                            print(f"  [<-]      {event.from_agent_name}", flush=True)
                        elif t == "agent.message":
                            for block in event.content:
                                if getattr(block, "type", None) == "text":
                                    text_parts.append(block.text)
                                    print("\n" + block.text, flush=True)
                        elif t == "session.status_idle":
                            print("\n[terminé]")
                            return
            except (APITimeoutError, APIConnectionError):
                status = client.beta.sessions.retrieve(session_id).status
                print(f"  [flux coupé, statut={status}, reconnexion]", flush=True)
                if status == "idle":
                    return
                time.sleep(5)

    if args.reprendre:
        session_id = Path(".last_session_id").read_text().strip()
        print(f"Reprise de la session {session_id}\n")
        follow(session_id)
    else:
        session = client.beta.sessions.create(
            agent=coordinator_id,
            environment_id=environment_id,
            title=f"Veille — {args.sujet[:60]}",
        )
        session_id = session.id
        Path(".last_session_id").write_text(session_id)
        message = (
            "Nouveau brief de veille.\n"
            f"- Sujet : {args.sujet}\n"
            f"- Période : {args.periode}\n"
            "- Langues à surveiller : chinois, anglais, français, bulgare, ukrainien\n"
            "- Langue du rendu : français (avec executive summary en anglais)\n"
            f"- Classement : top {args.top}\n"
            "- Livrables : rapport-veille.html (compte-rendu, classement avec images, "
            "sources) et ranking.json."
        )
        print(f"Session : https://platform.claude.com/sessions/{session_id}\n")
        client.beta.sessions.events.send(
            session_id,
            events=[{"type": "user.message", "content": [{"type": "text", "text": message}]}],
        )
        follow(session_id)

    OUTPUT_DIR.mkdir(exist_ok=True)
    (OUTPUT_DIR / "coordinator-transcript.txt").write_text("".join(text_parts))

    files = client.beta.files.list(scope_id=session_id, betas=["managed-agents-2026-04-01"])
    for f in files.data:
        client.beta.files.download(f.id).write_to_file(str(OUTPUT_DIR / f.filename))
        print(f"  téléchargé : outputs/{f.filename}")
    if not files.data:
        print("  aucun fichier produit — voir outputs/coordinator-transcript.txt")


if __name__ == "__main__":
    main()
