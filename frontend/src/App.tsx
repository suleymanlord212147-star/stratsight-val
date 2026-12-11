import React, { useEffect, useMemo, useState } from 'react';
import {
  Crosshair,
  Download,
  Eye,
  Filter,
  Flame,
  Layers,
  Play,
  Pause,
  RotateCcw,
  ShieldAlert,
  Sparkles,
  Target,
  TrendingUp,
} from 'lucide-react';

interface FiltersData {
  teams: string[];
  maps: string[];
  events: string[];
  players: string[];
  agents: string[];
  abilities: string[];
  weapons: string[];
  sides: string[];
  time_buckets: string[];
  categories: string[];
}

interface ClusterItem {
  cluster_id: number;
  callout: string;
  side: string;
  nx: number;
  ny: number;
  avg_view_x: number;
  avg_view_y: number;
  count: number;
  pct: number;
  rounds_count: number;
  series_count: number;
  top_item: string;
  top_player: string;
  sample_rounds: string[];
}

interface InsightItem {
  id: string;
  type: string;
  severity: string;
  headline: string;
  evidence: string;
  highlight: { nx: number; ny: number; callout: string } | null;
  sample_rounds: string[];
}

interface AntiStratItem {
  priority: string;
  target_zone: string;
  trigger: string;
  action: string;
}

interface DashboardData {
  utility: {
    total_casts: number;
    unique_rounds: number;
    series_count: number;
    categories: { category: string; count: number }[];
    top_abilities: { ability: string; category: string; agent: string; count: number }[];
    time_buckets: Record<string, number>;
    top_players: { player: string; agent: string; team: string; count: number }[];
    clusters: ClusterItem[];
    points: any[];
  };
  operator: {
    target_weapon: string;
    total_events: number;
    unique_rounds: number;
    series_count: number;
    first_kills: number;
    posture: string;
    time_distribution: Record<string, number>;
    weapon_breakdown: { weapon: string; count: number }[];
    players: any[];
    clusters: ClusterItem[];
    points: any[];
  };
  insights: InsightItem[];
  antistrat: AntiStratItem[];
}

const CAT_COLORS: Record<string, string> = {
  placeable: '#38bdf8', // Cloud9 sky blue
  recon: '#a855f7',
  smoke: '#94a3b8',
  stall: '#f97316',
  flash: '#facc15',
  mobility: '#22c55e',
  utility: '#64748b',
};

export default function App() {
  const [filtersMeta, setFiltersMeta] = useState<FiltersData | null>(null);
  const [health, setHealth] = useState<any>(null);
  const [tab, setTab] = useState<'scouting' | 'operator' | 'antistrat' | 'replay'>('scouting');

  // Filter state
  const [team, setTeam] = useState('Cloud9');
  const [mapName, setMapName] = useState('');
  const [player, setPlayer] = useState('');
  const [agent, setAgent] = useState('');
  const [side, setSide] = useState('');
  const [category, setCategory] = useState('');
  const [ability, setAbility] = useState('');
  const [weapon, setWeapon] = useState('operator');
  const [timeBucket, setTimeBucket] = useState('');

  // Map toggles
  const [showUtilityPts, setShowUtilityPts] = useState(true);
  const [showAimVectors, setShowAimVectors] = useState(true);
  const [showClusters, setShowClusters] = useState(true);
  const [showOpPts, setShowOpPts] = useState(true);
  const [highlightPt, setHighlightPt] = useState<{ nx: number; ny: number; callout: string } | null>(null);
  const [hovered, setHovered] = useState<any>(null);

  const [data, setData] = useState<DashboardData | null>(null);
  const [selfScout, setSelfScout] = useState<any>(null);
  const [replayData, setReplayData] = useState<any>(null);
  const [replayGame, setReplayGame] = useState('');
  const [replayRound, setReplayRound] = useState<number>(1);
  const [replayTime, setReplayTime] = useState<number>(100);
  const [isPlaying, setIsPlaying] = useState(false);

  useEffect(() => {
    fetch('/api/health').then((r) => r.json()).then(setHealth).catch(() => {});
    fetch('/api/filters')
      .then((r) => r.json())
      .then((d: FiltersData) => {
        setFiltersMeta(d);
        if (d.teams.includes('Cloud9')) setTeam('Cloud9');
        else if (d.teams.length > 0) setTeam(d.teams[0]);
      })
      .catch(() => {});
    fetch('/api/self-scout').then((r) => r.json()).then(setSelfScout).catch(() => {});
    fetch('/api/replay')
      .then((r) => r.json())
      .then((r) => {
        setReplayData(r);
        if (r.selected) {
          setReplayGame(r.selected.game_id);
          setReplayRound(r.selected.round_num);
        }
      })
      .catch(() => {});
  }, []);

  const queryString = useMemo(() => {
    const p = new URLSearchParams();
    if (team) p.set('team', team);
    if (mapName) p.set('map_name', mapName);
    if (player) p.set('player', player);
    if (agent) p.set('agent', agent);
    if (side) p.set('side', side);
    if (category) p.set('category', category);
    if (ability) p.set('ability', ability);
    if (weapon) p.set('weapon', weapon);
    if (timeBucket) p.set('time_bucket', timeBucket);
    return p.toString();
  }, [team, mapName, player, agent, side, category, ability, weapon, timeBucket]);

  useEffect(() => {
    fetch(`/api/dashboard?${queryString}`)
      .then((r) => r.json())
      .then(setData)
      .catch(() => {});
  }, [queryString]);

  useEffect(() => {
    if (!replayGame) return;
    fetch(`/api/replay?game_id=${encodeURIComponent(replayGame)}&round_num=${replayRound}`)
      .then((r) => r.json())
      .then(setReplayData)
      .catch(() => {});
  }, [replayGame, replayRound]);

  useEffect(() => {
    if (!isPlaying) return;
    const id = setInterval(() => {
      setReplayTime((prev) => {
        if (prev >= 100) {
          setIsPlaying(false);
          return 100;
        }
        return prev + 2;
      });
    }, 180);
    return () => clearInterval(id);
  }, [isPlaying]);

  const resetFilters = () => {
    setMapName('');
    setPlayer('');
    setAgent('');
    setSide('');
    setCategory('');
    setAbility('');
    setWeapon('operator');
    setTimeBucket('');
    setHighlightPt(null);
  };

  const downloadDossier = () => {
    window.open(`/api/dossier?${queryString}`, '_blank');
  };

  const visibleReplayEvents = useMemo(() => {
    if (!replayData?.events) return [];
    return replayData.events.filter((e: any) => e.t <= replayTime);
  }, [replayData, replayTime]);

  return (
    <div className="min-h-screen bg-[#070b14] text-slate-100 flex flex-col">
      {/* Top Header */}
      <header className="border-b border-slate-800/80 bg-[#0b1120]/90 backdrop-blur sticky top-0 z-30">
        <div className="max-w-[1540px] mx-auto px-5 py-3 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-sky-400 to-blue-600 flex items-center justify-center shadow-lg shadow-sky-500/20">
              <Target className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-lg font-bold tracking-tight text-white">StratSight VAL</h1>
                <span className="px-2 py-0.5 text-[11px] font-semibold rounded-full bg-sky-500/15 text-sky-300 border border-sky-500/30">
                  GRID 2025–2026 TELEMETRY
                </span>
              </div>
              <p className="text-xs text-slate-400">
                VALORANT Tactical Scouting, Placeable Utility & Operator Tendency Studio
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {health && (
              <div className="hidden md:flex items-center gap-3 text-xs text-slate-400 bg-slate-900/80 px-3 py-1.5 rounded-lg border border-slate-800">
                <span><strong className="text-sky-400">{health.series_count}</strong> Series</span>
                <span>•</span>
                <span><strong className="text-sky-400">{health.rounds_count}</strong> Rounds</span>
                <span>•</span>
                <span><strong className="text-sky-400">{health.utility_events.toLocaleString()}</strong> Utility Casts</span>
              </div>
            )}
            <button
              onClick={downloadDossier}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold text-xs transition cursor-pointer"
            >
              <Download className="w-3.5 h-3.5" />
              Export Coach Dossier
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-[1540px] w-full mx-auto px-5 py-5 flex-1 space-y-5">
        {/* 9-Dimension Filter Bar */}
        <section className="bg-[#0d1424] border border-slate-800/90 rounded-2xl p-4">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-sky-400">
              <Filter className="w-3.5 h-3.5" />
              Dynamic Scouting Filters
            </div>
            <button
              onClick={resetFilters}
              className="flex items-center gap-1 text-xs text-slate-400 hover:text-white cursor-pointer"
            >
              <RotateCcw className="w-3 h-3" /> Reset
            </button>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 lg:grid-cols-9 gap-2.5">
            <SelectBox label="Team" value={team} onChange={setTeam} options={filtersMeta?.teams || []} allLabel="All Teams" />
            <SelectBox label="Map" value={mapName} onChange={setMapName} options={filtersMeta?.maps || []} allLabel="All Maps" />
            <SelectBox label="Side" value={side} onChange={setSide} options={filtersMeta?.sides || []} allLabel="Both Sides" />
            <SelectBox label="Utility Cat" value={category} onChange={setCategory} options={filtersMeta?.categories || []} allLabel="All Categories" />
            <SelectBox label="Ability" value={ability} onChange={setAbility} options={filtersMeta?.abilities || []} allLabel="All Abilities" />
            <SelectBox label="Player" value={player} onChange={setPlayer} options={filtersMeta?.players || []} allLabel="All Players" />
            <SelectBox label="Agent" value={agent} onChange={setAgent} options={filtersMeta?.agents || []} allLabel="All Agents" />
            <SelectBox label="Focus Weapon" value={weapon} onChange={setWeapon} options={filtersMeta?.weapons || ['operator', 'odin', 'vandal']} allLabel="High-Impact" />
            <SelectBox label="Round Window" value={timeBucket} onChange={setTimeBucket} options={filtersMeta?.time_buckets || []} allLabel="Full Round" />
          </div>
        </section>

        {/* KPI Strip */}
        {data && (
          <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <KpiCard
              icon={<Flame className="w-4 h-4 text-sky-400" />}
              label="Utility Casts Analyzed"
              value={data.utility.total_casts.toLocaleString()}
              sub={`${data.utility.unique_rounds} rounds • ${data.utility.series_count} series`}
            />
            <KpiCard
              icon={<Crosshair className="w-4 h-4 text-amber-400" />}
              label={`${data.operator.target_weapon.toUpperCase()} Events`}
              value={data.operator.total_events.toLocaleString()}
              sub={`${data.operator.first_kills} first-kill impacts • ${data.operator.unique_rounds} rounds`}
            />
            <KpiCard
              icon={<TrendingUp className="w-4 h-4 text-emerald-400" />}
              label="Sniper Posture (0–20s)"
              value={`${data.operator.time_distribution['0-20s'] ?? 0}%`}
              sub={data.operator.posture}
            />
            <KpiCard
              icon={<Sparkles className="w-4 h-4 text-purple-400" />}
              label="Top Placeable Hotspot"
              value={data.utility.clusters[0] ? `${data.utility.clusters[0].pct}%` : '—'}
              sub={data.utility.clusters[0] ? `${data.utility.clusters[0].callout} (${data.utility.clusters[0].top_item})` : 'No cluster'}
            />
          </section>
        )}

        {/* Navigation Tabs */}
        <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-2">
          {[
            { id: 'scouting', label: 'Utility & Tactical Insights', icon: Layers },
            { id: 'operator', label: 'Operator & Sniper Profiler', icon: Crosshair },
            { id: 'antistrat', label: 'Cloud9 Anti-Strat & Self-Scout', icon: ShieldAlert },
            { id: 'replay', label: '2D Round Timeline Replay', icon: Play },
          ].map((t) => {
            const Icon = t.icon;
            const active = tab === t.id;
            return (
              <button
                key={t.id}
                onClick={() => setTab(t.id as any)}
                className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition cursor-pointer ${
                  active
                    ? 'bg-sky-500 text-slate-950 shadow-lg shadow-sky-500/20'
                    : 'bg-[#0d1424] text-slate-300 hover:bg-slate-800 border border-slate-800'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {t.label}
              </button>
            );
          })}
        </div>

        {/* Main Workspace Grid */}
        {tab !== 'replay' ? (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* Left: Interactive 2D Tactical Map */}
            <div className="lg:col-span-6 bg-[#0d1424] border border-slate-800/90 rounded-2xl p-4 flex flex-col">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                <div>
                  <h2 className="text-sm font-bold text-white flex items-center gap-2">
                    <Eye className="w-4 h-4 text-sky-400" />
                    2D Tactical Spatial Map — {(mapName || 'Normalized Multi-Map').toUpperCase()}
                  </h2>
                  <p className="text-[11px] text-slate-400">
                    Click any insight card on the right to lock onto its exact coordinate cluster
                  </p>
                </div>
                <div className="flex flex-wrap gap-1.5 text-[11px]">
                  <TogglePill label="Utility" active={showUtilityPts} onClick={() => setShowUtilityPts(!showUtilityPts)} />
                  <TogglePill label="3D Aim" active={showAimVectors} onClick={() => setShowAimVectors(!showAimVectors)} />
                  <TogglePill label="Clusters" active={showClusters} onClick={() => setShowClusters(!showClusters)} />
                  <TogglePill label="Operator" active={showOpPts} onClick={() => setShowOpPts(!showOpPts)} />
                </div>
              </div>

              <div className="relative w-full aspect-square bg-[#060911] rounded-xl border border-slate-800 overflow-hidden">
                <TacticalSvgMap
                  utilityPoints={showUtilityPts ? data?.utility.points || [] : []}
                  operatorPoints={showOpPts ? data?.operator.points || [] : []}
                  clusters={showClusters ? (tab === 'operator' ? data?.operator.clusters || [] : data?.utility.clusters || []) : []}
                  showAimVectors={showAimVectors}
                  highlight={highlightPt}
                  onHover={setHovered}
                />
                {hovered && (
                  <div className="absolute bottom-3 left-3 right-3 bg-slate-950/95 border border-sky-500/40 rounded-xl p-2.5 text-xs flex items-center justify-between shadow-xl pointer-events-none">
                    <div>
                      <span className="font-bold text-sky-300">{hovered.player}</span>{' '}
                      <span className="text-slate-400">({hovered.agent} • {hovered.side})</span> —{' '}
                      <span className="text-white font-semibold">{hovered.ability || hovered.weapon}</span>
                    </div>
                    <div className="text-slate-400">
                      R{hovered.round_num} @ {hovered.round_time_s}s • {hovered.callout}
                    </div>
                  </div>
                )}
              </div>

              {/* Legend */}
              <div className="mt-3 flex flex-wrap items-center gap-3 text-[11px] text-slate-400">
                {Object.entries(CAT_COLORS).slice(0, 6).map(([k, col]) => (
                  <span key={k} className="flex items-center gap-1.5 capitalize">
                    <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: col }} />
                    {k}
                  </span>
                ))}
                <span className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rotate-45 bg-rose-500 inline-block" />
                  Operator / Weapon
                </span>
              </div>
            </div>

            {/* Right: Tab Content */}
            <div className="lg:col-span-6 space-y-4">
              {tab === 'scouting' && data && (
                <>
                  {/* Evidence-Backed Insights */}
                  <div className="bg-[#0d1424] border border-slate-800/90 rounded-2xl p-4 space-y-3">
                    <h3 className="text-sm font-bold text-white">Evidence-Backed Tactical Insights</h3>
                    {data.insights.length === 0 ? (
                      <p className="text-xs text-slate-400">No insights match the current filter combination.</p>
                    ) : (
                      <div className="space-y-2.5">
                        {data.insights.map((ins) => (
                          <div
                            key={ins.id}
                            onClick={() => ins.highlight && setHighlightPt(ins.highlight)}
                            className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 hover:border-sky-500/60 transition cursor-pointer"
                          >
                            <div className="flex items-center justify-between mb-1">
                              <span className="text-[11px] font-semibold uppercase tracking-wide text-sky-400">
                                {ins.type}
                              </span>
                              <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                                Click to focus map
                              </span>
                            </div>
                            <p className="text-xs font-medium text-white leading-relaxed">{ins.headline}</p>
                            <p className="text-[11px] text-slate-400 mt-1">{ins.evidence}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Placeable-First Category & Top Abilities */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="bg-[#0d1424] border border-slate-800/90 rounded-2xl p-4">
                      <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300 mb-3">
                        Utility Priority Breakdown
                      </h3>
                      <div className="space-y-2">
                        {data.utility.categories.map((c) => {
                          const pct = data.utility.total_casts
                            ? Math.round((c.count / data.utility.total_casts) * 100)
                            : 0;
                          return (
                            <div key={c.category}>
                              <div className="flex justify-between text-xs mb-1">
                                <span className="capitalize font-medium text-slate-200">{c.category}</span>
                                <span className="text-slate-400">{c.count} ({pct}%)</span>
                              </div>
                              <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
                                <div
                                  className="h-full rounded-full"
                                  style={{ width: `${pct}%`, backgroundColor: CAT_COLORS[c.category] || '#38bdf8' }}
                                />
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </div>

                    <div className="bg-[#0d1424] border border-slate-800/90 rounded-2xl p-4">
                      <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300 mb-3">
                        Top Spatial Clusters
                      </h3>
                      <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                        {data.utility.clusters.slice(0, 6).map((c) => (
                          <div
                            key={c.cluster_id}
                            onClick={() => setHighlightPt({ nx: c.nx, ny: c.ny, callout: c.callout })}
                            className="p-2 rounded-lg bg-slate-900/70 border border-slate-800 hover:border-sky-500/50 flex items-center justify-between text-xs cursor-pointer"
                          >
                            <div>
                              <div className="font-semibold text-white">
                                #{c.cluster_id} {c.callout}
                              </div>
                              <div className="text-[11px] text-slate-400">
                                {c.top_item} • {c.top_player} ({c.rounds_count} rnds)
                              </div>
                            </div>
                            <span className="font-bold text-sky-400">{c.pct}%</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </>
              )}

              {tab === 'operator' && data && (
                <>
                  {/* Timing Posture Bar */}
                  <div className="bg-[#0d1424] border border-slate-800/90 rounded-2xl p-4">
                    <div className="flex items-center justify-between mb-3">
                      <h3 className="text-sm font-bold text-white">
                        {data.operator.target_weapon.toUpperCase()} Round Timing Posture
                      </h3>
                      <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-500/15 text-rose-300 border border-rose-500/30">
                        {data.operator.posture}
                      </span>
                    </div>
                    <div className="grid grid-cols-3 gap-3 text-center">
                      {(['0-20s', '20-40s', '40s+'] as const).map((b) => (
                        <div key={b} className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
                          <div className="text-xs text-slate-400">{b}</div>
                          <div className="text-xl font-bold text-white mt-0.5">
                            {data.operator.time_distribution[b] ?? 0}%
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Player & Agent Possession Matrix */}
                  <div className="bg-[#0d1424] border border-slate-800/90 rounded-2xl p-4">
                    <h3 className="text-sm font-bold text-white mb-3">Player & Agent Possession Matrix</h3>
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs text-left">
                        <thead className="text-slate-400 border-b border-slate-800">
                          <tr>
                            <th className="py-2">Player</th>
                            <th>Agent</th>
                            <th>Events</th>
                            <th>First Kills</th>
                            <th>0-20s</th>
                            <th>20-40s</th>
                            <th>Avg Loadout</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-800/70">
                          {data.operator.players.map((p) => (
                            <tr key={`${p.player}-${p.agent}`} className="hover:bg-slate-900/60">
                              <td className="py-2 font-semibold text-white">{p.player}</td>
                              <td className="text-sky-300">{p.agent}</td>
                              <td>{p.events}</td>
                              <td className="text-emerald-400 font-semibold">{p.first_kills}</td>
                              <td>{p.early_pct}%</td>
                              <td>{p.mid_pct}%</td>
                              <td>${p.avg_loadout.toLocaleString()}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </>
              )}

              {tab === 'antistrat' && data && (
                <>
                  <div className="bg-[#0d1424] border border-slate-800/90 rounded-2xl p-4 space-y-3">
                    <h3 className="text-sm font-bold text-white">Cloud9 Anti-Strat & Counter-Utility Playbook</h3>
                    {data.antistrat.map((p, i) => (
                      <div key={i} className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 space-y-1">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-bold text-amber-400">{p.priority}</span>
                          <span className="text-[11px] text-slate-400">{p.target_zone}</span>
                        </div>
                        <p className="text-xs text-white font-medium">{p.action}</p>
                        <p className="text-[11px] text-slate-400">Trigger: {p.trigger}</p>
                      </div>
                    ))}
                  </div>

                  {selfScout && (
                    <div className="bg-[#0d1424] border border-slate-800/90 rounded-2xl p-4 space-y-3">
                      <h3 className="text-sm font-bold text-white">
                        Cloud9 & Cloud9 GC Self-Scouting Audit
                      </h3>
                      <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                        {selfScout.habits.map((h: any, idx: number) => (
                          <div key={idx} className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800 text-xs">
                            <div className="flex justify-between mb-1">
                              <span className="font-bold text-sky-300">{h.team}</span>
                              <span className="text-[10px] px-2 py-0.5 rounded bg-amber-500/15 text-amber-300">
                                {h.risk}
                              </span>
                            </div>
                            <p className="text-white">{h.pattern}</p>
                            <p className="text-emerald-400/90 text-[11px] mt-1">Fix: {h.recommendation}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        ) : (
          /* Tab 4: 2D Round Timeline Replay */
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-7 bg-[#0d1424] border border-slate-800/90 rounded-2xl p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-sm font-bold text-white">2D Round Timeline Replay (0–100s)</h2>
                <div className="flex items-center gap-2">
                  <select
                    value={replayGame}
                    onChange={(e) => setReplayGame(e.target.value)}
                    className="bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white"
                  >
                    {(replayData?.games || []).map((g: any) => (
                      <option key={g.game_id} value={g.game_id}>
                        {g.map_name.toUpperCase()} — {g.teams}
                      </option>
                    ))}
                  </select>
                  <select
                    value={replayRound}
                    onChange={(e) => setReplayRound(Number(e.target.value))}
                    className="bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white"
                  >
                    {(replayData?.selected?.available_rounds || [1]).map((r: number) => (
                      <option key={r} value={r}>
                        Round {r}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="flex items-center gap-3 bg-slate-900/80 p-3 rounded-xl border border-slate-800">
                <button
                  onClick={() => {
                    if (replayTime >= 100) setReplayTime(0);
                    setIsPlaying(!isPlaying);
                  }}
                  className="p-2 rounded-lg bg-sky-500 text-slate-950 hover:bg-sky-400 cursor-pointer"
                >
                  {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                </button>
                <input
                  type="range"
                  min={0}
                  max={100}
                  value={replayTime}
                  onChange={(e) => setReplayTime(Number(e.target.value))}
                  className="flex-1 accent-sky-400"
                />
                <span className="text-xs font-mono text-sky-300 w-14 text-right">{replayTime}s</span>
              </div>

              <div className="relative w-full aspect-[16/11] bg-[#060911] rounded-xl border border-slate-800 overflow-hidden">
                <TacticalSvgMap
                  utilityPoints={visibleReplayEvents.filter((e: any) => e.kind === 'utility')}
                  operatorPoints={visibleReplayEvents.filter((e: any) => e.kind === 'weapon')}
                  clusters={[]}
                  showAimVectors={true}
                  highlight={null}
                  onHover={setHovered}
                />
              </div>
            </div>

            <div className="lg:col-span-5 bg-[#0d1424] border border-slate-800/90 rounded-2xl p-4">
              <h3 className="text-sm font-bold text-white mb-3">
                Chronological Event Feed ({visibleReplayEvents.length} events ≤ {replayTime}s)
              </h3>
              <div className="space-y-2 max-h-[540px] overflow-y-auto pr-1">
                {visibleReplayEvents.map((ev: any, idx: number) => (
                  <div key={idx} className="p-2.5 rounded-xl bg-slate-900/75 border border-slate-800 text-xs flex justify-between">
                    <div>
                      <span className="font-mono text-sky-400 mr-2">{ev.t.toFixed(1)}s</span>
                      <span className="font-semibold text-white">{ev.player}</span>{' '}
                      <span className="text-slate-400">({ev.agent})</span> →{' '}
                      <span className="text-amber-300">{ev.label}</span>
                    </div>
                    <span className="text-slate-400">{ev.callout}</span>
                  </div>
                ))}
              </div>
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

function SelectBox({
  label,
  value,
  onChange,
  options,
  allLabel,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: string[];
  allLabel: string;
}) {
  return (
    <label className="flex flex-col gap-1">
      <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">{label}</span>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="bg-slate-900 border border-slate-700/80 rounded-lg px-2.5 py-1.5 text-xs text-slate-100 focus:outline-none focus:border-sky-400"
      >
        <option value="">{allLabel}</option>
        {options.map((o) => (
          <option key={o} value={o}>
            {o}
          </option>
        ))}
      </select>
    </label>
  );
}

function KpiCard({ icon, label, value, sub }: { icon: React.ReactNode; label: string; value: string; sub: string }) {
  return (
    <div className="bg-[#0d1424] border border-slate-800/90 rounded-2xl p-4">
      <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
        <span>{label}</span>
        {icon}
      </div>
      <div className="text-2xl font-bold text-white">{value}</div>
      <div className="text-[11px] text-slate-400 mt-1 truncate">{sub}</div>
    </div>
  );
}

function TogglePill({ label, active, onClick }: { label: string; active: boolean; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className={`px-2.5 py-1 rounded-lg border transition cursor-pointer ${
        active ? 'bg-sky-500/20 border-sky-400/60 text-sky-300' : 'bg-slate-900 border-slate-700 text-slate-400'
      }`}
    >
      {label}
    </button>
  );
}

function TacticalSvgMap({
  utilityPoints,
  operatorPoints,
  clusters,
  showAimVectors,
  highlight,
  onHover,
}: {
  utilityPoints: any[];
  operatorPoints: any[];
  clusters: ClusterItem[];
  showAimVectors: boolean;
  highlight: { nx: number; ny: number; callout: string } | null;
  onHover: (pt: any) => void;
}) {
  return (
    <svg viewBox="0 0 1000 1000" className="w-full h-full select-none">
      {/* Tactical Grid Background */}
      <defs>
        <pattern id="grid" width="100" height="100" patternUnits="userSpaceOnUse">
          <path d="M 100 0 L 0 0 0 100" fill="none" stroke="#1e293b" strokeWidth="1" strokeOpacity="0.45" />
        </pattern>
      </defs>
      <rect width="1000" height="1000" fill="url(#grid)" />

      {/* Tactical Zone Frames */}
      <rect x="40" y="220" width="290" height="540" rx="16" fill="#0f172a" fillOpacity="0.45" stroke="#1e293b" />
      <text x="60" y="255" fill="#475569" fontSize="22" fontWeight="700">A SITE / A MAIN</text>

      <rect x="355" y="260" width="290" height="460" rx="16" fill="#0f172a" fillOpacity="0.45" stroke="#1e293b" />
      <text x="375" y="295" fill="#475569" fontSize="22" fontWeight="700">MID / CONNECTOR</text>

      <rect x="670" y="220" width="290" height="540" rx="16" fill="#0f172a" fillOpacity="0.45" stroke="#1e293b" />
      <text x="690" y="255" fill="#475569" fontSize="22" fontWeight="700">B / C SITE WING</text>

      <text x="380" y="95" fill="#38bdf8" fillOpacity="0.45" fontSize="20" fontWeight="700">DEFENDER SPAWN</text>
      <text x="380" y="920" fill="#f97316" fillOpacity="0.45" fontSize="20" fontWeight="700">ATTACKER SPAWN</text>

      {/* Utility Points + 3D Aim Vectors */}
      {utilityPoints.map((p, idx) => {
        const cx = p.nx * 920 + 40;
        const cy = p.ny * 920 + 40;
        const col = CAT_COLORS[p.category] || '#38bdf8';
        return (
          <g key={`u-${idx}`} onMouseEnter={() => onHover(p)} onMouseLeave={() => onHover(null)} className="cursor-pointer">
            {showAimVectors && (p.vx !== 0 || p.vy !== 0) && (
              <line
                x1={cx}
                y1={cy}
                x2={cx + p.vx * 26}
                y2={cy + p.vy * 26}
                stroke={col}
                strokeWidth="2"
                strokeOpacity="0.55"
              />
            )}
            <circle cx={cx} cy={cy} r={p.category === 'placeable' ? 6.5 : 4.5} fill={col} fillOpacity="0.72" />
          </g>
        );
      })}

      {/* Operator / Weapon Points */}
      {operatorPoints.map((p, idx) => {
        const cx = p.nx * 920 + 40;
        const cy = p.ny * 920 + 40;
        return (
          <rect
            key={`o-${idx}`}
            x={cx - 6}
            y={cy - 6}
            width="12"
            height="12"
            transform={`rotate(45 ${cx} ${cy})`}
            fill="#f43f5e"
            fillOpacity="0.85"
            stroke="#fff"
            strokeWidth="1"
            onMouseEnter={() => onHover(p)}
            onMouseLeave={() => onHover(null)}
            className="cursor-pointer"
          />
        );
      })}

      {/* Spatial Cluster Rings */}
      {clusters.map((c) => {
        const cx = c.nx * 920 + 40;
        const cy = c.ny * 920 + 40;
        return (
          <g key={`c-${c.cluster_id}`}>
            <circle cx={cx} cy={cy} r="28" fill="#38bdf8" fillOpacity="0.12" stroke="#38bdf8" strokeWidth="2.5" strokeDasharray="6 4" />
            <circle cx={cx + 20} cy={cy - 20} r="13" fill="#0ea5e9" />
            <text x={cx + 20} y={cy - 15} textAnchor="middle" fill="#070b14" fontSize="13" fontWeight="800">
              {c.cluster_id}
            </text>
          </g>
        );
      })}

      {/* Active Highlight Target */}
      {highlight && (
        <g>
          <circle
            cx={highlight.nx * 920 + 40}
            cy={highlight.ny * 920 + 40}
            r="44"
            fill="none"
            stroke="#facc15"
            strokeWidth="4"
          />
          <circle
            cx={highlight.nx * 920 + 40}
            cy={highlight.ny * 920 + 40}
            r="10"
            fill="#facc15"
          />
        </g>
      )}
    </svg>
  );
}
