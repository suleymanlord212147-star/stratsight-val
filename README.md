# StratSight VAL — VALORANT Tactical Scouting, Placeable Utility & Operator Profiler

**Built for Cloud9 x JetBrains: Sky's The Limit Hackathon 2026 (Category 1: VAL / GC)**

StratSight VAL turns official **GRID Esports 2025–2026 VALORANT & Game Changers** match telemetry into instant, evidence-backed tactical scouting insights for coaches — combining **Placeable Utility & Ability Analysis**, **Operator / High-Impact Weapon Profiling**, **Cloud9 Anti-Strat Generation**, **Self-Scouting**, and **2D Round Timeline Replay** in one visual studio.

---

## Key Capabilities

1. **Placeable-First Utility & Ability Analysis Engine**
   - Prioritizes *Placeable* utility (`trapwire`, `alarmbot`, `turret`, `nanoswarm`, `shear`, `razorvine`, `trademark`, `cyber-cage`), followed by `recon`, `smoke`, `stall`, `flash`, and `mobility`.
   - Joins GRID `player-used-ability` events with **`val-ability-supplements`** by `grid_event_id` to render exact 2D cast coordinates alongside **3D aim/view direction vectors**.
2. **Spatial Clustering & Evidence-Backed Insights**
   - Greedy spatial radius clustering groups repeated setups into numbered hotspots with exact percentages, sample sizes (`n` casts / `n` rounds / `n` series), and clickable map focus.
3. **Operator & High-Impact Weapon Profiler**
   - Tracks `Operator`, `Odin`, `Outlaw`, and `Marshal` usage across **0–20s (Early Peek)**, **20–40s (Mid)**, and **40s+ (Late/Anchor)** round windows, plus player/agent possession matrices, first-kill impact, and average loadout economy.
4. **Cloud9 Anti-Strat & Self-Scouting**
   - Generates actionable counter-utility & tempo plans against any opponent, plus a dedicated **Cloud9 & Cloud9 GC Self-Scout** audit flagging predictable habits.
5. **2D Round Timeline Replay & One-Click Coach Dossier**
   - Scrub through any round (`0–100s`) chronologically or export a ready-to-use Markdown scouting dossier.

---

## JetBrains Tooling

This project is structured with JetBrains **PyCharm / WebStorm** configuration (`.idea/stratsight-val.iml`, `.idea/modules.xml`, `.idea/runConfigurations/StratSight_VAL_Backend.xml`) for Python FastAPI backend development, `pytest` verification, and TypeScript/React frontend builds.

---

## GRID Data Compliance

Per the `stl-hackathon-2026-grid-starter` license, **no raw `.zst`, `.jsonl`, `meta/`, or extracted data files are committed to this repository** (all excluded via `.gitignore`). To run locally with the official starter dataset:

```bash
# 1. Clone the official GRID starter dataset alongside this repo
git clone --depth 1 https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git ../grid-starter-data

# 2. Backend setup & tests
python3 -m venv .venv
.venv/bin/pip install zstandard fastapi uvicorn pydantic pytest httpx
.venv/bin/pytest -v

# 3. Build frontend
cd frontend && npm install && npm run build && cd ..

# 4. Run StratSight VAL
.venv/bin/python -m backend.main
# Open http://127.0.0.1:8787
```

---

## License

MIT License — see [LICENSE](LICENSE).
