"""GRID VALORANT Zstandard (.jsonl.zst) + Ability Supplement ingestion & caching."""

from __future__ import annotations

import csv
import io
import json
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Any

import zstandard

from .ability_catalog import classify_ability, infer_callout, time_bucket


def _parse_iso(ts: str | None) -> float | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _norm_coord(val: float, min_v: float, max_v: float) -> float:
    span = max_v - min_v
    if abs(span) < 1e-6:
        return 0.5
    return max(0.0, min(1.0, (val - min_v) / span))


@dataclass
class UtilityEvent:
    series_id: str
    event_name: str
    game_id: str
    map_name: str
    round_num: int
    team: str
    opponent: str
    side: str
    player: str
    agent: str
    ability: str
    category: str
    round_time_s: float
    time_bucket: str
    x: float
    y: float
    nx: float
    ny: float
    view_x: float
    view_y: float
    callout: str


@dataclass
class WeaponEvent:
    series_id: str
    event_name: str
    game_id: str
    map_name: str
    round_num: int
    team: str
    opponent: str
    side: str
    player: str
    agent: str
    weapon: str
    event_kind: str  # "kill" | "pickup"
    round_time_s: float
    time_bucket: str
    x: float
    y: float
    nx: float
    ny: float
    callout: str
    loadout_value: int
    net_worth: int
    first_kill: bool


@dataclass
class RoundSummary:
    series_id: str
    event_name: str
    game_id: str
    map_name: str
    round_num: int
    attacker_team: str
    defender_team: str
    winner_team: str
    win_type: str


@dataclass
class DatasetStore:
    series_count: int = 0
    games_count: int = 0
    rounds_count: int = 0
    utility_events: list[UtilityEvent] = field(default_factory=list)
    weapon_events: list[WeaponEvent] = field(default_factory=list)
    rounds: list[RoundSummary] = field(default_factory=list)
    teams: list[str] = field(default_factory=list)
    maps: list[str] = field(default_factory=list)
    events: list[str] = field(default_factory=list)


def _load_supplements(path: Path) -> dict[str, dict[str, Any]]:
    supplements: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return supplements
    dctx = zstandard.ZstdDecompressor()
    with path.open("rb") as f:
        with dctx.stream_reader(f) as reader:
            raw = reader.read().decode("utf-8", errors="ignore")
    for line in raw.splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        gid = rec.get("grid_event_id")
        if gid:
            supplements[gid] = rec
    return supplements


def load_grid_dataset(data_dir: Path, cache_path: Path | None = None, max_series: int = 40) -> DatasetStore:
    if cache_path and cache_path.exists():
        try:
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            store = DatasetStore(
                series_count=payload["series_count"],
                games_count=payload["games_count"],
                rounds_count=payload["rounds_count"],
                utility_events=[UtilityEvent(**u) for u in payload["utility_events"]],
                weapon_events=[WeaponEvent(**w) for w in payload["weapon_events"]],
                rounds=[RoundSummary(**r) for r in payload["rounds"]],
                teams=payload["teams"],
                maps=payload["maps"],
                events=payload["events"],
            )
            if store.utility_events:
                return store
        except Exception:
            pass

    series_csv = data_dir / "val" / "series.csv"
    if not series_csv.exists():
        return DatasetStore()

    with series_csv.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    # Prioritize Cloud9 / Cloud9 GC series first so self-scouting & C9 data are always rich
    available_all = [r for r in rows if (data_dir / r["file"]).exists()]
    available_all.sort(key=lambda r: (0 if "Cloud9" in r.get("teams", "") else 1))
    available = available_all[:max_series]

    dctx = zstandard.ZstdDecompressor()
    store = DatasetStore()
    seen_games: set[str] = set()
    teams_set: set[str] = set()
    maps_set: set[str] = set()
    events_set: set[str] = set()

    for row in available:
        sid = row["series_id"]
        ev_name = row["event"]
        events_set.add(ev_name)
        sup_path = data_dir / row["ability_supplement"] if row.get("ability_supplement") else None
        supplements = _load_supplements(sup_path) if sup_path else {}

        grid_path = data_dir / row["file"]
        team_names: dict[str, str] = {}
        player_agents: dict[str, str] = {}
        current_game_id = ""
        current_map = "unknown"
        bounds = {"min": {"x": -6000.0, "y": -14000.0}, "max": {"x": 8000.0, "y": 2000.0}}
        current_round = 0
        round_live_ts: float | None = None
        round_sides: dict[str, str] = {}

        filtered_lines: list[str] = []
        with grid_path.open("rb") as f:
            with dctx.stream_reader(f) as reader:
                for line in io.TextIOWrapper(reader, encoding="utf-8", errors="ignore"):
                    if any(
                        k in line
                        for k in (
                            "player-used-ability",
                            "player-killed-player",
                            "player-pickedUp-item",
                            "series-started-game",
                            "game-started-round",
                            "round-ended-freezetime",
                            "team-won-round",
                        )
                    ):
                        filtered_lines.append(line)

        for line in filtered_lines:
            if not line.strip():
                continue
            try:
                wrapper = json.loads(line)
            except json.JSONDecodeError:
                continue

            occ_ts = _parse_iso(wrapper.get("occurredAt"))
            for ev in wrapper.get("events", []):
                etype = ev.get("type", "")
                actor = ev.get("actor", {}) or {}
                state = actor.get("state", {}) or {}
                delta = actor.get("stateDelta", {}) or {}

                if etype == "series-started-game":
                    for t in state.get("teams", []) or []:
                        tid = str(t.get("id", ""))
                        tname = t.get("name", "")
                        if tid and tname:
                            team_names[tid] = tname
                            teams_set.add(tname)

                elif etype == "game-started-round":
                    current_game_id = str(actor.get("id", ""))
                    if current_game_id:
                        seen_games.add(current_game_id)
                    mobj = state.get("map", {}) or {}
                    if mobj.get("name"):
                        current_map = str(mobj["name"]).lower()
                        maps_set.add(current_map)
                    if mobj.get("bounds"):
                        bounds = mobj["bounds"]
                    for seg in delta.get("segments", []) or []:
                        if seg.get("type") == "round" and seg.get("sequenceNumber"):
                            current_round = int(seg["sequenceNumber"])
                    round_live_ts = occ_ts

                elif etype == "round-ended-freezetime":
                    if occ_ts is not None:
                        round_live_ts = occ_ts
                    for t in state.get("teams", []) or []:
                        tid = str(t.get("id", ""))
                        tname = t.get("name") or team_names.get(tid, "")
                        if tid and tname:
                            team_names[tid] = tname
                            teams_set.add(tname)
                        if t.get("side"):
                            round_sides[tid] = str(t["side"]).lower()

                elif etype == "player-used-ability":
                    tid = str(state.get("teamId", ""))
                    tname = team_names.get(tid, "")
                    if not tname:
                        continue
                    opp_candidates = [v for k, v in team_names.items() if k != tid]
                    opp_name = opp_candidates[0] if opp_candidates else "Opponent"
                    side = str(state.get("side") or round_sides.get(tid, "unknown")).lower()
                    pname = str(state.get("name", "Unknown"))
                    ab_list = (delta.get("game", {}) or {}).get("abilities", []) or []
                    ab_id = str(ab_list[0].get("id", "")) if ab_list else ""
                    if not ab_id:
                        continue

                    cat, inferred_agent = classify_ability(ab_id)
                    if inferred_agent not in ("Sentinel", "Controller", "Initiator", "Flex"):
                        player_agents[f"{current_game_id}:{pname}"] = inferred_agent
                    agent = player_agents.get(f"{current_game_id}:{pname}", inferred_agent)

                    sup = supplements.get(ev.get("id", ""))
                    pos = None
                    view = None
                    if sup:
                        fb = sup.get("frame_before") or sup.get("frame_after") or {}
                        pos = fb.get("position")
                        view = fb.get("view")
                    if not pos:
                        pos = (state.get("game", {}) or {}).get("position")
                    if not pos or pos.get("x") is None or pos.get("y") is None:
                        continue

                    x, y = float(pos["x"]), float(pos["y"])
                    nx = _norm_coord(x, float(bounds["min"]["x"]), float(bounds["max"]["x"]))
                    ny = _norm_coord(y, float(bounds["min"]["y"]), float(bounds["max"]["y"]))
                    vx = float(view.get("x", 0.0)) if view else 0.0
                    vy = float(view.get("y", 0.0)) if view else 0.0

                    rt = max(0.0, (occ_ts - round_live_ts) if (occ_ts and round_live_ts) else 0.0)
                    store.utility_events.append(
                        UtilityEvent(
                            series_id=sid,
                            event_name=ev_name,
                            game_id=current_game_id,
                            map_name=current_map,
                            round_num=current_round,
                            team=tname,
                            opponent=opp_name,
                            side=side,
                            player=pname,
                            agent=agent,
                            ability=ab_id,
                            category=cat,
                            round_time_s=round(rt, 1),
                            time_bucket=time_bucket(rt),
                            x=round(x, 1),
                            y=round(y, 1),
                            nx=round(nx, 4),
                            ny=round(ny, 4),
                            view_x=round(vx, 3),
                            view_y=round(vy, 3),
                            callout=infer_callout(current_map, nx, ny),
                        )
                    )

                elif etype == "player-killed-player":
                    tid = str(state.get("teamId", ""))
                    tname = team_names.get(tid, "")
                    if not tname:
                        continue
                    opp_candidates = [v for k, v in team_names.items() if k != tid]
                    opp_name = opp_candidates[0] if opp_candidates else "Opponent"
                    side = str(state.get("side") or round_sides.get(tid, "unknown")).lower()
                    pname = str(state.get("name", "Unknown"))
                    agent = player_agents.get(f"{current_game_id}:{pname}", "Flex")
                    rdelta = delta.get("round", {}) or {}
                    wdict = rdelta.get("weaponKills", {}) or {}
                    gstate = state.get("game", {}) or {}
                    pos = gstate.get("position")
                    if not pos or not wdict:
                        continue
                    x, y = float(pos["x"]), float(pos["y"])
                    nx = _norm_coord(x, float(bounds["min"]["x"]), float(bounds["max"]["x"]))
                    ny = _norm_coord(y, float(bounds["min"]["y"]), float(bounds["max"]["y"]))
                    rt = max(0.0, (occ_ts - round_live_ts) if (occ_ts and round_live_ts) else 0.0)
                    for wname in wdict.keys():
                        store.weapon_events.append(
                            WeaponEvent(
                                series_id=sid,
                                event_name=ev_name,
                                game_id=current_game_id,
                                map_name=current_map,
                                round_num=current_round,
                                team=tname,
                                opponent=opp_name,
                                side=side,
                                player=pname,
                                agent=agent,
                                weapon=str(wname).lower(),
                                event_kind="kill",
                                round_time_s=round(rt, 1),
                                time_bucket=time_bucket(rt),
                                x=round(x, 1),
                                y=round(y, 1),
                                nx=round(nx, 4),
                                ny=round(ny, 4),
                                callout=infer_callout(current_map, nx, ny),
                                loadout_value=int(gstate.get("loadoutValue") or 0),
                                net_worth=int(gstate.get("netWorth") or 0),
                                first_kill=bool(rdelta.get("firstKill", False)),
                            )
                        )

                elif etype == "player-pickedUp-item":
                    tid = str(state.get("teamId", ""))
                    tname = team_names.get(tid, "")
                    if not tname:
                        continue
                    items = ((delta.get("game", {}) or {}).get("inventory", {}) or {}).get("items", []) or []
                    for it in items:
                        iname = str(it.get("id") or it.get("name") or "").lower()
                        if iname not in ("operator", "odin", "outlaw", "marshal", "vandal", "phantom"):
                            continue
                        gstate = state.get("game", {}) or {}
                        pos = gstate.get("position")
                        if not pos:
                            continue
                        opp_candidates = [v for k, v in team_names.items() if k != tid]
                        opp_name = opp_candidates[0] if opp_candidates else "Opponent"
                        side = str(state.get("side") or round_sides.get(tid, "unknown")).lower()
                        pname = str(state.get("name", "Unknown"))
                        agent = player_agents.get(f"{current_game_id}:{pname}", "Flex")
                        x, y = float(pos["x"]), float(pos["y"])
                        nx = _norm_coord(x, float(bounds["min"]["x"]), float(bounds["max"]["x"]))
                        ny = _norm_coord(y, float(bounds["min"]["y"]), float(bounds["max"]["y"]))
                        rt = max(0.0, (occ_ts - round_live_ts) if (occ_ts and round_live_ts) else 0.0)
                        store.weapon_events.append(
                            WeaponEvent(
                                series_id=sid,
                                event_name=ev_name,
                                game_id=current_game_id,
                                map_name=current_map,
                                round_num=current_round,
                                team=tname,
                                opponent=opp_name,
                                side=side,
                                player=pname,
                                agent=agent,
                                weapon=iname,
                                event_kind="pickup",
                                round_time_s=round(rt, 1),
                                time_bucket=time_bucket(rt),
                                x=round(x, 1),
                                y=round(y, 1),
                                nx=round(nx, 4),
                                ny=round(ny, 4),
                                callout=infer_callout(current_map, nx, ny),
                                loadout_value=int(gstate.get("loadoutValue") or 0),
                                net_worth=int(gstate.get("netWorth") or 0),
                                first_kill=False,
                            )
                        )

                elif etype == "team-won-round":
                    tid = str(actor.get("id", ""))
                    winner_name = str(state.get("name") or team_names.get(tid, ""))
                    win_type = str((delta.get("round", {}) or {}).get("winType", "unknown"))
                    atk = next((team_names[k] for k, s in round_sides.items() if s == "attacker" and k in team_names), "")
                    dfn = next((team_names[k] for k, s in round_sides.items() if s == "defender" and k in team_names), "")
                    if winner_name and current_round > 0:
                        store.rounds.append(
                            RoundSummary(
                                series_id=sid,
                                event_name=ev_name,
                                game_id=current_game_id,
                                map_name=current_map,
                                round_num=current_round,
                                attacker_team=atk,
                                defender_team=dfn,
                                winner_team=winner_name,
                                win_type=win_type,
                            )
                        )

        store.series_count += 1

    store.games_count = len(seen_games)
    store.rounds_count = len(store.rounds)
    store.teams = sorted(teams_set)
    store.maps = sorted(maps_set)
    store.events = sorted(events_set)

    if cache_path:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(
            json.dumps(
                {
                    "series_count": store.series_count,
                    "games_count": store.games_count,
                    "rounds_count": store.rounds_count,
                    "utility_events": [asdict(u) for u in store.utility_events],
                    "weapon_events": [asdict(w) for w in store.weapon_events],
                    "rounds": [asdict(r) for r in store.rounds],
                    "teams": store.teams,
                    "maps": store.maps,
                    "events": store.events,
                }
            ),
            encoding="utf-8",
        )

    return store
