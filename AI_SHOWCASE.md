# AI-Powered Engineering Workflow — StratSight VAL

**Prepared for Cloud9 x JetBrains: Sky's The Limit Hackathon 2026 — Bonus Category: *Best AI-Powered Workflow Story***

## 1. JetBrains & AI Tooling Stack
- **JetBrains PyCharm / WebStorm (`.idea/`):** Managed Python 3.11 FastAPI backend, `pytest` unit test suite (`tests/test_analytics.py`), run configuration (`StratSight_VAL_Backend.xml`), and TypeScript/React frontend (`frontend/`).
- **AI-Assisted Engineering Workflow:** Iterative human-directed architecture, schema discovery, performance profiling, and UI refinement.

## 2. Three Real Engineering Challenges Solved Rapidly

### Challenge 1: Streaming Multi-Gigabyte Compressed GRID Feeds Without RAM Bloat
- **Problem:** Official `.jsonl.zst` VALORANT series files decompress to 100+ MB of JSON lines per series, where ~80% of lines are high-frequency damage/clock ticks.
- **Solution:** Built a streaming `io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(...))` pipeline in `backend/grid_loader.py` with a pre-JSON substring filter for our 7 target event types (`player-used-ability`, `player-killed-player`, `player-pickedUp-item`, `series-started-game`, `game-started-round`, `round-ended-freezetime`, `team-won-round`), cutting ingestion time by >5x while keeping memory footprint minimal.

### Challenge 2: Joining 3D Aim Vectors & Normalizing Per-Map Bounds
- **Problem:** Ability cast coordinates alone don't show where an agent was aiming, and each VALORANT map has unique world bounds.
- **Solution:** Joined `val-ability-supplements/{seriesId}.jsonl.zst` by `grid_event_id` to extract `frame_before.view.{x, y}` and normalized coordinates against `game-started-round` `map.bounds.{min, max}` into `[0..1, 0..1]` tactical callout zones.

### Challenge 3: Decluttering 600+ Raw Points into Instant Coach Insights
- **Problem:** Plotting 600 raw utility casts across all maps creates visual noise for coaches.
- **Solution:** Implemented greedy radius spatial clustering (`backend/analytics.py`) + soft radial heatmap density glows + numbered cluster badges (`#1 • 13.1%`) + clickable Evidence-Backed Insights that lock a yellow focus ring onto the exact coordinate cluster.
