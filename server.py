"""
Interface web de la cellule de veille : lance l'essaim, affiche les agents en direct.

    .venv/bin/python server.py            # http://127.0.0.1:8000
    .venv/bin/python server.py --port 8080

Le serveur écoute uniquement en local (127.0.0.1) : la clé API ne quitte jamais
votre machine et n'est jamais envoyée au navigateur.
"""
import argparse
import asyncio
import json
import re
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

load_dotenv()

ROOT = Path(__file__).parent
WEB = ROOT / "web"
OUT = ROOT / "outputs"
BETA = "managed-agents-2026-04-01"

ROLES = {
    "Scout Web": "scout",
    "Extracteur": "extractor",
    "Vérificateur": "verifier",
    "Analyste Marché": "analyst",
    "Scoreur": "scorer",
}
TOOL_KIND = {"web_search": "search", "web_fetch": "fetch", "write": "write", "edit": "write", "read": "read", "bash": "bash"}


def role_of(name: str | None) -> str:
    return ROLES.get(name or "", "coordinator")


def preview(content, n: int = 320) -> str:
    parts = []
    for b in content or []:
        txt = getattr(b, "text", None) if not isinstance(b, dict) else b.get("text")
        if txt:
            parts.append(txt)
    return " ".join(parts).strip()[:n]


class Run:
    def __init__(self, session_id: str | None, params: dict, replay: bool = False):
        self.id = uuid.uuid4().hex[:10]
        self.session_id = session_id
        self.params = params
        self.replay = replay
        self.events: list[dict] = []
        self.status = "starting"  # starting | running | done | error
        self.t0 = time.time()

    def emit(self, **ev) -> None:
        ev["n"] = len(self.events)
        self.events.append(ev)


RUNS: dict[str, Run] = {}


def normalize(e, coordinator_name: str) -> dict | None:
    """Événement SDK -> événement simple pour le navigateur."""
    t = e.type
    ts = e.processed_at.timestamp() if getattr(e, "processed_at", None) else time.time()

    def tid(raw, name):
        return "main" if role_of(name) == "coordinator" else raw

    if t == "session.thread_created":
        return {"t": "spawn", "thread": e.session_thread_id, "agent": e.agent_name, "role": role_of(e.agent_name), "at": ts}
    if t in ("session.thread_status_running", "session.thread_status_idle"):
        return {
            "t": "status", "state": "running" if t.endswith("running") else "idle",
            "thread": tid(e.session_thread_id, e.agent_name), "role": role_of(e.agent_name), "at": ts,
        }
    if t == "agent.tool_use":
        inp = e.input or {}
        text = inp.get("query") or inp.get("url") or inp.get("command") or inp.get("file_path") or inp.get("path") or ""
        return {"t": "tool", "kind": TOOL_KIND.get(e.name, e.name), "text": str(text)[:200], "at": ts}
    if t == "agent.message":
        txt = preview(e.content, 500)
        return {"t": "msg", "text": txt, "at": ts} if txt else None
    if t == "agent.thread_message_sent":
        return {"t": "delegate", "to": e.to_session_thread_id, "role": role_of(e.to_agent_name), "text": preview(e.content, 240), "at": ts}
    if t == "agent.thread_message_received":
        return {"t": "reply", "from": e.from_session_thread_id, "role": role_of(e.from_agent_name), "text": preview(e.content, 240), "at": ts}
    return None


def drive(run: Run, message: str | None, coordinator_name: str) -> None:
    """Suit la session (par polling, robuste aux coupures) et alimente run.events."""
    client = Anthropic(timeout=60.0)
    sid = run.session_id
    try:
        run.emit(t="spawn", thread="main", agent=coordinator_name, role="coordinator", at=time.time())
        run.emit(t="status", state="running", thread="main", role="coordinator", at=time.time())
        if message:
            client.beta.sessions.events.send(
                sid, events=[{"type": "user.message", "content": [{"type": "text", "text": message}]}]
            )
        run.status = "running"

        seen: set[str] = set()
        sub: dict[str, str] = {}  # thread_id -> agent_name
        started = bool(run.replay)
        last_new = time.time()

        while True:
            batch = []
            main_events = list(client.beta.sessions.events.list(sid))
            for e in main_events:
                if e.type == "session.thread_created":
                    sub[e.session_thread_id] = e.agent_name
            groups = [("main", main_events)]
            for th_id in list(sub):
                groups.append((th_id, list(client.beta.sessions.threads.events.list(th_id, session_id=sid))))

            for th_id, evs in groups:
                for e in evs:
                    if e.id in seen:
                        continue
                    seen.add(e.id)
                    ev = normalize(e, coordinator_name)
                    if not ev:
                        continue
                    if th_id != "main" and ev["t"] in ("delegate", "reply"):
                        continue  # déjà vus côté coordinateur
                    if ev["t"] in ("tool", "msg"):
                        ev["thread"] = th_id
                        ev["role"] = role_of(sub.get(th_id)) if th_id != "main" else "coordinator"
                    batch.append(ev)
            batch.sort(key=lambda x: x["at"])

            prev = None
            for ev in batch:
                if run.replay and prev is not None:
                    time.sleep(min(max(ev["at"] - prev, 0) / 25.0, 0.7))
                prev = ev["at"]
                run.emit(**ev)
            if batch:
                last_new = time.time()

            status = client.beta.sessions.retrieve(sid).status
            if status == "running":
                started = True
            if status == "idle" and (started or time.time() - last_new > 90) and not batch:
                break
            time.sleep(2.5)

        finish(run, client)
    except Exception as exc:  # noqa: BLE001 - on remonte l'erreur à l'UI
        run.status = "error"
        run.emit(t="error", text=f"{type(exc).__name__}: {str(exc)[:300]}", at=time.time())


def load_ranking(dest: Path) -> list[dict]:
    rp = dest / "ranking.json"
    out: list[dict] = []
    if not rp.exists():
        return out
    try:
        for r in json.loads(rp.read_text()).get("ranking", []):
            urls = r.get("source_urls") or []
            out.append({
                "rank": r.get("rank"), "title": r.get("title_fr"), "score": r.get("score"),
                "category": r.get("category"), "region": r.get("region"), "status": r.get("status"),
                "summary": r.get("summary_fr"), "image": r.get("image_url"),
                "url": urls[0] if urls else None, "langs": r.get("langs"),
            })
    except (ValueError, AttributeError):
        pass
    return out


def finish(run: Run, client: Anthropic) -> None:
    key = (run.session_id or run.id)[-10:]  # une session = un dossier (les rediffusions réutilisent le même)
    dest = OUT / key
    dest.mkdir(parents=True, exist_ok=True)
    files = client.beta.files.list(scope_id=run.session_id, betas=[BETA])
    names = []
    for f in files.data:
        client.beta.files.download(f.id).write_to_file(str(dest / f.filename))
        names.append(f.filename)

    ranking = load_ranking(dest)
    report = f"/reports/{key}/rapport-veille.html" if "rapport-veille.html" in names else None
    run.status = "done"
    run.emit(t="done", files=names, report=report, ranking=ranking, elapsed=round(time.time() - run.t0), at=time.time())


app = FastAPI(title="Veille Crochetage")


class StartBody(BaseModel):
    sujet: str = "marché mondial des outils de crochetage : fabricants, nouveautés, prix, distribution, réglementation"
    periode: str = "12 derniers mois"
    top: int = 20


class AttachBody(BaseModel):
    session_id: str | None = None  # défaut : dernière session


def coordinator_name(client: Anthropic) -> str:
    cid = (ROOT / ".coordinator_id").read_text().strip()
    return client.beta.agents.retrieve(cid).name


@app.post("/api/runs")
def start(body: StartBody):
    for f in (".coordinator_id", ".environment_id"):
        if not (ROOT / f).exists():
            raise HTTPException(400, f"{f} manquant : lance d'abord les scripts de création (voir README).")
    client = Anthropic(timeout=60.0)
    top = max(3, min(body.top, 50))
    session = client.beta.sessions.create(
        agent=(ROOT / ".coordinator_id").read_text().strip(),
        environment_id=(ROOT / ".environment_id").read_text().strip(),
        title=f"Veille — {body.sujet[:60]}",
    )
    (ROOT / ".last_session_id").write_text(session.id)
    message = (
        "Nouveau brief de veille.\n"
        f"- Sujet : {body.sujet}\n- Période : {body.periode}\n"
        "- Langues à surveiller : chinois, anglais, français, bulgare, ukrainien\n"
        "- Langue du rendu : français (avec executive summary en anglais)\n"
        f"- Classement : top {top}\n"
        "- Livrables : rapport-veille.html (compte-rendu, classement avec images, sources) et ranking.json."
    )
    run = Run(session.id, body.model_dump())
    RUNS[run.id] = run
    threading.Thread(target=drive, args=(run, message, coordinator_name(client)), daemon=True).start()
    return {"id": run.id, "session_id": session.id}


@app.post("/api/replay")
def replay(body: AttachBody):
    """Rejoue une session existante (sans coût) : idéal pour une démo."""
    sid = body.session_id or (ROOT / ".last_session_id").read_text().strip()
    client = Anthropic(timeout=60.0)
    run = Run(sid, {"sujet": "Rediffusion d'une session existante"}, replay=True)
    RUNS[run.id] = run
    threading.Thread(target=drive, args=(run, None, coordinator_name(client)), daemon=True).start()
    return {"id": run.id, "session_id": sid}


@app.get("/api/runs/{run_id}/events")
async def stream(run_id: str, request: Request):
    run = RUNS.get(run_id)
    if not run:
        raise HTTPException(404, "run inconnu")
    start_at = int(request.headers.get("last-event-id", "-1")) + 1

    async def gen():
        i = start_at
        while True:
            while i < len(run.events):
                ev = run.events[i]
                yield f"id: {i}\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n"
                i += 1
                if ev["t"] in ("done", "error"):
                    return
            if await request.is_disconnected():
                return
            yield ": ping\n\n"
            await asyncio.sleep(0.4)

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/reports")
def reports():
    items = []
    for d in sorted(OUT.glob("*/rapport-veille.html"), key=lambda p: p.stat().st_mtime, reverse=True) if OUT.exists() else []:
        items.append({"id": d.parent.name, "url": f"/reports/{d.parent.name}/rapport-veille.html",
                      "date": datetime.fromtimestamp(d.stat().st_mtime).strftime("%d/%m/%Y %H:%M")})
    return JSONResponse(items)


@app.get("/api/reports/{key}")
def report_summary(key: str):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", key) or not (OUT / key / "rapport-veille.html").exists():
        raise HTTPException(404, "rapport inconnu")
    return {"report": f"/reports/{key}/rapport-veille.html", "ranking": load_ranking(OUT / key)}


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


OUT.mkdir(exist_ok=True)
app.mount("/reports", StaticFiles(directory=OUT, html=True), name="reports")
app.mount("/static", StaticFiles(directory=WEB), name="static")

if __name__ == "__main__":
    import uvicorn

    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    a = ap.parse_args()
    uvicorn.run(app, host="127.0.0.1", port=a.port, log_level="warning")
