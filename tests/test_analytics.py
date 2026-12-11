"""Automated tests for StratSight VAL analytics and FastAPI endpoints."""

from __future__ import annotations

from backend.analytics import (
    FilterParams,
    build_dossier_markdown,
    build_operator_summary,
    build_round_replay,
    build_utility_summary,
    generate_antistrat,
    generate_insights,
    generate_self_scout,
)
from backend.grid_loader import DatasetStore, RoundSummary, UtilityEvent, WeaponEvent


def _sample_store() -> DatasetStore:
    util = [
        UtilityEvent(
            series_id="s1",
            event_name="VCT Americas",
            game_id="g1",
            map_name="haven",
            round_num=1,
            team="Cloud9",
            opponent="NRG",
            side="defender",
            player="v1c",
            agent="Cypher",
            ability="trapwire",
            category="placeable",
            round_time_s=6.0,
            time_bucket="0-20s",
            x=-1000.0,
            y=-5000.0,
            nx=0.22,
            ny=0.52,
            view_x=0.8,
            view_y=0.2,
            callout="A Main / Lobby",
        ),
        UtilityEvent(
            series_id="s1",
            event_name="VCT Americas",
            game_id="g1",
            map_name="haven",
            round_num=3,
            team="Cloud9",
            opponent="NRG",
            side="defender",
            player="v1c",
            agent="Cypher",
            ability="trapwire",
            category="placeable",
            round_time_s=8.0,
            time_bucket="0-20s",
            x=-1020.0,
            y=-5010.0,
            nx=0.23,
            ny=0.53,
            view_x=0.75,
            view_y=0.25,
            callout="A Main / Lobby",
        ),
    ]
    weapons = [
        WeaponEvent(
            series_id="s1",
            event_name="VCT Americas",
            game_id="g1",
            map_name="haven",
            round_num=4,
            team="Cloud9",
            opponent="NRG",
            side="defender",
            player="OXY",
            agent="Jett",
            weapon="operator",
            event_kind="kill",
            round_time_s=11.5,
            time_bucket="0-20s",
            x=-900.0,
            y=-4800.0,
            nx=0.24,
            ny=0.50,
            callout="A Main / Lobby",
            loadout_value=6700,
            net_worth=7100,
            first_kill=True,
        )
    ]
    rounds = [
        RoundSummary(
            series_id="s1",
            event_name="VCT Americas",
            game_id="g1",
            map_name="haven",
            round_num=1,
            attacker_team="NRG",
            defender_team="Cloud9",
            winner_team="Cloud9",
            win_type="opponentEliminated",
        )
    ]
    return DatasetStore(
        series_count=1,
        games_count=1,
        rounds_count=1,
        utility_events=util,
        weapon_events=weapons,
        rounds=rounds,
        teams=["Cloud9", "NRG"],
        maps=["haven"],
        events=["VCT Americas"],
    )


def test_utility_placeable_clustering_and_insights():
    store = _sample_store()
    f = FilterParams(team="Cloud9", map_name="haven")
    u = build_utility_summary(store, f)
    assert u["total_casts"] == 2
    assert u["categories"][0]["category"] == "placeable"
    assert u["clusters"][0]["pct"] == 100.0

    insights = generate_insights(store, f)
    assert any("trapwire" in i["headline"].lower() for i in insights)
    assert any("operator" in i["headline"].lower() for i in insights)


def test_operator_profiler_and_antistrat():
    store = _sample_store()
    f = FilterParams(team="Cloud9")
    op = build_operator_summary(store, f)
    assert op["total_events"] == 1
    assert op["time_distribution"]["0-20s"] == 100.0
    assert op["posture"] == "Aggressive Early Peek"

    plans = generate_antistrat(store, f)
    assert len(plans) >= 2

    self_sc = generate_self_scout(store)
    assert "Cloud9" in self_sc["cloud9_teams"]

    replay = build_round_replay(store, game_id="g1", round_num=1)
    assert len(replay["events"]) == 1

    md = build_dossier_markdown(store, f)
    assert "StratSight VAL" in md
