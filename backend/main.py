"""StratSight VAL FastAPI application."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles

from .analytics import (
    FilterParams,
    build_dossier_markdown,
    build_operator_summary,
    build_round_replay,
    build_utility_summary,
    generate_antistrat,
    generate_insights,
    generate_self_scout,
)
from .grid_loader import DatasetStore, load_grid_dataset

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = BASE_DIR.parent / "grid-starter-data"
DATA_DIR = Path(os.environ.get("STRATSIGHT_DATA_DIR", str(DEFAULT_DATA_DIR)))
CACHE_PATH = BASE_DIR / "data" / "cache" / "parsed_val.json"

app = FastAPI(title="StratSight VAL", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_STORE: DatasetStore | None = None


def get_store() -> DatasetStore:
    global _STORE
    if _STORE is None:
        _STORE = load_grid_dataset(DATA_DIR, cache_path=CACHE_PATH, max_series=10)
    return _STORE


def _make_filters(
    team: str | None = Query(None),
    map_name: str | None = Query(None),
    player: str | None = Query(None),
    agent: str | None = Query(None),
    event_name: str | None = Query(None),
    side: str | None = Query(None),
    category: str | None = Query(None),
    ability: str | None = Query(None),
    weapon: str | None = Query(None),
    time_bucket: str | None = Query(None),
) -> FilterParams:
    return FilterParams(
        team=team or None,
        map_name=map_name or None,
        player=player or None,
        agent=agent or None,
        event_name=event_name or None,
        side=side or None,
        category=category or None,
        ability=ability or None,
        weapon=weapon or None,
        time_bucket=time_bucket or None,
    )


@app.get("/api/health")
def health() -> dict:
    s = get_store()
    return {
        "status": "ok",
        "series_count": s.series_count,
        "games_count": s.games_count,
        "rounds_count": s.rounds_count,
        "utility_events": len(s.utility_events),
        "weapon_events": len(s.weapon_events),
    }


@app.get("/api/filters")
def filters() -> dict:
    s = get_store()
    players = sorted({u.player for u in s.utility_events})
    agents = sorted({u.agent for u in s.utility_events})
    abilities = sorted({u.ability for u in s.utility_events})
    weapons = sorted({w.weapon for w in s.weapon_events})
    return {
        "teams": s.teams,
        "maps": s.maps,
        "events": s.events,
        "players": players,
        "agents": agents,
        "abilities": abilities,
        "weapons": weapons,
        "sides": ["attacker", "defender"],
        "time_buckets": ["0-20s", "20-40s", "40s+"],
        "categories": ["placeable", "recon", "smoke", "stall", "flash", "mobility"],
    }


@app.get("/api/dashboard")
def dashboard(
    team: str | None = Query(None),
    map_name: str | None = Query(None),
    player: str | None = Query(None),
    agent: str | None = Query(None),
    event_name: str | None = Query(None),
    side: str | None = Query(None),
    category: str | None = Query(None),
    ability: str | None = Query(None),
    weapon: str | None = Query(None),
    time_bucket: str | None = Query(None),
) -> dict:
    s = get_store()
    f = _make_filters(team, map_name, player, agent, event_name, side, category, ability, weapon, time_bucket)
    return {
        "utility": build_utility_summary(s, f),
        "operator": build_operator_summary(s, f),
        "insights": generate_insights(s, f),
        "antistrat": generate_antistrat(s, f),
    }


@app.get("/api/self-scout")
def self_scout() -> dict:
    return generate_self_scout(get_store())


@app.get("/api/replay")
def replay(game_id: str | None = Query(None), round_num: int | None = Query(None)) -> dict:
    return build_round_replay(get_store(), game_id=game_id, round_num=round_num)


@app.get("/api/dossier", response_class=PlainTextResponse)
def dossier(
    team: str | None = Query(None),
    map_name: str | None = Query(None),
    side: str | None = Query(None),
    weapon: str | None = Query(None),
) -> str:
    f = FilterParams(team=team or None, map_name=map_name or None, side=side or None, weapon=weapon or None)
    return build_dossier_markdown(get_store(), f)


DIST_DIR = BASE_DIR / "frontend" / "dist"
if DIST_DIR.exists():
    app.mount("/", StaticFiles(directory=str(DIST_DIR), html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="127.0.0.1", port=8787, reload=False)
