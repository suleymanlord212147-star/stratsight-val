"""Tactical analytics, spatial clustering, Operator profiling, Anti-Strat & Self-Scouting engine."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Any

from .grid_loader import DatasetStore, UtilityEvent, WeaponEvent


@dataclass
class FilterParams:
    team: str | None = None
    map_name: str | None = None
    player: str | None = None
    agent: str | None = None
    event_name: str | None = None
    side: str | None = None
    category: str | None = None
    ability: str | None = None
    weapon: str | None = None
    time_bucket: str | None = None


def _match_common(ev: UtilityEvent | WeaponEvent, f: FilterParams) -> bool:
    if f.team and ev.team.lower() != f.team.lower():
        return False
    if f.map_name and ev.map_name.lower() != f.map_name.lower():
        return False
    if f.player and ev.player.lower() != f.player.lower():
        return False
    if f.agent and ev.agent.lower() != f.agent.lower():
        return False
    if f.event_name and ev.event_name.lower() != f.event_name.lower():
        return False
    if f.side and ev.side.lower() != f.side.lower():
        return False
    if f.time_bucket and ev.time_bucket != f.time_bucket:
        return False
    return True


def filter_utility(store: DatasetStore, f: FilterParams) -> list[UtilityEvent]:
    out = []
    for u in store.utility_events:
        if not _match_common(u, f):
            continue
        if f.category and u.category.lower() != f.category.lower():
            continue
        if f.ability and u.ability.lower() != f.ability.lower():
            continue
        out.append(u)
    return out


def filter_weapons(store: DatasetStore, f: FilterParams) -> list[WeaponEvent]:
    out = []
    for w in store.weapon_events:
        if not _match_common(w, f):
            continue
        if f.weapon and w.weapon.lower() != f.weapon.lower():
            continue
        out.append(w)
    return out


def cluster_points(events: list[Any], radius: float = 0.085, max_clusters: int = 8) -> list[dict[str, Any]]:
    """Greedy radius spatial clustering on normalized [0..1, 0..1] map coordinates."""
    if not events:
        return []

    clusters: list[dict[str, Any]] = []
    for ev in events:
        placed = False
        for c in clusters:
            dx = ev.nx - c["nx"]
            dy = ev.ny - c["ny"]
            if (dx * dx + dy * dy) <= radius * radius:
                n = c["count"]
                c["nx"] = (c["nx"] * n + ev.nx) / (n + 1)
                c["ny"] = (c["ny"] * n + ev.ny) / (n + 1)
                if hasattr(ev, "view_x"):
                    c["vx"] = (c["vx"] * n + ev.view_x) / (n + 1)
                    c["vy"] = (c["vy"] * n + ev.view_y) / (n + 1)
                c["count"] += 1
                c["rounds"].add((ev.game_id, ev.round_num))
                c["series"].add(ev.series_id)
                c["abilities"][getattr(ev, "ability", getattr(ev, "weapon", "item"))] += 1
                c["players"][ev.player] += 1
                if len(c["sample_rounds"]) < 6:
                    ref = f"R{ev.round_num} ({ev.map_name.title()})"
                    if ref not in c["sample_rounds"]:
                        c["sample_rounds"].append(ref)
                placed = True
                break
        if not placed:
            item_name = getattr(ev, "ability", getattr(ev, "weapon", "item"))
            clusters.append(
                {
                    "nx": ev.nx,
                    "ny": ev.ny,
                    "vx": getattr(ev, "view_x", 0.0),
                    "vy": getattr(ev, "view_y", 0.0),
                    "callout": ev.callout,
                    "side": ev.side,
                    "count": 1,
                    "rounds": {(ev.game_id, ev.round_num)},
                    "series": {ev.series_id},
                    "abilities": Counter({item_name: 1}),
                    "players": Counter({ev.player: 1}),
                    "sample_rounds": [f"R{ev.round_num} ({ev.map_name.title()})"],
                }
            )

    total = len(events)
    clusters.sort(key=lambda c: c["count"], reverse=True)
    result = []
    for idx, c in enumerate(clusters[:max_clusters], start=1):
        top_item = c["abilities"].most_common(1)[0][0]
        top_player = c["players"].most_common(1)[0][0]
        result.append(
            {
                "cluster_id": idx,
                "callout": c["callout"],
                "side": c["side"],
                "nx": round(c["nx"], 4),
                "ny": round(c["ny"], 4),
                "avg_view_x": round(c["vx"], 3),
                "avg_view_y": round(c["vy"], 3),
                "count": c["count"],
                "pct": round((c["count"] / total) * 100, 1),
                "rounds_count": len(c["rounds"]),
                "series_count": len(c["series"]),
                "top_item": top_item,
                "top_player": top_player,
                "sample_rounds": c["sample_rounds"],
            }
        )
    return result


def build_utility_summary(store: DatasetStore, f: FilterParams) -> dict[str, Any]:
    evs = filter_utility(store, f)
    cat_order = {"placeable": 0, "recon": 1, "smoke": 2, "stall": 3, "flash": 4, "mobility": 5, "utility": 6, "weapon_ability": 7}
    cat_counts = Counter(e.category for e in evs)
    ab_counts = Counter((e.ability, e.category, e.agent) for e in evs)
    bucket_counts = Counter(e.time_bucket for e in evs)
    player_counts = Counter((e.player, e.agent, e.team) for e in evs)

    clusters = cluster_points(evs, radius=0.085, max_clusters=10)
    # Sample up to 600 points for crisp heatmap rendering
    step = max(1, len(evs) // 600)
    points = [
        {
            "nx": e.nx,
            "ny": e.ny,
            "vx": e.view_x,
            "vy": e.view_y,
            "ability": e.ability,
            "category": e.category,
            "player": e.player,
            "agent": e.agent,
            "side": e.side,
            "round_num": e.round_num,
            "round_time_s": e.round_time_s,
            "callout": e.callout,
            "game_id": e.game_id,
        }
        for e in evs[::step]
    ]

    return {
        "total_casts": len(evs),
        "unique_rounds": len({(e.game_id, e.round_num) for e in evs}),
        "series_count": len({e.series_id for e in evs}),
        "categories": [
            {"category": k, "count": v}
            for k, v in sorted(cat_counts.items(), key=lambda kv: (cat_order.get(kv[0], 99), -kv[1]))
        ],
        "top_abilities": [
            {"ability": a, "category": c, "agent": ag, "count": cnt}
            for (a, c, ag), cnt in ab_counts.most_common(12)
        ],
        "time_buckets": {b: bucket_counts.get(b, 0) for b in ("0-20s", "20-40s", "40s+")},
        "top_players": [
            {"player": p, "agent": ag, "team": t, "count": cnt}
            for (p, ag, t), cnt in player_counts.most_common(10)
        ],
        "clusters": clusters,
        "points": points,
    }


def build_operator_summary(store: DatasetStore, f: FilterParams) -> dict[str, Any]:
    all_w = filter_weapons(store, f)
    target_weapon = (f.weapon or "operator").lower()
    focus = [w for w in all_w if w.weapon == target_weapon]
    if not focus and not f.weapon:
        # Fallback to high-impact rifles/snipers if specific sniper absent in filter
        focus = [w for w in all_w if w.weapon in ("operator", "odin", "outlaw", "marshal")]

    bucket_counts = Counter(w.time_bucket for w in focus)
    total_focus = len(focus)
    early_pct = round((bucket_counts.get("0-20s", 0) / total_focus) * 100, 1) if total_focus else 0.0
    mid_pct = round((bucket_counts.get("20-40s", 0) / total_focus) * 100, 1) if total_focus else 0.0
    late_pct = round((bucket_counts.get("40s+", 0) / total_focus) * 100, 1) if total_focus else 0.0

    # Player & Agent possession / frequency matrix
    by_player: dict[tuple[str, str, str], dict[str, Any]] = {}
    for w in focus:
        key = (w.player, w.agent, w.team)
        if key not in by_player:
            by_player[key] = {
                "player": w.player,
                "agent": w.agent,
                "team": w.team,
                "events": 0,
                "kills": 0,
                "pickups": 0,
                "first_kills": 0,
                "early_0_20": 0,
                "mid_20_40": 0,
                "late_40p": 0,
                "avg_loadout": [],
                "rounds": set(),
            }
        rec = by_player[key]
        rec["events"] += 1
        rec["kills"] += 1 if w.event_kind == "kill" else 0
        rec["pickups"] += 1 if w.event_kind == "pickup" else 0
        rec["first_kills"] += 1 if w.first_kill else 0
        if w.time_bucket == "0-20s":
            rec["early_0_20"] += 1
        elif w.time_bucket == "20-40s":
            rec["mid_20_40"] += 1
        else:
            rec["late_40p"] += 1
        if w.loadout_value > 0:
            rec["avg_loadout"].append(w.loadout_value)
        rec["rounds"].add((w.game_id, w.round_num))

    players_table = []
    for rec in sorted(by_player.values(), key=lambda r: r["events"], reverse=True)[:10]:
        vals = rec["avg_loadout"]
        players_table.append(
            {
                "player": rec["player"],
                "agent": rec["agent"],
                "team": rec["team"],
                "events": rec["events"],
                "kills": rec["kills"],
                "pickups": rec["pickups"],
                "first_kills": rec["first_kills"],
                "rounds_count": len(rec["rounds"]),
                "early_pct": round((rec["early_0_20"] / rec["events"]) * 100, 1),
                "mid_pct": round((rec["mid_20_40"] / rec["events"]) * 100, 1),
                "late_pct": round((rec["late_40p"] / rec["events"]) * 100, 1),
                "avg_loadout": round(sum(vals) / len(vals)) if vals else 0,
            }
        )

    # Weapon breakdown across filter
    weapon_counts = Counter(w.weapon for w in all_w)
    clusters = cluster_points(focus, radius=0.09, max_clusters=8)
    points = [
        {
            "nx": w.nx,
            "ny": w.ny,
            "weapon": w.weapon,
            "event_kind": w.event_kind,
            "player": w.player,
            "agent": w.agent,
            "side": w.side,
            "round_num": w.round_num,
            "round_time_s": w.round_time_s,
            "time_bucket": w.time_bucket,
            "callout": w.callout,
            "first_kill": w.first_kill,
            "game_id": w.game_id,
        }
        for w in focus[:400]
    ]

    return {
        "target_weapon": target_weapon,
        "total_events": total_focus,
        "unique_rounds": len({(w.game_id, w.round_num) for w in focus}),
        "series_count": len({w.series_id for w in focus}),
        "first_kills": sum(1 for w in focus if w.first_kill),
        "posture": "Aggressive Early Peek" if early_pct >= 45 else ("Balanced Tempo" if mid_pct >= 30 else "Passive / Late Anchor"),
        "time_distribution": {"0-20s": early_pct, "20-40s": mid_pct, "40s+": late_pct},
        "weapon_breakdown": [{"weapon": k, "count": v} for k, v in weapon_counts.most_common(10)],
        "players": players_table,
        "clusters": clusters,
        "points": points,
    }


def generate_insights(store: DatasetStore, f: FilterParams) -> list[dict[str, Any]]:
    """Generate judge-ready, evidence-backed tactical insights (non-chatbot format)."""
    insights: list[dict[str, Any]] = []
    util = build_utility_summary(store, f)
    op = build_operator_summary(store, f)

    team_label = f.team or "Selected Teams"
    map_label = (f.map_name or "All Maps").title()

    # 1. Placeable utility insight
    placeables = [u for u in filter_utility(store, f) if u.category == "placeable"]
    if placeables:
        p_clusters = cluster_points(placeables, radius=0.085, max_clusters=3)
        if p_clusters:
            top = p_clusters[0]
            insights.append(
                {
                    "id": "util-placeable-1",
                    "type": "Placeable Utility Concentration",
                    "severity": "high" if top["pct"] >= 35 else "medium",
                    "headline": f"{team_label} places {top['top_item']} most often ({top['pct']}%) at {top['callout']} ({top['nx']:.2f}, {top['ny']:.2f}) on {map_label}.",
                    "evidence": f"n={top['count']} casts across {top['rounds_count']} rounds ({top['series_count']} series) • Primary caster: {top['top_player']}",
                    "highlight": {"nx": top["nx"], "ny": top["ny"], "callout": top["callout"]},
                    "sample_rounds": top["sample_rounds"],
                }
            )

    # 2. General utility cluster insight
    if util["clusters"]:
        top_u = util["clusters"][0]
        insights.append(
            {
                "id": "util-cluster-1",
                "type": "Primary Utility Hotspot",
                "severity": "medium",
                "headline": f"{team_label} concentrates {top_u['pct']}% of utility casts around {top_u['callout']} ({top_u['nx']:.2f}, {top_u['ny']:.2f}) on {top_u['side'].title()} side.",
                "evidence": f"n={top_u['count']} casts in {top_u['rounds_count']} rounds ({top_u['series_count']} series) • Top ability: {top_u['top_item']}",
                "highlight": {"nx": top_u["nx"], "ny": top_u["ny"], "callout": top_u["callout"]},
                "sample_rounds": top_u["sample_rounds"],
            }
        )

    # 3. Operator timing & posture insight
    if op["total_events"] > 0 and op["players"]:
        primary = op["players"][0]
        td = op["time_distribution"]
        insights.append(
            {
                "id": "op-tendency-1",
                "type": "Operator Timing & Posture",
                "severity": "high" if td["0-20s"] >= 45 else "medium",
                "headline": f"{primary['team']}'s primary {op['target_weapon'].title()} player ({primary['player']} / {primary['agent']}) engages {primary['early_pct']}% in 0-20s vs {primary['mid_pct']}% in 20-40s.",
                "evidence": f"Posture: {op['posture']} • n={primary['events']} events across {primary['rounds_count']} rounds ({primary['first_kills']} first kills)",
                "highlight": (
                    {"nx": op["clusters"][0]["nx"], "ny": op["clusters"][0]["ny"], "callout": op["clusters"][0]["callout"]}
                    if op["clusters"]
                    else None
                ),
                "sample_rounds": op["clusters"][0]["sample_rounds"] if op["clusters"] else [],
            }
        )

    # 4. Operator hotspot insight
    if op["clusters"]:
        oc = op["clusters"][0]
        insights.append(
            {
                "id": "op-hotspot-1",
                "type": "Sniper Angle Control",
                "severity": "medium",
                "headline": f"{oc['top_player']} anchors {oc['callout']} ({oc['nx']:.2f}, {oc['ny']:.2f}) in {oc['pct']}% of {op['target_weapon'].title()} engagements.",
                "evidence": f"n={oc['count']} engagements across {oc['rounds_count']} rounds ({oc['series_count']} series)",
                "highlight": {"nx": oc["nx"], "ny": oc["ny"], "callout": oc["callout"]},
                "sample_rounds": oc["sample_rounds"],
            }
        )

    return insights


def generate_antistrat(store: DatasetStore, f: FilterParams) -> list[dict[str, Any]]:
    """Generate actionable Cloud9 anti-strat playbooks based on opponent clusters & Op posture."""
    plans: list[dict[str, Any]] = []
    util = build_utility_summary(store, f)
    op = build_operator_summary(store, f)
    opp = f.team or "Opponent"

    if util["clusters"]:
        c = util["clusters"][0]
        plans.append(
            {
                "priority": "P1 — Counter Setup",
                "target_zone": c["callout"],
                "trigger": f"{opp} stacks {c['pct']}% utility ({c['top_item']}) at {c['callout']} ({c['rounds_count']} rounds).",
                "action": f"Pre-clear {c['callout']} with Sova/Skye recon or KAY/O knife at 0:08s before committing; fast-split opposite wing when Sentinel utility is confirmed.",
            }
        )

    if op["total_events"] > 0:
        td = op["time_distribution"]
        zone = op["clusters"][0]["callout"] if op["clusters"] else "Main Lanes"
        if td["0-20s"] >= 40:
            plans.append(
                {
                    "priority": "P1 — Neutralize Early Operator",
                    "target_zone": zone,
                    "trigger": f"{opp} takes {td['0-20s']}% of Operator engagements inside 0-20s around {zone}.",
                    "action": f"Deny {zone} opening line with deep smoke + double-flash peek at 0:04s, or run silent mid-default until 0:35s to force Op rotation.",
                }
            )
        else:
            plans.append(
                {
                    "priority": "P2 — Punish Passive Operator",
                    "target_zone": zone,
                    "trigger": f"{opp} holds passive late angles ({td['40s+']}% after 40s) around {zone}.",
                    "action": "Execute fast 4-man hit with close-range utility before rotational sniper support arrives.",
                }
            )

    if len(util["clusters"]) >= 2:
        c2 = util["clusters"][1]
        plans.append(
            {
                "priority": "P2 — Secondary Trap Avoidance",
                "target_zone": c2["callout"],
                "trigger": f"Secondary cluster ({c2['pct']}%) detected at {c2['callout']} ({c2['top_item']}).",
                "action": f"Assign dedicated lurk/utility break at {c2['callout']} to keep flank timing clean.",
            }
        )

    return plans


def generate_self_scout(store: DatasetStore) -> dict[str, Any]:
    """Audit Cloud9 & Cloud9 GC historical matches for predictable opponent-exploitable habits."""
    c9_teams = [t for t in store.teams if "cloud9" in t.lower()]
    habits: list[dict[str, Any]] = []
    for t in c9_teams:
        f = FilterParams(team=t)
        u_evs = [u for u in filter_utility(store, f) if u.category == "placeable"] or filter_utility(store, f)
        clusters = cluster_points(u_evs, radius=0.09, max_clusters=3)
        op = build_operator_summary(store, f)
        for c in clusters[:2]:
            habits.append(
                {
                    "team": t,
                    "risk": "High Predictability" if c["pct"] >= 35 else "Moderate Pattern",
                    "pattern": f"{c['top_player']} casts {c['top_item']} at {c['callout']} in {c['pct']}% of sampled plays.",
                    "recommendation": f"Vary {c['top_player']}'s setup between {c['callout']} and off-site anchor variants.",
                    "evidence": f"n={c['count']} casts / {c['rounds_count']} rounds",
                }
            )
        if op["total_events"] > 0 and op["players"]:
            p0 = op["players"][0]
            habits.append(
                {
                    "team": t,
                    "risk": "Timing Tell" if p0["early_pct"] >= 45 else "Balanced",
                    "pattern": f"{p0['player']} ({p0['agent']}) shows {p0['early_pct']}% early 0-20s Operator timing.",
                    "recommendation": "Mix passive off-angles on rounds 4–8 to prevent opponents pre-flashing early peeks.",
                    "evidence": f"n={p0['events']} Op events / {p0['rounds_count']} rounds",
                }
            )
    return {"cloud9_teams": c9_teams, "habits": habits}


def build_round_replay(store: DatasetStore, game_id: str | None = None, round_num: int | None = None) -> dict[str, Any]:
    """Return chronological timeline events for a specific game & round for 2D playback."""
    if not store.utility_events:
        return {"games": [], "selected": None, "events": []}

    # Build list of available games
    games_map: dict[str, dict[str, Any]] = {}
    for r in store.rounds:
        if r.game_id not in games_map:
            games_map[r.game_id] = {
                "game_id": r.game_id,
                "map_name": r.map_name,
                "teams": f"{r.attacker_team} vs {r.defender_team}".strip(),
                "rounds": [],
            }
        if r.round_num not in games_map[r.game_id]["rounds"]:
            games_map[r.game_id]["rounds"].append(r.round_num)

    games_list = list(games_map.values())[:25]
    if not games_list:
        return {"games": [], "selected": None, "events": []}

    sel_game = game_id or games_list[0]["game_id"]
    avail_rounds = sorted(games_map.get(sel_game, games_list[0])["rounds"])
    sel_round = round_num if (round_num in avail_rounds) else (avail_rounds[0] if avail_rounds else 1)

    timeline: list[dict[str, Any]] = []
    for u in store.utility_events:
        if u.game_id == sel_game and u.round_num == sel_round:
            timeline.append(
                {
                    "kind": "utility",
                    "t": u.round_time_s,
                    "player": u.player,
                    "team": u.team,
                    "side": u.side,
                    "agent": u.agent,
                    "label": u.ability,
                    "category": u.category,
                    "nx": u.nx,
                    "ny": u.ny,
                    "vx": u.view_x,
                    "vy": u.view_y,
                    "callout": u.callout,
                }
            )
    for w in store.weapon_events:
        if w.game_id == sel_game and w.round_num == sel_round:
            timeline.append(
                {
                    "kind": "weapon",
                    "t": w.round_time_s,
                    "player": w.player,
                    "team": w.team,
                    "side": w.side,
                    "agent": w.agent,
                    "label": f"{w.weapon} ({w.event_kind})",
                    "category": w.weapon,
                    "nx": w.nx,
                    "ny": w.ny,
                    "vx": 0.0,
                    "vy": 0.0,
                    "callout": w.callout,
                }
            )
    timeline.sort(key=lambda e: e["t"])
    return {
        "games": games_list,
        "selected": {"game_id": sel_game, "round_num": sel_round, "available_rounds": avail_rounds},
        "events": timeline,
    }


def build_dossier_markdown(store: DatasetStore, f: FilterParams) -> str:
    util = build_utility_summary(store, f)
    op = build_operator_summary(store, f)
    insights = generate_insights(store, f)
    plans = generate_antistrat(store, f)

    lines = [
        f"# StratSight VAL — Scouting Dossier: {f.team or 'All Teams'} ({(f.map_name or 'All Maps').title()})",
        "",
        f"- **Utility Casts Analyzed:** {util['total_casts']} across {util['unique_rounds']} rounds ({util['series_count']} series)",
        f"- **High-Impact Weapon Events ({op['target_weapon'].title()}):** {op['total_events']} across {op['unique_rounds']} rounds",
        f"- **Operator Posture:** {op['posture']} (`0-20s`: {op['time_distribution']['0-20s']}% | `20-40s`: {op['time_distribution']['20-40s']}% | `40s+`: {op['time_distribution']['40s+']}%)",
        "",
        "## Evidence-Backed Tactical Insights",
    ]
    for ins in insights:
        lines.append(f"- **[{ins['type']}]** {ins['headline']} *({ins['evidence']})*")
    lines.extend(["", "## Cloud9 Anti-Strat Playbook"])
    for p in plans:
        lines.append(f"- **{p['priority']} ({p['target_zone']}):** {p['action']} *(Trigger: {p['trigger']})*")
    return "\n".join(lines)
