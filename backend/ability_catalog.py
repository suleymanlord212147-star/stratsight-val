"""VALORANT ability, agent, weapon, and map callout taxonomy."""

from __future__ import annotations

ABILITY_META: dict[str, tuple[str, str]] = {
    # Placeable (Highest coaching priority)
    "trapwire": ("placeable", "Cypher"),
    "cyber-cage": ("placeable", "Cypher"),
    "spycam": ("placeable", "Cypher"),
    "alarmbot": ("placeable", "Killjoy"),
    "turret": ("placeable", "Killjoy"),
    "nanoswarm": ("placeable", "Killjoy"),
    "lockdown": ("placeable", "Killjoy"),
    "trademark": ("placeable", "Chamber"),
    "rendezvous": ("placeable", "Chamber"),
    "shear": ("placeable", "Vyse"),
    "arc-rose": ("placeable", "Vyse"),
    "razorvine": ("placeable", "Vyse"),
    "steel-garden": ("placeable", "Vyse"),
    "barrier-orb": ("placeable", "Sage"),
    "sonic-sensor": ("placeable", "Deadlock"),
    "barrier-mesh": ("placeable", "Deadlock"),
    # Recon / Info
    "recon-bolt": ("recon", "Sova"),
    "owl-drone": ("recon", "Sova"),
    "haunt": ("recon", "Fade"),
    "prowler": ("recon", "Fade"),
    "seize": ("recon", "Fade"),
    "trailblazer": ("recon", "Skye"),
    "seekers": ("recon", "Skye"),
    "zero/point": ("recon", "KAY/O"),
    "wingman": ("recon", "Gekko"),
    "stealth-drone": ("recon", "Tejo"),
    "neural-theft": ("recon", "Cypher"),
    # Smoke / Vision Block
    "dark-cover": ("smoke", "Omen"),
    "sky-smoke": ("smoke", "Brimstone"),
    "orbital-strike": ("smoke", "Brimstone"),
    "nebula": ("smoke", "Astra"),
    "cosmic-divide": ("smoke", "Astra"),
    "toxic-screen": ("smoke", "Viper"),
    "poison-cloud": ("smoke", "Viper"),
    "viper's-pit": ("smoke", "Viper"),
    "high-tide": ("smoke", "Harbor"),
    "cove": ("smoke", "Harbor"),
    "cascade": ("smoke", "Harbor"),
    "ruse": ("smoke", "Clove"),
    "fast-lane": ("smoke", "Neon"),
    # Reactive Stall / Molly / Displacement
    "incendiary": ("stall", "Brimstone"),
    "snake-bite": ("stall", "Viper"),
    "mosh-pit": ("stall", "Gekko"),
    "hot-hands": ("stall", "Phoenix"),
    "blaze": ("stall", "Phoenix"),
    "aftershock": ("stall", "Breach"),
    "fault-line": ("stall", "Breach"),
    "frag/ment": ("stall", "KAY/O"),
    "slow-orb": ("stall", "Sage"),
    "gravnet": ("stall", "Deadlock"),
    "gravity-well": ("stall", "Astra"),
    "nova-pulse": ("stall", "Astra"),
    "guided-salvo": ("stall", "Tejo"),
    "paint-shells": ("stall", "Raze"),
    "boom-bot": ("stall", "Raze"),
    "shock-bolt": ("stall", "Sova"),
    "relay-bolt": ("stall", "Neon"),
    # Flash / Blind
    "blindside": ("flash", "Yoru"),
    "paranoia": ("flash", "Omen"),
    "flashpoint": ("flash", "Breach"),
    "curveball": ("flash", "Phoenix"),
    "guiding-light": ("flash", "Skye"),
    "leer": ("flash", "Reyna"),
    "dizzy": ("flash", "Gekko"),
    "flash/drive": ("flash", "KAY/O"),
    # Mobility / Other
    "tailwind": ("mobility", "Jett"),
    "updraft": ("mobility", "Jett"),
    "cloudburst": ("smoke", "Jett"),
    "high-gear": ("mobility", "Neon"),
    "blast-pack": ("mobility", "Raze"),
    "gatecrash": ("mobility", "Yoru"),
    "fakeout": ("mobility", "Yoru"),
    "dismiss": ("mobility", "Reyna"),
    "devour": ("mobility", "Reyna"),
    "stim-beacon": ("utility", "Brimstone"),
    "shrouded-step": ("mobility", "Omen"),
    "meddle": ("stall", "Clove"),
    "pick-me-up": ("utility", "Clove"),
    "healing-orb": ("utility", "Sage"),
    "regrowth": ("utility", "Skye"),
    "headhunter": ("weapon_ability", "Chamber"),
    "tour-de-force": ("weapon_ability", "Chamber"),
}

HIGH_IMPACT_WEAPONS = {"operator", "odin", "outlaw", "marshal"}

def classify_ability(ability_id: str) -> tuple[str, str]:
    key = (ability_id or "").strip().lower()
    if key in ABILITY_META:
        return ABILITY_META[key]
    if any(k in key for k in ("wire", "trap", "turret", "alarm", "wall", "cage", "trip", "sensor", "vine")):
        return ("placeable", "Sentinel")
    if any(k in key for k in ("smoke", "cover", "nebula", "cloud", "screen", "tide", "cove", "ruse")):
        return ("smoke", "Controller")
    if any(k in key for k in ("flash", "blind", "paranoia", "leer", "dizzy", "curve")):
        return ("flash", "Initiator")
    if any(k in key for k in ("recon", "drone", "haunt", "prowler", "bolt", "seek")):
        return ("recon", "Initiator")
    if any(k in key for k in ("molly", "swarm", "bite", "shock", "orb", "pit", "salvo", "shell", "grave")):
        return ("stall", "Flex")
    return ("utility", "Flex")


def time_bucket(round_time_s: float) -> str:
    if round_time_s < 20.0:
        return "0-20s"
    if round_time_s < 40.0:
        return "20-40s"
    return "40s+"


def infer_callout(map_name: str, nx: float, ny: float) -> str:
    """Map normalized [0..1, 0..1] coordinates into human-readable tactical zones."""
    m = (map_name or "").lower()
    if ny < 0.22:
        lane = "North / Defender Spawn"
    elif ny > 0.78:
        lane = "South / Attacker Spawn"
    elif nx < 0.34:
        lane = "A Site / A Main"
    elif nx > 0.66:
        lane = "C / B Site Wing" if m in ("haven", "lotus") else "B Site / B Main"
    else:
        lane = "Mid / Link"

    if 0.22 <= ny <= 0.45 and nx < 0.34:
        return "A Site Back / Heaven"
    if 0.45 < ny <= 0.78 and nx < 0.34:
        return "A Main / Lobby"
    if 0.22 <= ny <= 0.45 and nx > 0.66:
        return "B Site / Back" if m not in ("haven", "lotus") else "C Site / Back"
    if 0.45 < ny <= 0.78 and nx > 0.66:
        return "B Main / Long" if m not in ("haven", "lotus") else "C Main / Long"
    if 0.35 <= nx <= 0.65 and 0.35 <= ny <= 0.65:
        return "Mid Control / Connector"
    return lane
