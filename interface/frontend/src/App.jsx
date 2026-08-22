import React, { useState, useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import {
  ShieldAlert,
  MapPin,
  Settings,
  Activity,
  CheckCircle2,
  Clock,
  Server,
  User,
  Flame,
  Truck,
  AlertTriangle,
  Cpu,
  Map as MapIcon,
  Calendar,
  ClipboardList,
  /* ── GGDO Strategic Extension icons (added) ── */
  Building2,
  BarChart3,
  Zap,
  Target,
  GitBranch,
  // Emergency Support Icons
  Shield,
  HeartPulse,
  AlertOctagon,
} from "lucide-react";

// ── GGDO Strategic Extension: inline sub-components (added) ─────────────────

function DistrictTable() {
  const [rows, setRows] = React.useState([]);
  React.useEffect(() => {
    fetch("/strategic/districts")
      .then(r => r.json())
      .then(d => setRows(d.districts || []))
      .catch(() => { });
  }, []);
  if (!rows.length) return <p className="text-[10px] text-slate-400 font-mono text-center py-6">Run optimization first.</p>;
  return (
    <div className="flex flex-col gap-1.5">
      {rows.map(r => (
        <div key={r.district} className="bg-white border border-slate-100 rounded-xl p-2.5 text-[9px] font-mono">
          <div className="flex justify-between items-center mb-1">
            <span className="font-bold text-slate-800 truncate max-w-[120px]">{r.district}</span>
            <span className={`font-black px-1.5 py-0.5 rounded text-[8px] ${r.coverage_pct >= 80 ? "bg-emerald-50 text-emerald-700" : r.coverage_pct >= 50 ? "bg-amber-50 text-amber-700" : "bg-rose-50 text-rose-700"}`}>
              {r.coverage_pct}%
            </span>
          </div>
          <div className="flex justify-between text-slate-400">
            <span>Pop: {(r.total_population || 0).toLocaleString()}</span>
            <span>Avg RT: {r.avg_response_time_min ?? "—"}m</span>
          </div>
          <div className="h-1 bg-slate-100 rounded-full mt-1.5 overflow-hidden">
            <div className="h-full bg-violet-500 transition-all" style={{ width: `${r.coverage_pct || 0}%` }} />
          </div>
        </div>
      ))}
    </div>
  );
}

function StationTable() {
  const [rows, setRows] = React.useState([]);
  React.useEffect(() => {
    fetch("/strategic/stations")
      .then(r => r.json())
      .then(d => setRows(d.stations || []))
      .catch(() => { });
  }, []);
  if (!rows.length) return <p className="text-[10px] text-slate-400 font-mono text-center py-6">Run optimization first.</p>;
  return (
    <div className="flex flex-col gap-1.5">
      {rows.map(r => (
        <div key={r.station_id} className={`bg-white border rounded-xl p-2.5 text-[9px] font-mono ${r.station_type === "candidate" ? "border-violet-200 bg-violet-50/40" : "border-slate-100"}`}>
          <div className="flex justify-between items-center">
            <span className="font-bold text-slate-800">{r.station_id}</span>
            <span className={`text-[7px] font-black uppercase px-1.5 py-0.5 rounded ${r.station_type === "candidate" ? "bg-violet-100 text-violet-700" : "bg-slate-100 text-slate-500"}`}>
              {r.station_type}
            </span>
          </div>
          <div className="text-slate-400 mt-0.5">{r.district}</div>
          <div className="flex justify-between text-slate-500 mt-1">
            <span>Served: {(r.population_served || 0).toLocaleString()}</span>
            <span>Nodes: {r.covered_node_count}</span>
          </div>
        </div>
      ))}
    </div>
  );
}

function GapsPanel() {
  const [gaps, setGaps] = React.useState(null);
  React.useEffect(() => {
    fetch("/strategic/gaps")
      .then(r => r.json())
      .then(d => setGaps(d))
      .catch(() => { });
  }, []);
  if (!gaps) return <p className="text-[10px] text-slate-400 font-mono text-center py-6">Loading gaps…</p>;
  const { gap_summary, high_population_gaps, hazard_coverage_gaps } = gaps;
  return (
    <div className="flex flex-col gap-3">
      {/* Summary */}
      <div className="bg-rose-50 border border-rose-100 rounded-xl p-3 text-[9px] font-mono flex flex-col gap-1">
        <span className="text-rose-700 font-black uppercase text-[8px]">Gap Summary</span>
        <div className="flex justify-between"><span className="text-rose-600">Uncovered Nodes</span><span className="font-bold text-rose-800">{gap_summary?.uncovered_count}</span></div>
        <div className="flex justify-between"><span className="text-rose-600">High-Pop Gaps</span><span className="font-bold text-rose-800">{gap_summary?.high_pop_gap_count}</span></div>
        <div className="flex justify-between"><span className="text-rose-600">Rural/Hill Gaps</span><span className="font-bold text-rose-800">{gap_summary?.rural_hill_gap_count}</span></div>
        <div className="flex justify-between"><span className="text-rose-600">Hazard Gaps</span><span className="font-bold text-rose-800">{gap_summary?.hazard_gap_count}</span></div>
        <div className="flex justify-between"><span className="text-rose-600">Uncovered Pop.</span><span className="font-bold text-rose-800">{(gap_summary?.total_uncovered_population || 0).toLocaleString()}</span></div>
      </div>

      {/* High-pop gaps */}
      {(high_population_gaps || []).slice(0, 4).map(g => (
        <div key={g.node_id} className="bg-white border border-rose-100 rounded-xl p-2.5 text-[9px] font-mono">
          <div className="flex justify-between"><span className="font-bold text-rose-700">{g.district}</span><span className="text-slate-400">{g.zone_type}</span></div>
          <div className="flex justify-between text-slate-500 mt-0.5">
            <span>Pop: {(g.population || 0).toLocaleString()}</span>
            <span>RT: {g.response_time_min ?? "∞"}m / {g.threshold_min}m limit</span>
          </div>
        </div>
      ))}

      {/* Hazard gaps */}
      {(hazard_coverage_gaps || []).map(h => (
        <div key={h.hazard_id} className="bg-orange-50 border border-orange-100 rounded-xl p-2.5 text-[9px] font-mono">
          <div className="flex justify-between"><span className="font-bold text-orange-700">{h.name}</span><span className="text-orange-400 uppercase">{h.type}</span></div>
          <div className="flex justify-between text-slate-500 mt-0.5">
            <span>Severity: {h.severity}</span>
            <span>RT: {h.response_time_min ?? "∞"}m</span>
          </div>
        </div>
      ))}
    </div>
  );
}

function IterationLog({ log }) {
  if (!log || !log.length) return <p className="text-[10px] text-slate-400 font-mono text-center py-6">Run optimization to see iteration log.</p>;
  const ruleColors = { P1: "text-blue-600 bg-blue-50", P2: "text-amber-600 bg-amber-50", P3: "text-red-600 bg-red-50", P4: "text-green-600 bg-green-50" };
  return (
    <div className="flex flex-col gap-2">
      {log.map((entry, i) => {
        const rule = (entry.rule_applied || "").slice(0, 2);
        const color = ruleColors[rule] || "text-slate-600 bg-slate-100";
        return (
          <div key={i} className="bg-white border border-slate-100 rounded-xl p-2.5 text-[9px] font-mono">
            <div className="flex justify-between items-center mb-1">
              <span className="text-slate-400">Iter {entry.iteration}</span>
              <span className={`font-black px-1.5 py-0.5 rounded text-[8px] ${color}`}>{entry.rule_applied}</span>
            </div>
            <p className="text-slate-500 text-[8px] leading-relaxed">{entry.description}</p>
            <div className="flex justify-between text-slate-400 mt-1">
              <span>Coverage: {(entry.coverage_score * 100).toFixed(1)}%</span>
              <span>Stations: {entry.station_count}</span>
            </div>
            {entry.stations_added?.length > 0 && <div className="text-emerald-600 text-[8px] mt-0.5">+ {entry.stations_added.join(", ")}</div>}
            {entry.stations_removed?.length > 0 && <div className="text-rose-600 text-[8px]">− {entry.stations_removed.join(", ")}</div>}
          </div>
        );
      })}
    </div>
  );
}
// ─────────────────────────────────────────────────────────────────────────────

const getBackendUrls = () => {
  const envUrl = import.meta.env.VITE_API_URL;
  if (envUrl) {
    const httpBase = envUrl.replace(/\/$/, "");
    const wsBase = httpBase.replace(/^http/, "ws");
    return {
      http: `${httpBase}/override`,
      ws: `${wsBase}/ws`
    };
  }
  const hostName = window.location.hostname || "localhost";
  let port = window.location.port;
  if (port === "5173") {
    port = "8000";
  }
  const hostWithPort = port ? `${hostName}:${port}` : hostName;
  const protocol = window.location.protocol;
  const wsProtocol = protocol === "https:" ? "wss:" : "ws:";
  return {
    http: `${protocol}//${hostWithPort}/override`,
    ws: `${wsProtocol}//${hostWithPort}/ws`
  };
};

export default function App() {
  const [scenario, setScenario] = useState("normal");
  const [simRunning, setSimRunning] = useState(false);
  const [incidents, setIncidents] = useState([]);
  const [units, setUnits] = useState([]);
  const [clockTime, setClockTime] = useState(0);
  const [simStep, setSimStep] = useState(0);
  const [activeEscalation, setActiveEscalation] = useState(null);
  const [selectedIncident, setSelectedIncident] = useState(null);
  const [overridesLog, setOverridesLog] = useState([]);
  const [dispatcherName, setDispatcherName] = useState("V. Raman");
  const [activeSidebarTab, setActiveSidebarTab] = useState("map"); // 'map', 'fleet', 'settings', 'handoff'
  const [filterAvailableOnly, setFilterAvailableOnly] = useState(false);
  const [handoffs, setHandoffs] = useState([]);
  const [selectedHandoff, setSelectedHandoff] = useState(null);

  // ── GGDO Strategic Extension state (added — no existing state modified) ─────
  const [strategicStatus, setStrategicStatus] = useState(null);   // /strategic/status
  const [strategicResult, setStrategicResult] = useState(null);   // /strategic/run result
  const [strategicRunning, setStrategicRunning] = useState(false);  // loading flag
  const [strategicTab, setStrategicTab] = useState("overview"); // overview|districts|stations|gaps|log
  const [showHeatmap, setShowHeatmap] = useState(true);
  const [showCandidates, setShowCandidates] = useState(true);
  const [showHazards, setShowHazards] = useState(true);
  // ─────────────────────────────────────────────────────────────────────────────

  // Emergency Services support states
  const [contactedServices, setContactedServices] = useState({}); // { [incidentId]: { POLICE: bool, MEDICAL: bool, ... } }
  const [handoffModalOpen, setHandoffModalOpen] = useState(false);
  const [handoffModalService, setHandoffModalService] = useState(null);
  const [handoffModalDraft, setHandoffModalDraft] = useState("");
  const [sendingHandoff, setSendingHandoff] = useState(false);
  const [toast, setToast] = useState(null);

  // Incident closure form states
  const [closureWaterUsed, setClosureWaterUsed] = useState("5000");
  const [closureCasualties, setClosureCasualties] = useState("0");
  const [closureDamage, setClosureDamage] = useState("5,00,000");
  const [closureCause, setClosureCause] = useState("Under Investigation");
  const [closureRemarks, setClosureRemarks] = useState("Scene overhauled and cooled. Area handed back to local authorities.");
  const [closureModalOpen, setClosureModalOpen] = useState(false);
  const [closureNoteText, setClosureNoteText] = useState("");
  const [generatingClosure, setGeneratingClosure] = useState(false);
  const [resolvingIncident, setResolvingIncident] = useState(false);

  // Shift follow-up form states
  const [closureTab, setClosureTab] = useState("final"); // final | followup
  const [followupProgress, setFollowupProgress] = useState("Under Containment");
  const [followupNextActions, setFollowupNextActions] = useState("Hotspot monitoring and structural integrity assessment.");
  const [followupDate, setFollowupDate] = useState(() => {
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    return tomorrow.toISOString().split("T")[0];
  });
  const [followupRemarks, setFollowupRemarks] = useState("Main flames extinguished. Hotspots remain active under building eaves.");
  const [followupModalOpen, setFollowupModalOpen] = useState(false);
  const [followupNoteText, setFollowupNoteText] = useState("");
  const [generatingFollowup, setGeneratingFollowup] = useState(false);
  const [savingFollowup, setSavingFollowup] = useState(false);

  // Inter-departmental handoff form states
  const [handoffTargetDept, setHandoffTargetDept] = useState("POLICE");
  const [handoffReason, setHandoffReason] = useState("Requesting security patrol and crowd/traffic control to secure the perimeter now that fire operations are over.");
  const [handoffRemarks, setHandoffRemarks] = useState("Scene handed over to Local Police Command. TNFRS crews returning to base.");
  const [handoffDeptModalOpen, setHandoffDeptModalOpen] = useState(false);
  const [handoffDeptNoteText, setHandoffDeptNoteText] = useState("");
  const [generatingDeptHandoff, setGeneratingDeptHandoff] = useState(false);
  const [savingDeptHandoff, setSavingDeptHandoff] = useState(false);

  const mapContainer = useRef(null);
  const map = useRef(null);
  const socket = useRef(null);
  const markersRef = useRef([]);

  // Initialize Maplibre Map with Positron Light Theme
  useEffect(() => {
    if (map.current) return;

    map.current = new maplibregl.Map({
      container: mapContainer.current,
      style: "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json", // High quality light theme matching Dribbble style
      center: [80.22, 13.04],
      zoom: 11
    });

    map.current.on("load", () => {
      // Add source for coverage zones
      map.current.addSource("coverage", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] }
      });

      // Fill layer
      map.current.addLayer({
        id: "coverage-fill",
        type: "fill",
        source: "coverage",
        paint: {
          "fill-color": [
            "case",
            ["==", ["get", "coverage"], 1],
            "#2ec4b6", // Pastel emerald/teal if covered
            "#ff9f1c"  // Pastel orange if uncovered
          ],
          "fill-opacity": 0.08
        }
      });

      // Outline layer
      map.current.addLayer({
        id: "coverage-outline",
        type: "line",
        source: "coverage",
        paint: {
          "line-color": "#cbd5e1",
          "line-width": 0.5,
          "line-opacity": 0.5
        }
      });

      // Circle source for Conformal Uncertainty Prediction
      map.current.addSource("conformal-circle", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] }
      });

      map.current.addLayer({
        id: "conformal-fill",
        type: "fill",
        source: "conformal-circle",
        paint: {
          "fill-color": "#3b82f6", // Blue uncertainty circle
          "fill-opacity": 0.04
        }
      });

      map.current.addLayer({
        id: "conformal-outline",
        type: "line",
        source: "conformal-circle",
        paint: {
          "line-color": "#3b82f6",
          "line-width": 1.25,
          "line-dasharray": [4, 3]
        }
      });

      // ── GGDO Strategic Extension map sources & layers (added) ───────────────

      // Heatmap grid source
      map.current.addSource("strategic-heatmap", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] }
      });
      map.current.addLayer({
        id: "strategic-heatmap-fill",
        type: "fill",
        source: "strategic-heatmap",
        paint: {
          "fill-color": [
            "case",
            ["==", ["get", "coverage_status"], "covered"], "#22c55e",
            ["==", ["get", "coverage_status"], "partial"], "#f59e0b",
            "#ef4444"
          ],
          "fill-opacity": 0.18
        },
        layout: { visibility: "none" }
      });
      map.current.addLayer({
        id: "strategic-heatmap-outline",
        type: "line",
        source: "strategic-heatmap",
        paint: { "line-color": "#94a3b8", "line-width": 0.3, "line-opacity": 0.4 },
        layout: { visibility: "none" }
      });

      // Candidate stations source
      map.current.addSource("strategic-candidates", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] }
      });
      map.current.addLayer({
        id: "strategic-candidates-circle",
        type: "circle",
        source: "strategic-candidates",
        paint: {
          "circle-radius": 10,
          "circle-color": "#7c3aed",
          "circle-stroke-width": 2,
          "circle-stroke-color": "#ffffff",
          "circle-opacity": 0.9
        },
        layout: { visibility: "none" }
      });

      // Hazard zones source
      map.current.addSource("strategic-hazards", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] }
      });
      map.current.addLayer({
        id: "strategic-hazards-circle",
        type: "circle",
        source: "strategic-hazards",
        paint: {
          "circle-radius": ["+", 6, ["*", ["get", "severity"], 8]],
          "circle-color": "#dc2626",
          "circle-stroke-width": 1.5,
          "circle-stroke-color": "#ffffff",
          "circle-opacity": 0.75
        },
        layout: { visibility: "none" }
      });
      // ────────────────────────────────────────────────────────────────────────
    }); // end map.on("load")
  }, []);

  // ── GGDO Strategic Extension: fetch status on mount (added) ──────────────
  useEffect(() => {
    fetch("/strategic/status")
      .then(r => r.json())
      .then(d => setStrategicStatus(d))
      .catch(() => { });
  }, []);

  // Toggle strategic map layer visibility when checkboxes change
  useEffect(() => {
    if (!map.current) return;
    const toggle = (layerId, visible) => {
      if (map.current.getLayer(layerId)) {
        map.current.setLayoutProperty(layerId, "visibility", visible ? "visible" : "none");
      }
    };
    toggle("strategic-heatmap-fill", showHeatmap);
    toggle("strategic-heatmap-outline", showHeatmap);
    toggle("strategic-candidates-circle", showCandidates);
    toggle("strategic-hazards-circle", showHazards);
  }, [showHeatmap, showCandidates, showHazards]);

  // Run full GGDO optimization
  const runStrategicOptimization = async () => {
    setStrategicRunning(true);
    try {
      const res = await fetch("/strategic/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({})
      });
      const data = await res.json();
      setStrategicResult(data);

      // Fetch & render heatmap grid
      const hmRes = await fetch("/strategic/heatmap?grid_size=14");
      const hmData = await hmRes.json();
      if (map.current && map.current.getSource("strategic-heatmap")) {
        const hmFeatures = (hmData.cells || []).map(cell => ({
          type: "Feature",
          geometry: { type: "Polygon", coordinates: [_squarePoly(cell.lat, cell.lon, 0.012)] },
          properties: { response_time_min: cell.response_time_min, coverage_status: cell.coverage_status }
        }));
        map.current.getSource("strategic-heatmap").setData({ type: "FeatureCollection", features: hmFeatures });
      }

      // Render candidate stations on map
      if (map.current && map.current.getSource("strategic-candidates")) {
        const candFeatures = (data.candidates || []).map(c => ({
          type: "Feature",
          geometry: { type: "Point", coordinates: [c.longitude, c.latitude] },
          properties: { station_id: c.station_id, name: c.name, district: c.district }
        }));
        map.current.getSource("strategic-candidates").setData({ type: "FeatureCollection", features: candFeatures });
      }

      // Fetch raw hazard coords and render hazard circles
      const stRes = await fetch("/strategic/status");
      const stData = await stRes.json();
      const rawHz = stData.hazard_zones || [];
      if (map.current && map.current.getSource("strategic-hazards")) {
        const hzFeatures = rawHz.map(h => ({
          type: "Feature",
          geometry: { type: "Point", coordinates: [h.longitude, h.latitude] },
          properties: { name: h.name, severity: h.severity, type: h.type }
        }));
        map.current.getSource("strategic-hazards").setData({ type: "FeatureCollection", features: hzFeatures });
      }

      setShowHeatmap(true);
      setShowCandidates(true);
      setShowHazards(true);
    } catch (e) {
      console.error("Strategic optimization failed:", e);
    } finally {
      setStrategicRunning(false);
    }
  };

  // Helper: axis-aligned square polygon coords for heatmap cells
  const _squarePoly = (lat, lon, size) => {
    const h = size / 2;
    return [
      [lon - h, lat - h], [lon + h, lat - h],
      [lon + h, lat + h], [lon - h, lat + h], [lon - h, lat - h]
    ];
  };
  // ─────────────────────────────────────────────────────────────────────────

  // Update Map layers, markers, and shapes
  useEffect(() => {
    if (!map.current) return;

    // Clear old markers
    markersRef.current.forEach(m => m.remove());
    markersRef.current = [];

    // Add unit markers (styled as clean grey circles with white index, matching Dribbble)
    units.forEach(u => {
      const el = document.createElement("div");
      el.className = `w-7 h-7 rounded-full border-2 border-white shadow-md flex items-center justify-center text-white font-mono font-bold text-[9px] transition-all duration-300 ${u.available
          ? "bg-slate-900 hover:bg-slate-800 hover:scale-110"
          : "bg-slate-300 text-slate-650 opacity-60 border-dashed"
        }`;

      el.innerHTML = `<span title="Unit: ${u.unit_id} (${u.appliance_type})">${u.unit_id.replace("APP", "")}</span>`;

      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([u.lon, u.lat])
        .addTo(map.current);
      markersRef.current.push(marker);
    });

    // Add incident markers (styled as dark circular markers with fire icons/numbers)
    incidents.forEach(inc => {
      if (inc.status === "resolved") return;
      const el = document.createElement("div");

      const pulseColor = inc.status === "escalated" ? "bg-amber-400" : "bg-rose-500";
      const iconBg = inc.status === "escalated" ? "bg-amber-500" : "bg-rose-600";

      el.innerHTML = `
        <div class="relative w-8 h-8 flex items-center justify-center cursor-pointer">
          <div class="absolute inset-0 rounded-full ${pulseColor} animate-ping opacity-20"></div>
          <div class="relative w-6 h-6 rounded-full ${iconBg} border border-white flex items-center justify-center text-white shadow shadow-black/10">
            <svg xmlns="http://www.w3.org/2000/svg" class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>
            </svg>
          </div>
        </div>
      `;

      el.addEventListener("click", () => {
        setSelectedIncident(inc);
      });

      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([inc.lon, inc.lat])
        .addTo(map.current);
      markersRef.current.push(marker);
    });
  }, [units, incidents]);

  // WebSocket connection & scenario starting
  const startSimulation = () => {
    if (socket.current) {
      socket.current.close();
    }

    setIncidents([]);
    setUnits([]);
    setSimRunning(true);

    socket.current = new WebSocket(getBackendUrls().ws);

    socket.current.onopen = () => {
      console.log("WebSocket connected.");
      socket.current.send(JSON.stringify({ type: "start_simulation", scenario: scenario }));
    };

    socket.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === "simulation_step") {
        setUnits(data.units);
        setIncidents(data.incidents);
        setClockTime(data.clock);
        setSimStep(data.step);

        // Update GeoJSON source for coverage map
        if (map.current && map.current.getSource("coverage")) {
          map.current.getSource("coverage").setData(data.coverage);
        }

        // Check for new escalation events. During simulation we do not set activeEscalation (which triggers the blocking popup modal).
        const escalated = data.incidents.find(i => i.status === "escalated" || i.status === "pending" && i.should_escalate);
        if (escalated) {
          // Highlight uncertainty radius (conformal predicted radius) on map
          drawUncertaintyRadius(escalated);
        } else {
          clearUncertaintyRadius();
        }
        setActiveEscalation(null);
      }
    };

    socket.current.onclose = () => {
      setSimRunning(false);
      console.log("WebSocket closed.");
    };
  };

  const drawUncertaintyRadius = (inc) => {
    if (!map.current) return;
    const center = [inc.lon, inc.lat];
    const upperLimitMin = inc.ci_upper || 10.0;
    const radiusKm = upperLimitMin * 0.4; // proxy radius
    const points = 64;
    const coords = [];
    const distanceX = radiusKm / (111.32 * Math.cos((inc.lat * Math.PI) / 180));
    const distanceY = radiusKm / 110.57;

    for (let i = 0; i < points; i++) {
      const theta = (i / points) * (2 * Math.PI);
      const x = distanceX * Math.cos(theta);
      const y = distanceY * Math.sin(theta);
      coords.push([center[0] + x, center[1] + y]);
    }
    coords.push(coords[0]); // Close polygon

    const geojson = {
      type: "FeatureCollection",
      features: [{
        type: "Feature",
        geometry: {
          type: "Polygon",
          coordinates: [coords]
        }
      }]
    };

    if (map.current.getSource("conformal-circle")) {
      map.current.getSource("conformal-circle").setData(geojson);
    }
  };

  const clearUncertaintyRadius = () => {
    if (map.current && map.current.getSource("conformal-circle")) {
      map.current.getSource("conformal-circle").setData({ type: "FeatureCollection", features: [] });
    }
  };

  // Dispatch overrides submission
  const handleOverride = async (incidentId, chosenUnitId, triggerType) => {
    // If simulation is running, send the event over WebSocket
    if (simRunning && socket.current && socket.current.readyState === WebSocket.OPEN) {
      socket.current.send(JSON.stringify({
        type: "override_dispatch",
        incident_id: incidentId,
        unit_id: chosenUnitId,
        approved_by: dispatcherName,
        trigger_type: triggerType
      }));

      // Update local UI states immediately for responsiveness
      setOverridesLog(prev => [
        ...prev,
        {
          timestamp: new Date().toLocaleTimeString(),
          incident_id: incidentId,
          dispatcher_decision: chosenUnitId,
          approved_by: dispatcherName,
          trigger_type: triggerType
        }
      ]);
      setActiveEscalation(null);
      clearUncertaintyRadius();
      setIncidents(prev => prev.map(inc => {
        if (inc.incident_id === incidentId) {
          return { ...inc, status: "dispatched", recommended_units: [chosenUnitId] };
        }
        return inc;
      }));
      return;
    }

    // Otherwise fall back to HTTP POST for static incidents
    try {
      const res = await fetch(getBackendUrls().http, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          unit_id: chosenUnitId,
          incident_id: incidentId,
          approved_by: dispatcherName,
          trigger_type: triggerType
        })
      });
      const data = await res.json();
      if (data.success) {
        setOverridesLog(prev => [
          ...prev,
          {
            timestamp: new Date().toLocaleTimeString(),
            incident_id: incidentId,
            dispatcher_decision: chosenUnitId,
            approved_by: dispatcherName,
            trigger_type: triggerType
          }
        ]);
        setActiveEscalation(null);
        clearUncertaintyRadius();

        // Update local incidents status
        setIncidents(prev => prev.map(inc => {
          if (inc.incident_id === incidentId) {
            return { ...inc, status: "dispatched", recommended_units: [chosenUnitId] };
          }
          return inc;
        }));
      }
    } catch (e) {
      console.error("Override submission failed:", e);
    }
  };

  const generateHandoffDraft = (serviceName, incident) => {
    if (!incident) return "";
    const timeStr = new Date().toLocaleString();
    const incId = incident.incident_id;
    const type = incident.type;
    const sev = incident.severity;
    const lat = incident.lat?.toFixed(4);
    const lon = incident.lon?.toFixed(4);
    const priority = sev === 4 ? "CRITICAL" : sev === 3 ? "HIGH" : sev === 2 ? "MEDIUM" : "LOW";

    if (serviceName === "POLICE") {
      const crowd = sev >= 3 ? "Large / agitated (100+ people)" : "Moderate / curious (30-50 people)";
      const threat = sev >= 3 ? "High" : "Medium";
      return `Police Assistance Request
Incident ID: ${incId}
Date/Time: ${timeStr}
Location: Lat ${lat}, Lon ${lon}
Incident Type: ${type}
Priority: ${priority}
Security Situation
Crowd size/behavior: ${crowd}
Threat level: ${threat}
Trapped/hostile persons: None
Perimeter secured: No
Evacuation route status: Obstructed by onlookers
Scene Conditions
Fire status: Active
Traffic congestion: Yes
Access barriers: Yes
Hazardous zones: Yes
Road/access status: Blocked
Current Action
Crowd control initiated: No
Road blockades set up: No
Areas needing immediate security: Perimeter access lane
Unresolved Issue
Crowds block access for fire tenders; traffic backup requires route diversion.
Requested Action
Dispatch Police units for crowd control, perimeter security, and traffic management.`;
    } else if (serviceName === "HAZMAT") {
      const leak = sev >= 3 ? "Active" : "Contained";
      const vol = sev >= 3 ? "Approx 500 liters" : "Approx 50 liters";
      return `Hazmat Assistance Request
Incident ID: ${incId}
Date/Time: ${timeStr}
Location: Lat ${lat}, Lon ${lon}
Incident Type: ${type}
Priority: ${priority}
Hazard Situation
Chemical/material type: Industrial solvent
Leak status: ${leak}
Spill volume: ${vol}
Toxic vapor threat: Yes
Waterway contamination: Yes
Scene Conditions
Fire status: Active
Explosion risk: Yes
Corrosive threat: Yes
Reactive threat: No
Road/access status: Blocked
Current Action
Containment initiated: Yes
Evacuation radius established: Yes
Unresolved Issue
Unidentified corrosive chemical leaking from industrial drums near water drain.
Requested Action
Dispatch Hazmat containment team for chemical identification, neutralization, and isolation support.`;
    } else if (serviceName === "FIRE SUPPORT") {
      const spread = sev >= 3 ? "High" : "Medium";
      return `Fire Support Request
Incident ID: ${incId}
Date/Time: ${timeStr}
Location: Lat ${lat}, Lon ${lon}
Incident Type: ${type}
Priority: ${priority}
Fire Situation
Fire spread rate: ${spread}
Structure type affected: Commercial building
Water pressure/sources: Insufficient
Backdraft risk: Yes
Flashover risk: Yes
Scene Conditions
Smoke density: Heavy
Wind speed/direction: 15 km/h NE
Adjoining structures threatened: Yes
Power lines down: Yes
Road/access status: Blocked
Current Action
Attack strategy: Defensive
Auxiliary water supply connected: No
Unresolved Issue
Rapidly spreading structural fire threatening neighboring warehouse containing flammable materials.
Requested Action
Dispatch auxiliary fire support units and high-capacity water tenders for containment backup.`;
    } else { // MEDICAL TEAM
      const injured = sev >= 3 ? "5-8 persons" : "1-2 persons";
      const trapped = sev >= 3 ? "3 persons" : "None";
      const conscious = sev >= 3 ? "Unconscious" : "Conscious";
      return `Medical Assistance Request
Incident ID: ${incId}
Date/Time: ${timeStr}
Location: Lat ${lat}, Lon ${lon}
Incident Type: ${type}
Priority: ${priority}
Patient Situation
Total injured: ${injured}
Trapped persons: ${trapped}
Conscious/unconscious: ${conscious}
Visible major injuries: Thermal burns and smoke inhalation
Patients requiring immediate evacuation: 3
Scene Conditions
Fire status: Active
Smoke/toxic exposure: Yes
Chemical hazard: No
Structural risk: Yes
Road/access status: Blocked
Current Action
First aid provided: Yes
Evacuation started: Yes
Patients awaiting medical assistance: 3
Unresolved Issue
13 injured persons require medical assessment; 2 trapped occupants require rescue and medical evaluation.
Requested Action
Dispatch EMS/ambulance support for casualty assessment, treatment and evacuation.`;
    }
  };

  const showToast = (message) => {
    setToast({ message });
    setTimeout(() => {
      setToast(null);
    }, 4500);
  };

  const openHandoffModal = async (serviceName) => {
    if (!selectedIncident) return;
    
    // Open modal immediately with loading message
    setHandoffModalService(serviceName);
    setHandoffModalDraft("Contacting AI dispatch agent to process incident data and generate filled template...");
    setHandoffModalOpen(true);

    try {
      const urls = getBackendUrls();
      const endpoint = urls.http.replace(/\/override$/, "/api/emergency/handoff");
      const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          service_name: serviceName,
          incident: selectedIncident
        })
      });
      const data = await res.json();
      if (data.success && data.template) {
        setHandoffModalDraft(data.template);
      } else {
        const fallback = generateHandoffDraft(serviceName, selectedIncident);
        setHandoffModalDraft(fallback);
      }
    } catch (e) {
      console.error("Failed to generate emergency template using LLM:", e);
      const fallback = generateHandoffDraft(serviceName, selectedIncident);
      setHandoffModalDraft(fallback);
    }
  };

  const sendHandoffNote = () => {
    if (!selectedIncident || !handoffModalService) return;
    setSendingHandoff(true);
    // Simulate API transmission with a premium loading sequence
    setTimeout(() => {
      setContactedServices(prev => {
        const incidentContacts = prev[selectedIncident.incident_id] || {};
        return {
          ...prev,
          [selectedIncident.incident_id]: {
            ...incidentContacts,
            [handoffModalService]: true
          }
        };
      });
      setSendingHandoff(false);
      setHandoffModalOpen(false);
      showToast(`Handoff summary successfully processed and transmitted to ${handoffModalService} dispatcher channel.`);
      setHandoffModalService(null);
      setHandoffModalDraft("");
    }, 1200);
  };

  const generateClosureNote = async () => {
    if (!selectedIncident) return;
    setGeneratingClosure(true);
    setClosureNoteText("Contacting AI dispatcher to compile scene metrics and generate final conclusion report...");
    setClosureModalOpen(true);

    try {
      const urls = getBackendUrls();
      const endpoint = urls.http.replace(/\/override$/, "/api/emergency/closure");
      const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          incident: selectedIncident,
          user_inputs: {
            water_used: closureWaterUsed,
            casualties: closureCasualties,
            cause: closureCause,
            damage: closureDamage,
            remarks: closureRemarks
          }
        })
      });
      const data = await res.json();
      if (data.success && data.template) {
        setClosureNoteText(data.template);
      } else {
        setClosureNoteText(`--- INCIDENT CONCLUSION REPORT ---
Incident ID: ${selectedIncident.incident_id}
Date/Time: ${new Date().toLocaleString()}
Type & Location: ${selectedIncident.type} at Lat ${selectedIncident.lat?.toFixed(4)}, Lon ${selectedIncident.lon?.toFixed(4)}
Dispatch Summary: Mobilized units ${selectedIncident.recommended_units?.join(", ") || "None"}.

Scene Metrics:
- Water/foam volume expended: ${closureWaterUsed} Liters
- Confirmed casualties: ${closureCasualties}
- Estimated damage: ${closureDamage}

Final Investigation Findings:
- Probable Cause: ${closureCause}

Chronological Summary of Operations:
TNFRS units responded and combatting operations were completed successfully. Containment established, cooling and overhaul completed.

Officer Remarks:
${closureRemarks}`);
      }
    } catch (e) {
      console.error("Failed to generate conclusion report:", e);
      setClosureNoteText(`--- INCIDENT CONCLUSION REPORT ---
Incident ID: ${selectedIncident.incident_id}
Date/Time: ${new Date().toLocaleString()}
Type & Location: ${selectedIncident.type} at Lat ${selectedIncident.lat?.toFixed(4)}, Lon ${selectedIncident.lon?.toFixed(4)}
Dispatch Summary: Mobilized units ${selectedIncident.recommended_units?.join(", ") || "None"}.

Scene Metrics:
- Water/foam volume expended: ${closureWaterUsed} Liters
- Confirmed casualties: ${closureCasualties}
- Estimated damage: ${closureDamage}

Final Investigation Findings:
- Probable Cause: ${closureCause}

Chronological Summary of Operations:
TNFRS units responded and combatting operations were completed successfully. Containment established, cooling and overhaul completed.

Officer Remarks:
${closureRemarks}`);
    } finally {
      setGeneratingClosure(false);
    }
  };

  const submitIncidentClosure = async () => {
    if (!selectedIncident) return;
    setResolvingIncident(true);

    try {
      if (simRunning && socket.current && socket.current.readyState === WebSocket.OPEN) {
        // Send resolve event over websocket
        socket.current.send(JSON.stringify({
          type: "resolve_incident",
          incident_id: selectedIncident.incident_id
        }));
      } else {
        // Send resolve event over HTTP POST
        const urls = getBackendUrls();
        const endpoint = urls.http.replace(/\/override$/, `/api/emergency/resolve/${selectedIncident.incident_id}`);
        await fetch(endpoint, { method: "POST" });
      }

      // Update local incidents list immediately
      setIncidents(prev => prev.map(inc => {
        if (inc.incident_id === selectedIncident.incident_id) {
          return { ...inc, status: "resolved" };
        }
        return inc;
      }));

      showToast(`Incident ${selectedIncident.incident_id} successfully closed and clean conclusion report archived.`);
      setClosureModalOpen(false);
      setSelectedIncident(null); // deselect
    } catch (e) {
      console.error("Failed to close incident:", e);
      showToast("Error occurred while trying to archive conclusion note.");
    } finally {
      setResolvingIncident(false);
    }
  };

  const generateFollowupNote = async () => {
    if (!selectedIncident) return;
    setGeneratingFollowup(true);
    setFollowupNoteText("Contacting AI dispatcher to compile scene parameters and generate follow-up handoff note...");
    setFollowupModalOpen(true);

    try {
      const urls = getBackendUrls();
      const endpoint = urls.http.replace(/\/override$/, "/api/emergency/followup");
      const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          incident: selectedIncident,
          user_inputs: {
            progress: followupProgress,
            next_actions: followupNextActions,
            scheduled_date: followupDate,
            remarks: followupRemarks
          }
        })
      });
      const data = await res.json();
      if (data.success && data.template) {
        setFollowupNoteText(data.template);
      } else {
        setFollowupNoteText(`=== SHIFT HANDOFF & FOLLOW-UP NOTE ===
Incident ID: ${selectedIncident.incident_id}
Date/Time: ${new Date().toLocaleString()}
Current State: ${followupProgress} - Handoff Scheduled for ${followupDate}

Summary of Completed Actions:
Responding units completed initial suppression and setup perimeter at coordinates. Active fires suppressed.

Pending Issues & Open Risks:
- Smoldering embers require monitoring.

Scheduled Tasks for Tomorrow (${followupDate}):
1. Re-inspect site for hotspot reactivation.
2. ${followupNextActions}

Command Remarks:
${followupRemarks}`);
      }
    } catch (e) {
      console.error("Failed to generate follow-up note:", e);
      setFollowupNoteText(`=== SHIFT HANDOFF & FOLLOW-UP NOTE ===
Incident ID: ${selectedIncident.incident_id}
Date/Time: ${new Date().toLocaleString()}
Current State: ${followupProgress} - Handoff Scheduled for ${followupDate}

Summary of Completed Actions:
Responding units completed initial suppression and setup perimeter at coordinates. Active fires suppressed.

Pending Issues & Open Risks:
- Smoldering embers require monitoring.

Scheduled Tasks for Tomorrow (${followupDate}):
1. Re-inspect site for hotspot reactivation.
2. ${followupNextActions}

Command Remarks:
${followupRemarks}`);
    } finally {
      setGeneratingFollowup(false);
    }
  };

  const submitIncidentFollowup = async () => {
    if (!selectedIncident) return;
    setSavingFollowup(true);

    try {
      if (simRunning && socket.current && socket.current.readyState === WebSocket.OPEN) {
        // Send followup event over websocket
        socket.current.send(JSON.stringify({
          type: "followup_incident",
          incident_id: selectedIncident.incident_id
        }));
      } else {
        // Send followup event over HTTP POST
        const urls = getBackendUrls();
        const endpoint = urls.http.replace(/\/override$/, `/api/emergency/mark_followup/${selectedIncident.incident_id}`);
        await fetch(endpoint, { method: "POST" });
      }

      // Update local incidents list status immediately
      setIncidents(prev => prev.map(inc => {
        if (inc.incident_id === selectedIncident.incident_id) {
          return { ...inc, status: "followup" };
        }
        return inc;
      }));

      showToast(`Handoff logged. Incident ${selectedIncident.incident_id} flagged for shift follow-up on ${followupDate}.`);
      setFollowupModalOpen(false);
      setSelectedIncident(null); // deselect
    } catch (e) {
      console.error("Failed to log follow-up:", e);
      showToast("Error occurred while saving shift handoff.");
    } finally {
      setSavingFollowup(false);
    }
  };

  const generateDeptHandoffNote = async () => {
    if (!selectedIncident) return;
    setGeneratingDeptHandoff(true);
    setHandoffDeptNoteText("Contacting AI dispatcher to compile scene metrics and generate department handoff report...");
    setHandoffDeptModalOpen(true);

    try {
      const urls = getBackendUrls();
      const endpoint = urls.http.replace(/\/override$/, "/api/emergency/depthandoff");
      const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          incident: selectedIncident,
          user_inputs: {
            target_dept: handoffTargetDept,
            reason: handoffReason,
            remarks: handoffRemarks
          }
        })
      });
      const data = await res.json();
      if (data.success && data.template) {
        setHandoffDeptNoteText(data.template);
      } else {
        setHandoffDeptNoteText(`=== TNFRS INTER-DEPARTMENTAL SCENE HANDOFF ===
Incident ID: ${selectedIncident.incident_id}
Lead Fire Suppression Crew: TNFRS Chennai
Receiving Agency: ${handoffTargetDept}
Transfer Date & Time: ${new Date().toLocaleString()}

Completed Fire Containment Status:
Fire has been successfully contained and fully knocked down. Overhaul and hotspot cooling have been executed by TNFRS Crews.

Handoff Reason & Required Secondary Operations:
${handoffReason}

Authorized Crew Sign-off:
${handoffRemarks}`);
      }
    } catch (e) {
      console.error("Failed to generate department handoff:", e);
      setHandoffDeptNoteText(`=== TNFRS INTER-DEPARTMENTAL SCENE HANDOFF ===
Incident ID: ${selectedIncident.incident_id}
Lead Fire Suppression Crew: TNFRS Chennai
Receiving Agency: ${handoffTargetDept}
Transfer Date & Time: ${new Date().toLocaleString()}

Completed Fire Containment Status:
Fire has been successfully contained and fully knocked down. Overhaul and hotspot cooling have been executed by TNFRS Crews.

Handoff Reason & Required Secondary Operations:
${handoffReason}

Authorized Crew Sign-off:
${handoffRemarks}`);
    } finally {
      setGeneratingDeptHandoff(false);
    }
  };

  const submitIncidentDeptHandoff = async () => {
    if (!selectedIncident) return;
    setSavingDeptHandoff(true);

    try {
      if (simRunning && socket.current && socket.current.readyState === WebSocket.OPEN) {
        // Send followup event over websocket
        socket.current.send(JSON.stringify({
          type: "handed_over_incident",
          incident_id: selectedIncident.incident_id
        }));
      } else {
        // Send followup event over HTTP POST
        const urls = getBackendUrls();
        const endpoint = urls.http.replace(/\/override$/, `/api/emergency/mark_handed_over/${selectedIncident.incident_id}`);
        await fetch(endpoint, { method: "POST" });
      }

      // Update local incidents list status immediately
      setIncidents(prev => prev.map(inc => {
        if (inc.incident_id === selectedIncident.incident_id) {
          return { ...inc, status: "handed_over" };
        }
        return inc;
      }));

      showToast(`Handoff complete. Incident ${selectedIncident.incident_id} control transferred to ${handoffTargetDept}.`);
      setHandoffDeptModalOpen(false);
      setSelectedIncident(null); // deselect
    } catch (e) {
      console.error("Failed to submit department handoff:", e);
      showToast("Error occurred while saving inter-departmental handoff.");
    } finally {
      setSavingDeptHandoff(false);
    }
  };

  const formatClock = (seconds) => {
    const hrs = Math.floor(seconds / 3600);
    const mins = Math.floor((seconds % 3600) / 60);
    return `${hrs.toString().padStart(2, "0")}:${mins.toString().padStart(2, "0")} hrs`;
  };

  useEffect(() => {
    const fetchHandoffHistory = async () => {
      try {
        const urls = getBackendUrls();
        const historyUrl = urls.http.replace(/\/override$/, "/api/handoff/history");
        const res = await fetch(historyUrl);
        const data = await res.json();
        if (Array.isArray(data)) {
          // Show latest handoffs first
          const sorted = [...data].reverse();
          setHandoffs(sorted);
          setSelectedHandoff(prev => prev || sorted[0] || null);
        }
      } catch (e) {
        console.error("Failed to fetch handoff history:", e);
      }
    };

    if (activeSidebarTab === "handoff") {
      fetchHandoffHistory();
    }
  }, [activeSidebarTab]);

  // Metrics Calculations
  const activeIncidentCount = incidents.filter(i => i.status !== "resolved").length;
  const availableUnitsCount = units.filter(u => u.available).length;
  const totalUnitsCount = units.length;
  const utilizationPct = totalUnitsCount > 0 ? Math.round(((totalUnitsCount - availableUnitsCount) / totalUnitsCount) * 100) : 0;

  return (
    <div className="flex h-screen bg-[#f3f6f9] text-slate-800 font-sans overflow-hidden antialiased">

      {/* 1. NAV BAR SIDEBAR - Elegant Dribbble Navy style (leftmost) */}
      <nav className="w-[84px] bg-[#0c1328] flex flex-col items-center justify-between py-6 shrink-0 z-20 shadow-lg">

        {/* Brand Logo */}
        <div className="flex flex-col items-center gap-1">
          <div className="w-11 h-11 rounded-xl bg-blue-600 flex items-center justify-center text-white shadow-md shadow-blue-900/30">
            <Flame className="w-6 h-6 animate-pulse" />
          </div>
          <span className="text-[9px] font-black tracking-wider text-blue-400 font-mono mt-1">DMIND</span>
        </div>

        {/* Navigation Items */}
        <div className="flex flex-col gap-4 w-full px-2">
          <button
            onClick={() => setActiveSidebarTab("map")}
            title="Live Operations Map"
            className={`w-full py-3.5 rounded-xl flex flex-col items-center justify-center gap-1.5 transition-all cursor-pointer ${activeSidebarTab === "map"
                ? "bg-slate-800 text-white"
                : "text-slate-400 hover:text-slate-200"
              }`}
          >
            <MapIcon className="w-5 h-5" />
            <span className="text-[8px] font-bold uppercase tracking-wide scale-90">Live Map</span>
          </button>

          <button
            onClick={() => setActiveSidebarTab("fleet")}
            title="Appliance Fleet Management"
            className={`w-full py-3.5 rounded-xl flex flex-col items-center justify-center gap-1.5 transition-all cursor-pointer ${activeSidebarTab === "fleet"
                ? "bg-slate-800 text-white"
                : "text-slate-400 hover:text-slate-200"
              }`}
          >
            <Truck className="w-5 h-5" />
            <span className="text-[8px] font-bold uppercase tracking-wide scale-90">Fleet</span>
          </button>

          <button
            onClick={() => setActiveSidebarTab("settings")}
            title="System Settings"
            className={`w-full py-3.5 rounded-xl flex flex-col items-center justify-center gap-1.5 transition-all cursor-pointer ${activeSidebarTab === "settings"
                ? "bg-slate-800 text-white"
                : "text-slate-400 hover:text-slate-200"
              }`}
          >
            <Settings className="w-5 h-5" />
            <span className="text-[8px] font-bold uppercase tracking-wide scale-90">Config</span>
          </button>

          <button
            onClick={() => setActiveSidebarTab("handoff")}
            title="AI Handoff System"
            className={`w-full py-3.5 rounded-xl flex flex-col items-center justify-center gap-1.5 transition-all cursor-pointer ${activeSidebarTab === "handoff"
                ? "bg-slate-800 text-white"
                : "text-slate-400 hover:text-slate-200"
              }`}
          >
            <ClipboardList className="w-5 h-5" />
            <span className="text-[8px] font-bold uppercase tracking-wide scale-90">Handoff</span>
          </button>

          {/* ── GGDO Strategic Planning tab (added) ── */}
          <button
            onClick={() => setActiveSidebarTab("strategic")}
            title="Strategic Station Planning"
            className={`w-full py-3.5 rounded-xl flex flex-col items-center justify-center gap-1.5 transition-all cursor-pointer ${activeSidebarTab === "strategic"
                ? "bg-violet-700 text-white"
                : "text-slate-400 hover:text-slate-200"
              }`}
          >
            <Building2 className="w-5 h-5" />
            <span className="text-[8px] font-bold uppercase tracking-wide scale-90">Strategic</span>
          </button>
          {/* ─────────────────────────────────────────── */}
        </div>

        {/* User Identity bottom widget */}
        <div className="flex flex-col items-center gap-2">
          <div className="w-10 h-10 rounded-full border border-slate-700 bg-slate-800 flex items-center justify-center text-slate-300 font-bold font-mono">
            VR
          </div>
          <span className="text-[8px] text-slate-500 font-bold tracking-tight">ACTIVE</span>
        </div>
      </nav>

      {/* 2. SUB-SIDEBAR: Route Details Timeline & Active List (Screenshot 1 Layout) */}
      <aside className="w-[340px] bg-white border-r border-slate-200 flex flex-col shrink-0 z-10 shadow-sm">

        {/* Sub-Header area */}
        <div className="p-5 border-b border-slate-100 flex flex-col gap-3">
          <div className="flex items-center justify-between">
            <span className="text-[10px] uppercase font-extrabold tracking-wider text-slate-400 font-mono">Dispatcher Node</span>
            <span className="text-[10px] bg-blue-50 text-blue-600 px-2 py-0.5 rounded-full font-bold font-mono">TNFRS Chennai</span>
          </div>
          <h2 className="text-lg font-black text-slate-900 tracking-tight flex items-center gap-2">
            {activeSidebarTab === "map" && "Operations Console"}
            {activeSidebarTab === "fleet" && "Fleet Logistics"}
            {activeSidebarTab === "settings" && "System Configuration"}
            {activeSidebarTab === "handoff" && "Handoff History"}
            {activeSidebarTab === "strategic" && "Strategic Planning"}
          </h2>
        </div>

        {/* Timeline vs Sub-Sidebar Content */}
        {selectedIncident ? (

          /* ROUTE TIMELINE VIEW - Exact Screenshot 1 Dribbble Style */
          <div className="flex-1 flex flex-col overflow-hidden">

            {/* Header info */}
            <div className="p-5 border-b border-slate-100 bg-slate-50/50 flex flex-col gap-2">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-bold text-slate-400 uppercase font-mono">Route ID {selectedIncident.incident_id}</span>
                <span className="text-[9px] bg-emerald-100 text-emerald-800 px-1.5 py-0.5 rounded font-bold uppercase tracking-wide font-mono">LIVE</span>
              </div>
              <div className="flex justify-between items-start">
                <div>
                  <h3 className="font-extrabold text-sm text-slate-900">{selectedIncident.type}</h3>
                  <p className="text-[10px] text-slate-500 flex items-center gap-1 mt-0.5">
                    <User className="w-3.5 h-3.5 text-slate-400" />
                    Operator: {dispatcherName}
                  </p>
                </div>
                <button
                  onClick={() => setSelectedIncident(null)}
                  className="text-[10px] text-slate-500 hover:text-slate-800 border border-slate-250 bg-white hover:bg-slate-50 px-2 py-1 rounded font-bold transition-all cursor-pointer shadow-sm"
                >
                  Back to List
                </button>
              </div>
            </div>

            {/* Vertical Route Milestones Timeline */}
            <div className="flex-1 overflow-y-auto p-6 flex flex-col">
              <span className="text-[9px] font-bold uppercase tracking-wider text-slate-400 font-mono mb-4 block">Route Schedule Milestones</span>

              {/* TIMELINE LIST */}
              <div className="flex flex-col relative pl-6 border-l-2 border-slate-200 gap-6 font-mono text-left">

                {/* Milestone 1: Call Intake */}
                <div className="relative">
                  <span className="absolute -left-[31px] top-0.5 w-4.5 h-4.5 rounded-full bg-emerald-500 border border-white flex items-center justify-center text-white shadow shadow-emerald-400/20">
                    <CheckCircle2 className="w-3 h-3" />
                  </span>
                  <div>
                    <span className="text-[10px] bg-emerald-50 text-emerald-700 font-bold px-1.5 py-0.5 rounded uppercase font-mono">COMPLETED</span>
                    <h4 className="text-xs font-bold text-slate-900 mt-1">Emergency Call Handling</h4>
                    <p className="text-[10px] text-slate-400 mt-0.5">Duration: ~75 seconds (Intake & Classification)</p>
                  </div>
                </div>

                {/* Milestone 2: Turnout */}
                <div className="relative">
                  <span className="absolute -left-[31px] top-0.5 w-4.5 h-4.5 rounded-full bg-emerald-500 border border-white flex items-center justify-center text-white shadow shadow-emerald-400/20">
                    <CheckCircle2 className="w-3 h-3" />
                  </span>
                  <div>
                    <span className="text-[10px] bg-emerald-50 text-emerald-700 font-bold px-1.5 py-0.5 rounded uppercase font-mono">COMPLETED</span>
                    <h4 className="text-xs font-bold text-slate-900 mt-1">Appliance Crew Turnout</h4>
                    <p className="text-[10px] text-slate-400 mt-0.5">Mobilized appliances from Station in ~120 seconds</p>
                  </div>
                </div>

                {/* Milestone 3: Travel (En Route) */}
                <div className="relative">
                  <span className="absolute -left-[31px] top-0.5 w-4.5 h-4.5 rounded-full bg-blue-500 border border-white flex items-center justify-center text-white shadow shadow-blue-400/20">
                    <Activity className="w-3 h-3 animate-spin" />
                  </span>
                  <div>
                    <span className="text-[10px] bg-blue-50 text-blue-700 font-bold px-1.5 py-0.5 rounded uppercase font-mono">EN ROUTE</span>
                    <h4 className="text-xs font-bold text-slate-900 mt-1">Vehicle Transit</h4>
                    <p className="text-[10px] text-slate-500 mt-0.5">Distance: {selectedIncident.distance_km || 4.2} km</p>
                    <p className="text-[10px] text-blue-600 font-bold mt-1">
                      Est. Arrival: {selectedIncident.predicted_rt ? `${selectedIncident.predicted_rt}m` : "Calculating..."}
                      {selectedIncident.ci_lower && ` (${selectedIncident.ci_lower} - ${selectedIncident.ci_upper}m range)`}
                    </p>
                  </div>
                </div>

                {/* Milestone 4: Operations & Resolution */}
                <div className="relative">
                  <span className="absolute -left-[31px] top-0.5 w-4.5 h-4.5 rounded-full bg-slate-200 border border-white flex items-center justify-center text-slate-400">
                    <Calendar className="w-3 h-3" />
                  </span>
                  <div>
                    <span className="text-[10px] bg-slate-100 text-slate-500 font-bold px-1.5 py-0.5 rounded uppercase font-mono">SCHEDULED</span>
                    <h4 className="text-xs font-bold text-slate-500 mt-1">Incident Scene Operation</h4>
                    <p className="text-[10px] text-slate-400 mt-0.5">Awaiting unit arrival at location</p>
                  </div>
                </div>

              </div>

              {/* Emergency Service Handoff section */}
              <div className="mt-8 border-t border-slate-100 pt-6">
                <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 font-mono mb-3 block text-left">Emergency Support Channels</span>
                <div className="flex flex-col gap-2">
                  {[
                    { id: "POLICE", label: "Contact POLICE", icon: <Shield className="w-3.5 h-3.5" />, color: "bg-blue-50 border border-blue-100 hover:bg-blue-100 text-blue-700 font-bold" },
                    { id: "MEDICAL TEAM", label: "Contact MEDICAL TEAM", icon: <HeartPulse className="w-3.5 h-3.5" />, color: "bg-rose-50 border border-rose-100 hover:bg-rose-100 text-rose-700 font-bold" },
                    { id: "HAZMAT", label: "Contact HAZMAT", icon: <AlertOctagon className="w-3.5 h-3.5" />, color: "bg-amber-50 border border-amber-100 hover:bg-amber-100 text-amber-700 font-bold" },
                    { id: "FIRE SUPPORT", label: "Contact FIRE SUPPORT", icon: <Flame className="w-3.5 h-3.5" />, color: "bg-slate-900 border border-slate-800 hover:bg-slate-800 text-white font-bold" },
                  ].map(s => {
                    const isContacted = contactedServices[selectedIncident.incident_id]?.[s.id];
                    return (
                      <button
                        key={s.id}
                        onClick={() => openHandoffModal(s.id)}
                        className={`w-full py-2.5 px-3 rounded-xl flex items-center justify-between transition-all cursor-pointer font-mono text-[9px] uppercase tracking-wide shadow-sm hover:scale-[1.02] active:scale-[0.98] ${
                          isContacted
                            ? "bg-emerald-50 border border-emerald-250 text-emerald-700"
                            : s.color
                        }`}
                      >
                        <div className="flex items-center gap-2">
                          {s.icon}
                          <span>{s.label}</span>
                        </div>
                        {isContacted ? (
                          <span className="bg-emerald-100 text-emerald-800 text-[8px] px-2 py-0.5 rounded font-black animate-pulse">SENT</span>
                        ) : (
                          <span className="text-[7px] opacity-60">DISPATCH →</span>
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Incident Closure & Shift Handoff Form */}
              <div className="mt-8 border-t border-slate-100 pt-6 flex flex-col gap-4 animate-fade-in">
                <div className="flex items-center gap-2 text-amber-600 bg-amber-50 border border-amber-100 p-3 rounded-xl">
                  <AlertTriangle className="w-5 h-5 shrink-0 text-amber-500 animate-bounce" />
                  <div className="text-left leading-normal">
                    <h4 className="font-extrabold text-[10px] uppercase font-mono tracking-wider">Closure & Handoff Panel</h4>
                    <p className="text-[8px] text-amber-700 font-sans mt-0.5">Please finalize operations or log a shift handoff report for tomorrow's crew.</p>
                  </div>
                </div>

                {/* Form Tabs */}
                {/* Form Tabs */}
                <div className="grid grid-cols-3 gap-1 p-1 bg-slate-100 rounded-xl font-mono text-[7.5px]">
                  <button
                    onClick={() => setClosureTab("final")}
                    className={`py-1.5 rounded-lg font-bold transition-all cursor-pointer ${
                      closureTab === "final" ? "bg-white text-slate-800 shadow-sm" : "text-slate-500 hover:text-slate-800"
                    }`}
                  >
                    CLOSURE
                  </button>
                  <button
                    onClick={() => setClosureTab("depthandoff")}
                    className={`py-1.5 rounded-lg font-bold transition-all cursor-pointer ${
                      closureTab === "depthandoff" ? "bg-blue-600 text-white shadow-sm" : "text-slate-500 hover:text-slate-800"
                    }`}
                  >
                    DEPT HANDOFF
                  </button>
                  <button
                    onClick={() => setClosureTab("followup")}
                    className={`py-1.5 rounded-lg font-bold transition-all cursor-pointer ${
                      closureTab === "followup" ? "bg-amber-500 text-white shadow-sm" : "text-slate-500 hover:text-slate-800"
                    }`}
                  >
                    UNRESOLVED
                  </button>
                </div>

                <div className="flex flex-col gap-3 bg-slate-50/70 border border-slate-100 rounded-2xl p-4 text-left font-mono text-[9px]">
                  
                  {closureTab === "final" ? (
                    <>
                      <span className="text-[8px] font-black uppercase text-slate-400 border-b border-slate-200 pb-1 mb-1 block">Scene Closure Metrics</span>
                      
                      {/* Water Used */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[7.5px] uppercase font-bold text-slate-500">Water/Foam Used (Liters)</label>
                        <input
                          type="number"
                          value={closureWaterUsed}
                          onChange={e => setClosureWaterUsed(e.target.value)}
                          className="bg-white border border-slate-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:border-slate-400"
                          placeholder="e.g. 5000"
                        />
                      </div>

                      {/* Confirmed Casualties */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[7.5px] uppercase font-bold text-slate-500">Confirmed Casualties</label>
                        <input
                          type="number"
                          value={closureCasualties}
                          onChange={e => setClosureCasualties(e.target.value)}
                          className="bg-white border border-slate-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:border-slate-400"
                          placeholder="0"
                        />
                      </div>

                      {/* Estimated Damage */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[7.5px] uppercase font-bold text-slate-500">Estimated Property Damage (INR)</label>
                        <input
                          type="text"
                          value={closureDamage}
                          onChange={e => setClosureDamage(e.target.value)}
                          className="bg-white border border-slate-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:border-slate-400"
                          placeholder="e.g. 5,00,000"
                        />
                      </div>

                      {/* Identified Cause */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[7.5px] uppercase font-bold text-slate-500">Identified Fire Cause</label>
                        <select
                          value={closureCause}
                          onChange={e => setClosureCause(e.target.value)}
                          className="bg-white border border-slate-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:border-slate-400 cursor-pointer"
                        >
                          <option value="Under Investigation">Under Investigation</option>
                          <option value="Electrical Short Circuit">Electrical Short Circuit</option>
                          <option value="Commercial Gas Leak">Commercial Gas Leak</option>
                          <option value="Accidental Arson / Ignition">Accidental Arson / Ignition</option>
                          <option value="Domestic Cooking Spark">Domestic Cooking Spark</option>
                        </select>
                      </div>

                      {/* Crew Remarks */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[7.5px] uppercase font-bold text-slate-500">Command Officer Remarks</label>
                        <textarea
                          value={closureRemarks}
                          onChange={e => setClosureRemarks(e.target.value)}
                          rows={3}
                          className="bg-white border border-slate-200 rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:border-slate-400 font-sans resize-none leading-relaxed"
                          placeholder="Remarks..."
                        />
                      </div>

                      {/* Submit Button */}
                      <button
                        onClick={generateClosureNote}
                        disabled={generatingClosure}
                        className="w-full mt-2 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-600 disabled:bg-amber-300 text-white font-bold text-[10px] font-mono uppercase tracking-wider transition-colors flex items-center justify-center gap-1.5 cursor-pointer shadow-sm hover:scale-[1.02] active:scale-[0.98]"
                      >
                        {generatingClosure ? (
                          <>
                            <Activity className="w-3.5 h-3.5 animate-spin" />
                            Generating AI Report...
                          </>
                        ) : (
                          <>
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            Generate Closure Note
                          </>
                        )}
                      </button>
                    </>
                  ) : closureTab === "depthandoff" ? (
                    <>
                      <span className="text-[8px] font-black uppercase text-blue-600 border-b border-blue-200 pb-1 mb-1 block">Inter-Departmental Handoff</span>
                      
                      {/* Hand Over To */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[7.5px] uppercase font-bold text-slate-500">Hand Scene Over To</label>
                        <select
                          value={handoffTargetDept}
                          onChange={e => setHandoffTargetDept(e.target.value)}
                          className="bg-white border border-slate-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:border-blue-400 cursor-pointer font-bold text-slate-700"
                        >
                          <option value="POLICE">Police Dept (Security & Traffic Control)</option>
                          <option value="MEDICAL TEAM">Medical Team (Evacuation & Casualty Care)</option>
                          <option value="HAZMAT">Hazmat Command (Decontamination & Toxicity)</option>
                          <option value="CIVIL AUTHORITIES">Civil Authorities (Rehabilitation / Utilities)</option>
                        </select>
                      </div>

                      {/* Handoff Reason / Tasks */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[7.5px] uppercase font-bold text-slate-500">Secondary Work / Tasks Required</label>
                        <textarea
                          value={handoffReason}
                          onChange={e => setHandoffReason(e.target.value)}
                          rows={3}
                          className="bg-white border border-slate-200 rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:border-blue-400 font-sans resize-none leading-relaxed"
                          placeholder="List of safety tasks receiving department must take..."
                        />
                      </div>

                      {/* Handoff Officer Remarks */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[7.5px] uppercase font-bold text-slate-500">Officer Transfer Remarks</label>
                        <textarea
                          value={handoffRemarks}
                          onChange={e => setHandoffRemarks(e.target.value)}
                          rows={2}
                          className="bg-white border border-slate-200 rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:border-blue-400 font-sans resize-none leading-relaxed"
                          placeholder="Handoff details..."
                        />
                      </div>

                      {/* Generate Handoff Button */}
                      <button
                        onClick={generateDeptHandoffNote}
                        disabled={generatingDeptHandoff}
                        className="w-full mt-2 py-2.5 rounded-xl bg-blue-500 hover:bg-blue-600 disabled:bg-blue-300 text-white font-bold text-[10px] font-mono uppercase tracking-wider transition-colors flex items-center justify-center gap-1.5 cursor-pointer shadow-sm hover:scale-[1.02] active:scale-[0.98]"
                      >
                        {generatingDeptHandoff ? (
                          <>
                            <Activity className="w-3.5 h-3.5 animate-spin" />
                            Generating Dept Handoff...
                          </>
                        ) : (
                          <>
                            <Shield className="w-3.5 h-3.5" />
                            Generate Handoff Note
                          </>
                        )}
                      </button>
                    </>
                  ) : (
                    <>
                      <span className="text-[8px] font-black uppercase text-amber-600 border-b border-amber-200 pb-1 mb-1 block">Unresolved Follow-Up</span>
                      
                      {/* Current Progress State */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[7.5px] uppercase font-bold text-slate-500">Current Progress State</label>
                        <select
                          value={followupProgress}
                          onChange={e => setFollowupProgress(e.target.value)}
                          className="bg-white border border-slate-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:border-amber-400 cursor-pointer font-bold text-slate-700"
                        >
                          <option value="Under Containment">Under Containment</option>
                          <option value="Smoldering / Hotspots Active">Smoldering / Hotspots Active</option>
                          <option value="Perimeter Security Established">Perimeter Security Established</option>
                          <option value="Investigation Pending">Investigation Pending</option>
                        </select>
                      </div>

                      {/* Scheduled Date */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[7.5px] uppercase font-bold text-slate-500">Scheduled Follow-up Date</label>
                        <input
                          type="date"
                          value={followupDate}
                          onChange={e => setFollowupDate(e.target.value)}
                          className="bg-white border border-slate-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:border-amber-400"
                        />
                      </div>

                      {/* Next actions required */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[7.5px] uppercase font-bold text-slate-500">Handoff Tasks / Tomorrow Actions</label>
                        <textarea
                          value={followupNextActions}
                          onChange={e => setFollowupNextActions(e.target.value)}
                          rows={2}
                          className="bg-white border border-slate-200 rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:border-amber-400 font-sans resize-none leading-relaxed"
                          placeholder="What needs to be done tomorrow..."
                        />
                      </div>

                      {/* Handoff remarks */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[7.5px] uppercase font-bold text-slate-500">Handoff Officer Notes</label>
                        <textarea
                          value={followupRemarks}
                          onChange={e => setFollowupRemarks(e.target.value)}
                          rows={2}
                          className="bg-white border border-slate-200 rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:border-amber-400 font-sans resize-none leading-relaxed"
                          placeholder="Current crew observations..."
                        />
                      </div>

                      {/* Generate Handoff Button */}
                      <button
                        onClick={generateFollowupNote}
                        disabled={generatingFollowup}
                        className="w-full mt-2 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-600 disabled:bg-amber-300 text-white font-bold text-[10px] font-mono uppercase tracking-wider transition-colors flex items-center justify-center gap-1.5 cursor-pointer shadow-sm hover:scale-[1.02] active:scale-[0.98]"
                      >
                        {generatingFollowup ? (
                          <>
                            <Activity className="w-3.5 h-3.5 animate-spin" />
                            Compiling AI Handoff...
                          </>
                        ) : (
                          <>
                            <Calendar className="w-3.5 h-3.5" />
                            Generate Handoff Note
                          </>
                        )}
                      </button>
                    </>
                  )}

                </div>
              </div>

            </div>

          </div>

        ) : (
          <>
            {/* Tab Content: MAP (Active Incidents List) */}
            {activeSidebarTab === "map" && (
              <div className="flex-1 flex flex-col overflow-hidden">

                {/* Simple stats banner */}
                <div className="px-5 py-3 border-b border-slate-100 bg-slate-50/50 flex justify-between items-center text-xs font-mono">
                  <span className="text-slate-500 uppercase text-[9px] font-bold">Monitor Feed</span>
                  <span className="text-slate-800 font-bold">{activeIncidentCount} Active</span>
                </div>

                <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-3">
                  {incidents.length === 0 ? (
                    <div className="text-center py-16 text-xs text-slate-400 flex flex-col items-center gap-3">
                      <div className="w-12 h-12 rounded-full border border-slate-200 bg-slate-50 flex items-center justify-center text-slate-400">
                        <Activity className="w-5 h-5 text-slate-400" />
                      </div>
                      <p className="font-mono uppercase text-[9px] font-bold tracking-wider text-slate-500">NO REPORTED INCIDENTS</p>
                    </div>
                  ) : (
                    incidents.map(inc => {
                      let badgeColor = "bg-slate-100 text-slate-600";
                      let borderLeft = "border-l-4 border-slate-400";

                      if (inc.severity === 4) {
                        badgeColor = "bg-rose-50 text-rose-600 border border-rose-100";
                        borderLeft = "border-l-4 border-rose-500";
                      } else if (inc.severity === 3) {
                        badgeColor = "bg-amber-50 text-amber-700 border border-amber-100";
                        borderLeft = "border-l-4 border-amber-500";
                      } else if (inc.severity === 2) {
                        badgeColor = "bg-blue-50 text-blue-600 border border-blue-100";
                        borderLeft = "border-l-4 border-blue-500";
                      }

                      return (
                        <div
                          key={inc.incident_id}
                          onClick={() => setSelectedIncident(inc)}
                          className={`p-4 rounded-xl border text-left cursor-pointer transition-all duration-150 flex flex-col gap-2.5 ${borderLeft} ${selectedIncident?.incident_id === inc.incident_id
                              ? "border-slate-400 bg-slate-50"
                              : "border-slate-200 bg-white hover:bg-slate-50"
                            }`}
                        >
                          <div className="flex justify-between items-start">
                            <span className="text-xs font-extrabold text-slate-900 tracking-tight">{inc.type}</span>
                            <span className={`text-[8px] font-black uppercase px-2 py-0.5 rounded font-mono ${badgeColor}`}>
                              SEV {inc.severity}
                            </span>
                          </div>

                          <div className="flex items-center justify-between text-[9px] text-slate-400 font-mono">
                            <span>ID: {inc.incident_id}</span>
                            <span className={`capitalize font-bold flex items-center gap-1 ${
                                 inc.status === "followup" ? "text-violet-600 animate-pulse" :
                                 inc.status === "handed_over" ? "text-indigo-600 font-black animate-pulse" :
                                 inc.status === "escalated" ? "text-amber-600" :
                                 inc.status === "dispatched" ? "text-emerald-600" : "text-sky-600"
                              }`}>
                               <span className={`w-1.5 h-1.5 rounded-full inline-block ${
                                   inc.status === "followup" ? "bg-violet-500" :
                                   inc.status === "handed_over" ? "bg-indigo-500" :
                                   inc.status === "escalated" ? "bg-amber-500" :
                                   inc.status === "dispatched" ? "bg-emerald-500" : "bg-sky-500"
                                 }`}></span>
                              {inc.status === "followup" ? "Follow-Up Scheduled" : 
                               inc.status === "handed_over" ? "Dept Handed Over" : 
                               inc.status}
                            </span>
                          </div>
                        </div>
                      );
                    })
                  )}
                </div>
              </div>
            )}

            {/* Tab Content: FLEET (Appliance Status Monitor) */}
            {activeSidebarTab === "fleet" && (
              <div className="flex-1 flex flex-col overflow-hidden">
                <div className="px-5 py-3 border-b border-slate-100 bg-slate-50 flex justify-between items-center text-xs font-mono">
                  <span className="text-slate-500 uppercase text-[9px] font-bold">Active Fleet</span>
                  <span className="text-emerald-600 font-bold">{availableUnitsCount} / {totalUnitsCount || 20} Ready</span>
                </div>

                <div className="flex items-center gap-2 px-5 py-2.5 border-b border-slate-100 bg-slate-50/50">
                  <label className="flex items-center gap-2 text-[10px] text-slate-500 font-mono cursor-pointer select-none">
                    <input
                      type="checkbox"
                      checked={filterAvailableOnly}
                      onChange={e => setFilterAvailableOnly(e.target.checked)}
                      className="accent-slate-950 w-3.5 h-3.5 border-slate-300 rounded cursor-pointer"
                    />
                    <span>Show Available Units Only</span>
                  </label>
                </div>

                <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-2.5">
                  {units.length === 0 ? (
                    <div className="text-center py-16 text-xs text-slate-400 flex flex-col items-center gap-2">
                      <Truck className="w-5 h-5 text-slate-350" />
                      <p className="font-mono uppercase text-[9px] font-bold tracking-wider text-slate-500">NO FLEET DATA RECEIVED</p>
                    </div>
                  ) : (
                    units
                      .filter(u => !filterAvailableOnly || u.available)
                      .map(u => (
                        <div
                          key={u.unit_id}
                          className="p-3 bg-white border border-slate-200 rounded-xl flex items-center justify-between hover:bg-slate-50/60 shadow-sm transition-colors"
                        >
                          <div className="flex items-center gap-3">
                            <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-[10px] font-mono font-bold border ${u.available
                                ? "bg-slate-900 border-slate-800 text-white shadow-sm"
                                : "bg-slate-100 border-slate-200 text-slate-400"
                              }`}>
                              {u.unit_id.replace("APP", "")}
                            </div>
                            <div className="text-left">
                              <p className="text-xs font-bold text-slate-900">{u.appliance_type}</p>
                              <p className="text-[8px] text-slate-400 font-mono uppercase">{u.station_id} STATION</p>
                            </div>
                          </div>

                          <div className="text-right">
                            <span className={`text-[8px] font-bold font-mono px-2 py-0.5 rounded-full border ${u.available
                                ? "bg-emerald-50 text-emerald-700 border-emerald-100"
                                : "bg-slate-50 text-slate-400 border-slate-200"
                              }`}>
                              {u.available ? "READY" : `BUSY (${u.eta_return}m)`}
                            </span>
                          </div>
                        </div>
                      ))
                  )}
                </div>
              </div>
            )}

            {/* Tab Content: CONFIG (System Configuration) */}

            {/* ── GGDO Strategic Planning Panel (added — new tab only) ── */}
            {activeSidebarTab === "strategic" && (
              <div className="flex-1 flex flex-col overflow-hidden">

                {/* Sub-tab nav */}
                <div className="flex border-b border-slate-100 bg-slate-50/60 text-[8px] font-mono font-bold uppercase">
                  {[
                    { id: "overview", label: "Overview", icon: <BarChart3 className="w-3 h-3" /> },
                    { id: "districts", label: "Districts", icon: <MapPin className="w-3 h-3" /> },
                    { id: "stations", label: "Stations", icon: <Building2 className="w-3 h-3" /> },
                    { id: "gaps", label: "Gaps", icon: <Target className="w-3 h-3" /> },
                    { id: "log", label: "Log", icon: <GitBranch className="w-3 h-3" /> },
                  ].map(t => (
                    <button
                      key={t.id}
                      onClick={() => setStrategicTab(t.id)}
                      className={`flex-1 py-2 flex flex-col items-center gap-0.5 transition-colors cursor-pointer ${strategicTab === t.id
                          ? "text-violet-700 border-b-2 border-violet-600 bg-white"
                          : "text-slate-400 hover:text-slate-600"
                        }`}
                    >
                      {t.icon}
                      <span>{t.label}</span>
                    </button>
                  ))}
                </div>

                {/* Run button + layer toggles */}
                <div className="p-4 border-b border-slate-100 flex flex-col gap-3">
                  <button
                    onClick={runStrategicOptimization}
                    disabled={strategicRunning}
                    className="w-full py-2.5 rounded-xl bg-violet-600 hover:bg-violet-700 disabled:bg-violet-300 text-white font-bold text-xs font-mono uppercase tracking-wide transition-colors flex items-center justify-center gap-2 cursor-pointer shadow-sm shadow-violet-200"
                  >
                    {strategicRunning
                      ? <><Activity className="w-3.5 h-3.5 animate-spin" /> Running GGDO...</>
                      : <><Zap className="w-3.5 h-3.5" /> Run Optimization</>}
                  </button>

                  {/* Map layer toggles */}
                  <div className="flex flex-col gap-1.5 bg-slate-50 border border-slate-100 rounded-xl p-3 text-[9px] font-mono">
                    <span className="text-slate-400 uppercase font-bold text-[8px] mb-0.5">Map Layers</span>
                    {[
                      { label: "Response Heatmap", state: showHeatmap, set: setShowHeatmap, color: "text-green-600" },
                      { label: "Candidate Stations", state: showCandidates, set: setShowCandidates, color: "text-violet-600" },
                      { label: "Hazard Zones", state: showHazards, set: setShowHazards, color: "text-red-600" },
                    ].map(({ label, state, set, color }) => (
                      <label key={label} className="flex items-center justify-between cursor-pointer select-none">
                        <span className={`font-bold ${color}`}>{label}</span>
                        <input
                          type="checkbox"
                          checked={state}
                          onChange={e => set(e.target.checked)}
                          className="accent-violet-600 w-3.5 h-3.5"
                        />
                      </label>
                    ))}
                  </div>
                </div>

                {/* Sub-tab content */}
                <div className="flex-1 overflow-y-auto p-4">

                  {/* ── OVERVIEW ── */}
                  {strategicTab === "overview" && (
                    <div className="flex flex-col gap-3">
                      {!strategicResult && strategicStatus && (
                        <div className="bg-violet-50 border border-violet-100 rounded-xl p-3 text-[10px] font-mono text-violet-700">
                          <p className="font-bold mb-1">Current Coverage (Existing Stations)</p>
                          <div className="flex justify-between"><span>Coverage</span><span className="font-black">{strategicStatus.current_coverage?.coverage_pct ?? "—"}%</span></div>
                          <div className="flex justify-between"><span>Avg Response</span><span className="font-black">{strategicStatus.current_coverage?.avg_response_time_min ?? "—"} min</span></div>
                          <div className="flex justify-between"><span>Stations</span><span className="font-black">{strategicStatus.current_coverage?.station_count ?? 20}</span></div>
                          <p className="text-violet-500 mt-2 text-[9px]">Run optimization to see improvement proposals.</p>
                        </div>
                      )}

                      {strategicResult && (
                        <>
                          {/* Before / After comparison */}
                          <div className="grid grid-cols-2 gap-2 text-[9px] font-mono">
                            {/* BEFORE */}
                            <div className="bg-slate-50 border border-slate-200 rounded-xl p-3 flex flex-col gap-1.5">
                              <span className="text-[8px] font-black uppercase text-slate-400 border-b border-slate-200 pb-1">BEFORE</span>
                              <div className="flex justify-between"><span className="text-slate-500">Coverage</span><span className="font-bold text-slate-800">{strategicResult.before_metrics?.coverage_pct}%</span></div>
                              <div className="flex justify-between"><span className="text-slate-500">Avg RT</span><span className="font-bold text-slate-800">{strategicResult.before_metrics?.avg_response_time_min}m</span></div>
                              <div className="flex justify-between"><span className="text-slate-500">Stations</span><span className="font-bold text-slate-800">{strategicResult.before_metrics?.station_count}</span></div>
                            </div>
                            {/* AFTER */}
                            <div className="bg-violet-50 border border-violet-200 rounded-xl p-3 flex flex-col gap-1.5">
                              <span className="text-[8px] font-black uppercase text-violet-500 border-b border-violet-200 pb-1">AFTER</span>
                              <div className="flex justify-between"><span className="text-violet-500">Coverage</span><span className="font-bold text-violet-800">{strategicResult.after_metrics?.coverage_pct}%</span></div>
                              <div className="flex justify-between"><span className="text-violet-500">Avg RT</span><span className="font-bold text-violet-800">{strategicResult.after_metrics?.avg_response_time_min}m</span></div>
                              <div className="flex justify-between"><span className="text-violet-500">Stations</span><span className="font-bold text-violet-800">{strategicResult.after_metrics?.station_count}</span></div>
                            </div>
                          </div>

                          {/* Improvement banner */}
                          <div className="bg-emerald-50 border border-emerald-100 rounded-xl p-3 text-[9px] font-mono flex flex-col gap-1">
                            <span className="text-emerald-700 font-black uppercase text-[8px]">Improvement</span>
                            <div className="flex justify-between"><span className="text-emerald-600">Stations Added</span><span className="font-bold text-emerald-800">+{strategicResult.comparison?.improvement?.stations_added}</span></div>
                            <div className="flex justify-between"><span className="text-emerald-600">Coverage Gained</span><span className="font-bold text-emerald-800">+{strategicResult.comparison?.improvement?.coverage_pct_gained}%</span></div>
                            <div className="flex justify-between"><span className="text-emerald-600">Newly Covered Pop.</span><span className="font-bold text-emerald-800">{(strategicResult.comparison?.improvement?.population_newly_covered || 0).toLocaleString()}</span></div>
                            <div className="flex justify-between"><span className="text-emerald-600">RT Improvement</span><span className="font-bold text-emerald-800">{strategicResult.comparison?.improvement?.avg_rt_improvement_min} min</span></div>
                          </div>

                          {/* Candidate list */}
                          <div className="flex flex-col gap-1.5">
                            <span className="text-[8px] font-black uppercase text-violet-500 font-mono">Proposed Candidate Stations ({strategicResult.candidates?.length})</span>
                            {(strategicResult.candidates || []).map(c => (
                              <div key={c.station_id} className="bg-white border border-violet-100 rounded-xl p-2.5 text-[9px] font-mono flex flex-col gap-0.5">
                                <span className="font-bold text-violet-800">{c.station_id}</span>
                                <span className="text-slate-600">{c.name}</span>
                                <span className="text-slate-400">{c.district} · {c.latitude.toFixed(4)}, {c.longitude.toFixed(4)}</span>
                              </div>
                            ))}
                          </div>
                        </>
                      )}

                      {!strategicResult && !strategicStatus && (
                        <div className="text-center py-12 text-slate-400 text-[10px] font-mono">
                          <Building2 className="w-8 h-8 mx-auto mb-2 text-slate-300" />
                          <p className="uppercase font-bold">Run optimization to begin</p>
                        </div>
                      )}
                    </div>
                  )}

                  {/* ── DISTRICTS ── */}
                  {strategicTab === "districts" && (
                    <div className="flex flex-col gap-2">
                      <span className="text-[8px] font-black uppercase text-slate-400 font-mono">District Coverage (worst first)</span>
                      {(strategicResult
                        ? (strategicResult._districts || [])
                        : []
                      ).length === 0 && (
                          <p className="text-[10px] text-slate-400 font-mono text-center py-8">Run optimization to see district stats.</p>
                        )}
                      <DistrictTable />
                    </div>
                  )}

                  {/* ── STATIONS ── */}
                  {strategicTab === "stations" && (
                    <div className="flex flex-col gap-2">
                      <span className="text-[8px] font-black uppercase text-slate-400 font-mono">Station Performance</span>
                      <StationTable />
                    </div>
                  )}

                  {/* ── GAPS ── */}
                  {strategicTab === "gaps" && (
                    <div className="flex flex-col gap-2">
                      <span className="text-[8px] font-black uppercase text-slate-400 font-mono">Coverage Gaps</span>
                      <GapsPanel />
                    </div>
                  )}

                  {/* ── LOG ── */}
                  {strategicTab === "log" && (
                    <div className="flex flex-col gap-2">
                      <span className="text-[8px] font-black uppercase text-slate-400 font-mono">GGDO Iteration Log</span>
                      <IterationLog log={strategicResult?.iteration_log || []} />
                    </div>
                  )}

                </div>
              </div>
            )}
            {/* ── END GGDO Strategic Planning Panel ─────────────────────────── */}

            {activeSidebarTab === "settings" && (
              <div className="flex-1 flex flex-col p-5 gap-4 overflow-y-auto">
                <span className="text-[9px] font-bold uppercase tracking-wider text-slate-400 font-mono border-b border-slate-100 pb-1.5 block">Dispatcher Settings</span>

                <div className="flex flex-col gap-1.5 text-left">
                  <label className="text-[9px] uppercase font-bold tracking-wider text-slate-500 font-mono">Dispatcher Name</label>
                  <input
                    type="text"
                    value={dispatcherName}
                    onChange={e => setDispatcherName(e.target.value)}
                    className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3.5 py-2 text-xs text-slate-800 focus:outline-none focus:border-slate-400 font-sans shadow-inner"
                  />
                </div>

                <div className="flex flex-col gap-1.5 text-left mt-2">
                  <label className="text-[9px] uppercase font-bold tracking-wider text-slate-500 font-mono">Simulation Scenario</label>
                  <select
                    value={scenario}
                    onChange={e => setScenario(e.target.value)}
                    disabled={simRunning}
                    className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3.5 py-2 text-xs text-slate-800 focus:outline-none focus:border-slate-400 font-sans cursor-pointer"
                  >
                    <option value="normal">Normal Shift</option>
                    <option value="surge">Concurrent Surge (5+ simultaneous)</option>
                    <option value="cyclone">Cyclone Scenario (Degraded Road Graph)</option>
                  </select>
                </div>

                <div className="mt-4 pt-4 border-t border-slate-150 flex flex-col gap-2.5 text-[10px] text-slate-500 font-mono text-left">
                  <div className="flex justify-between">
                    <span>Selected Scenario:</span>
                    <span className="text-slate-800 font-bold uppercase">{scenario}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Simulation Clock:</span>
                    <span className="text-slate-800 font-bold">{simRunning ? formatClock(clockTime) : "INACTIVE"}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Simulation Step:</span>
                    <span className="text-slate-800 font-bold">{simRunning ? simStep : "INACTIVE"}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>WS Connection:</span>
                    <span className="text-emerald-600 font-bold">ESTABLISHED</span>
                  </div>
                </div>
              </div>
            )}

            {/* Tab Content: HANDOFF (AI Handoff history logs) */}
            {activeSidebarTab === "handoff" && (
              <div className="flex-1 flex flex-col overflow-hidden">
                <div className="px-5 py-3 border-b border-slate-100 bg-slate-50 flex justify-between items-center text-xs font-mono">
                  <span className="text-slate-500 uppercase text-[9px] font-bold">Handoff Feed</span>
                  <span className="text-slate-850 font-bold">{handoffs.length} Saved</span>
                </div>
                <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-3">
                  {handoffs.length === 0 ? (
                    <div className="text-center py-16 text-xs text-slate-400 flex flex-col items-center gap-3">
                      <div className="w-12 h-12 rounded-full border border-slate-200 bg-slate-50 flex items-center justify-center text-slate-400">
                        <Calendar className="w-5 h-5 text-slate-400" />
                      </div>
                      <p className="font-mono uppercase text-[9px] font-bold tracking-wider text-slate-500">NO SAVED RECORDS</p>
                    </div>
                  ) : (
                    handoffs.map((h, idx) => {
                      const date = new Date(h.timestamp).toLocaleString();
                      const p = h.handoff_result?.priority || "LOW";
                      let pBg = "bg-slate-100 text-slate-650";
                      if (p === "HIGH") pBg = "bg-rose-50 text-rose-755 border border-rose-100";
                      else if (p === "MEDIUM") pBg = "bg-amber-50 text-amber-800 border border-amber-100";
                      return (
                        <div
                          key={h.commit + "-" + idx}
                          onClick={() => setSelectedHandoff(h)}
                          className={`p-4 rounded-xl border text-left cursor-pointer transition-all duration-150 flex flex-col gap-2.5 ${selectedHandoff?.commit === h.commit
                              ? "border-slate-400 bg-slate-50"
                              : "border-slate-200 bg-white hover:bg-slate-50"
                            }`}
                        >
                          <div className="flex justify-between items-start">
                            <span className="text-xs font-extrabold text-slate-900 tracking-tight">
                              {h.pr_number ? `PR #${h.pr_number}` : `Commit Handoff`}
                            </span>
                            <span className={`text-[8px] font-black uppercase px-2 py-0.5 rounded font-mono ${pBg}`}>
                              {p}
                            </span>
                          </div>
                          <p className="text-[10px] text-slate-500 font-sans truncate">
                            {h.commit_message.split("\n")[0]}
                          </p>
                          <div className="flex items-center justify-between text-[8px] text-slate-400 font-mono border-t border-slate-100/50 pt-1">
                            <span className="truncate max-w-[80px]">{h.author}</span>
                            <span>{date.split(",")[0]}</span>
                          </div>
                        </div>
                      );
                    })
                  )}
                </div>
              </div>
            )}
          </>
        )}
      </aside>

      {/* 3. CENTER VIEWPORT: Light Map / Bottom Analytics Grid OR Handoff Panel */}
      {activeSidebarTab === "handoff" ? (
        <main className="flex-1 flex flex-col p-8 overflow-y-auto bg-slate-50">
          <div className="max-w-4xl mx-auto w-full flex flex-col gap-6">

            {/* Header card */}
            <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col md:flex-row md:items-center md:justify-between gap-4 text-left">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-bold uppercase font-mono bg-blue-50 text-blue-600 px-2 py-0.5 rounded-full">
                    {selectedHandoff?.pr_number ? `PR #${selectedHandoff.pr_number} Handoff` : "Commit Handoff"}
                  </span>
                  <span className="text-[10px] text-slate-400 font-mono">Commit: {selectedHandoff?.commit?.substring(0, 8)}</span>
                </div>
                <h1 className="text-xl font-black text-slate-900 tracking-tight mt-2">
                  {selectedHandoff?.pr_title || selectedHandoff?.commit_message?.split("\n")[0] || "Select Handoff"}
                </h1>
                <p className="text-xs text-slate-500 mt-1 font-mono">
                  Branch: <strong>{selectedHandoff?.branch}</strong> | Author: <strong>{selectedHandoff?.author}</strong>
                </p>
              </div>

              {selectedHandoff && (
                <div className="flex flex-col gap-1 items-start md:items-end font-mono">
                  <span className="text-[8px] text-slate-400 font-bold uppercase">Handoff Requirement</span>
                  <span className={`text-xs font-bold px-3 py-1 rounded-lg border uppercase tracking-wider ${selectedHandoff.handoff_result?.handoff_required
                      ? "bg-rose-50 text-rose-700 border-rose-100"
                      : "bg-emerald-50 text-emerald-700 border-emerald-100"
                    }`}>
                    {selectedHandoff.handoff_result?.handoff_required ? "Follow-up Required" : "No Follow-up Needed"}
                  </span>
                </div>
              )}
            </div>

            {selectedHandoff ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-left">

                {/* Executive Summary */}
                <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col gap-3 col-span-2">
                  <h3 className="font-extrabold text-sm text-slate-900 border-b border-slate-100 pb-2">Executive Summary</h3>
                  <p className="text-xs text-slate-600 leading-relaxed font-sans">
                    {selectedHandoff.handoff_result?.summary}
                  </p>
                </div>

                {/* Completed Work */}
                <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col gap-3">
                  <h3 className="font-extrabold text-sm text-slate-900 border-b border-slate-100 pb-2 flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                    Completed Work
                  </h3>
                  <ul className="flex flex-col gap-2 text-xs text-slate-600 pl-1 font-sans">
                    {selectedHandoff.handoff_result?.completed_work?.length > 0 ? (
                      selectedHandoff.handoff_result.completed_work.map((item, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <span className="text-emerald-500 font-bold shrink-0">✓</span>
                          <span>{item}</span>
                        </li>
                      ))
                    ) : (
                      <li className="text-slate-400 italic">No completed tasks identified.</li>
                    )}
                  </ul>
                </div>

                {/* Unresolved Work */}
                <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col gap-3">
                  <h3 className="font-extrabold text-sm text-slate-900 border-b border-slate-100 pb-2 flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4 text-amber-500" />
                    Unresolved Work
                  </h3>
                  <ul className="flex flex-col gap-2 text-xs text-slate-600 pl-1 font-sans">
                    {selectedHandoff.handoff_result?.unresolved_work?.length > 0 ? (
                      selectedHandoff.handoff_result.unresolved_work.map((item, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <span className="text-amber-500 font-bold shrink-0">!</span>
                          <span>{item}</span>
                        </li>
                      ))
                    ) : (
                      <li className="text-slate-400 italic">No unresolved tasks identified.</li>
                    )}
                  </ul>
                </div>

                {/* Risks & Verification */}
                <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col gap-3">
                  <h3 className="font-extrabold text-sm text-slate-900 border-b border-slate-100 pb-2">Risks & Verification</h3>
                  <div className="flex flex-col gap-3 font-sans">
                    <div>
                      <span className="text-[9px] uppercase font-bold text-slate-400 font-mono tracking-wider">Potential Risks</span>
                      <ul className="flex flex-col gap-1.5 text-xs text-slate-600 mt-1 pl-1">
                        {selectedHandoff.handoff_result?.potential_risks?.length > 0 ? (
                          selectedHandoff.handoff_result.potential_risks.map((item, idx) => (
                            <li key={idx} className="flex items-start gap-1.5">
                              <span className="text-rose-500 font-bold">•</span>
                              <span>{item}</span>
                            </li>
                          ))
                        ) : (
                          <li className="text-slate-400 italic">No risks identified.</li>
                        )}
                      </ul>
                    </div>
                    <div className="border-t border-slate-100 pt-3">
                      <span className="text-[9px] uppercase font-bold text-slate-400 font-mono tracking-wider">Tests Required</span>
                      <ul className="flex flex-col gap-1.5 text-xs text-slate-600 mt-1 pl-1">
                        {selectedHandoff.handoff_result?.tests_required?.length > 0 ? (
                          selectedHandoff.handoff_result.tests_required.map((item, idx) => (
                            <li key={idx} className="flex items-start gap-1.5">
                              <span className="text-blue-500 font-bold">→</span>
                              <span>{item}</span>
                            </li>
                          ))
                        ) : (
                          <li className="text-slate-400 italic">No tests listed.</li>
                        )}
                      </ul>
                    </div>
                  </div>
                </div>

                {/* Instructions & Metadata */}
                <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col gap-3">
                  <h3 className="font-extrabold text-sm text-slate-900 border-b border-slate-100 pb-2">Handoff Instructions</h3>
                  <div className="font-sans">
                    <span className="text-[9px] uppercase font-bold text-slate-400 font-mono tracking-wider">Next Steps</span>
                    <ol className="flex flex-col gap-2 text-xs text-slate-600 mt-1 list-decimal pl-4">
                      {selectedHandoff.handoff_result?.next_steps?.length > 0 ? (
                        selectedHandoff.handoff_result.next_steps.map((item, idx) => (
                          <li key={idx} className="pl-1">
                            {item}
                          </li>
                        ))
                      ) : (
                        <li className="text-slate-400 italic">No specific next steps provided.</li>
                      )}
                    </ol>
                  </div>
                  <div className="mt-4 border-t border-slate-100 pt-3 grid grid-cols-2 gap-4">
                    <div>
                      <span className="text-[8px] uppercase font-bold text-slate-400 font-mono block">Recommended Owner</span>
                      <span className="text-xs font-bold text-slate-800 block mt-0.5">
                        {selectedHandoff.handoff_result?.recommended_owner || "None suggested"}
                      </span>
                    </div>
                    <div>
                      <span className="text-[8px] uppercase font-bold text-slate-400 font-mono block">Handoff Priority</span>
                      <span className="text-xs font-bold text-slate-800 block mt-0.5">
                        {selectedHandoff.handoff_result?.priority || "LOW"}
                      </span>
                    </div>
                  </div>
                </div>

              </div>
            ) : (
              <div className="bg-white border border-slate-200 rounded-2xl p-16 text-center shadow-sm">
                <p className="text-slate-400 text-sm">Select a handoff log from the history feed on the left.</p>
              </div>
            )}

          </div>
        </main>
      ) : (
        <main className="flex-1 flex flex-col relative h-full">

          {/* Top Header controls for server parameters */}
          <header className="absolute top-4 left-4 right-4 h-14 bg-white/90 backdrop-blur border border-slate-200/80 rounded-2xl flex items-center justify-between px-6 z-10 shadow-sm shrink-0">
            <div className="flex items-center gap-2">
              <Server className="w-4 h-4 text-emerald-500" />
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 font-mono">Server status:</span>
              <span className="text-emerald-600 font-mono font-bold text-[10px] flex items-center gap-1 bg-emerald-50 border border-emerald-100 px-2.5 py-0.5 rounded-full">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block animate-pulse"></span>
                ONLINE
              </span>
            </div>

            <div className="flex items-center gap-4">
              {simRunning && (
                <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 text-white px-3 py-1 rounded-xl shadow font-mono text-xs font-bold tracking-wider">
                  <Clock className="w-3.5 h-3.5 text-blue-400" />
                  {formatClock(clockTime)}
                </div>
              )}

              <button
                onClick={startSimulation}
                className={`text-[10px] font-extrabold py-2 px-4 rounded-xl border tracking-wide uppercase font-mono transition-all duration-200 cursor-pointer shadow-sm ${simRunning
                    ? "bg-slate-100 border-slate-300 hover:bg-slate-200 text-slate-700"
                    : "bg-blue-600 border-blue-500 hover:bg-blue-700 text-white"
                  }`}
              >
                {simRunning ? "Restart Simulator" : "Trigger Simulation"}
              </button>
            </div>
          </header>

          {/* Map Container */}
          <div ref={mapContainer} className="flex-1 h-full w-full" />

          {/* 4. METRICS / XAI DISPLAY ROW (Embedded Overlay HUD - Screenshot 2 Cards) */}
          {selectedIncident ? (

            /* DECISION INSIGHT CARD - White Rounded Elegant Dribbble Style */
            <div className="absolute bottom-6 left-6 right-6 bg-white border border-slate-200 rounded-2xl shadow-xl p-5 flex flex-col md:flex-row gap-5 max-w-4xl mx-auto z-10 transition-all duration-200 animate-scale-up">

              {/* Segment 1: Prediction parameters */}
              <div className="flex-1 flex flex-col gap-3 font-mono">
                <span className="text-[9px] font-bold text-slate-400 uppercase tracking-wide border-b border-slate-100 pb-1.5 block">
                  Dispatch Recommendation Analysis
                </span>

                <div>
                  <h3 className="font-extrabold text-slate-900 text-base">{selectedIncident.type}</h3>
                  <p className="text-[10px] text-slate-500 flex items-center gap-1 mt-0.5">
                    <MapPin className="w-3.5 h-3.5 text-rose-500" />
                    Grid Lat/Lon: {selectedIncident.lat.toFixed(4)}, {selectedIncident.lon.toFixed(4)}
                  </p>
                </div>

                <div className="grid grid-cols-2 gap-3.5 mt-2 bg-[#f8fafc] border border-slate-200/50 p-3 rounded-xl">
                  <div>
                    <span className="text-[8px] text-slate-400 uppercase font-bold block">Assigned Vehicle</span>
                    <span className="font-bold text-slate-800 text-xs font-mono flex items-center gap-1.5 mt-0.5">
                      <Truck className="w-3.5 h-3.5 text-slate-500" />
                      {selectedIncident.recommended_units?.join(", ") || "None"}
                    </span>
                  </div>
                  <div>
                    <span className="text-[8px] text-slate-400 uppercase font-bold block">Estimated Response</span>
                    <span className="font-bold text-slate-800 text-xs font-mono flex items-center gap-1.5 mt-0.5">
                      <Clock className="w-3.5 h-3.5 text-slate-500" />
                      {selectedIncident.predicted_rt ? `${selectedIncident.predicted_rt} min` : "Calculating..."}
                    </span>
                  </div>
                </div>

                {/* Range slider uncertainty style visualizer */}
                {selectedIncident.ci_lower && (
                  <div className="flex flex-col gap-1.5 mt-1">
                    <div className="flex justify-between text-[9px] text-slate-400">
                      <span>90% Confidence Bounds:</span>
                      <span className="text-slate-800 font-bold">{selectedIncident.ci_lower} – {selectedIncident.ci_upper} min</span>
                    </div>
                    <div className="relative h-2 bg-slate-100 border border-slate-200 rounded-full flex items-center">
                      <div
                        className="absolute h-full bg-blue-500/10 border-l border-r border-blue-400/40"
                        style={{ left: "25%", right: "20%" }}
                      ></div>
                      <div className="absolute w-2 h-2 rounded-full bg-blue-600" style={{ left: "50%" }}></div>
                    </div>
                  </div>
                )}
              </div>

              {/* Segment 2: AI Explainability (SHAP explainability) */}
              <div className="flex-1 bg-[#f8fafc] border border-slate-200/50 p-4 rounded-xl flex flex-col justify-between">
                <div>
                  <span className="text-[9px] text-slate-500 uppercase font-bold font-mono tracking-wider flex items-center gap-1.5 mb-2 pb-1 border-b border-slate-200/40">
                    <Cpu className="w-3.5 h-3.5 text-blue-500" />
                    Explainable AI (XAI) Insight
                  </span>
                  {selectedIncident.reason ? (
                    <p className="text-[11px] text-slate-600 italic leading-relaxed bg-white border border-slate-200 p-3 rounded-lg shadow-sm">
                      "{selectedIncident.reason.replace(/\[\w+\]\s*/g, "")}"
                    </p>
                  ) : (
                    <p className="text-[11px] text-slate-400 italic">No detailed explainability metrics requested. Dispatch decision is optimized using default dispatch heuristics.</p>
                  )}
                </div>

                {/* Actions row */}
                <div className="flex gap-3 mt-4">
                  {selectedIncident.status === "escalated" ? (
                    <>
                      <button
                        onClick={() => handleOverride(selectedIncident.incident_id, selectedIncident.recommended_units[0], selectedIncident.trigger_type)}
                        className="flex-1 py-2 px-3 border border-emerald-600 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-bold font-mono uppercase transition-colors flex items-center justify-center gap-1.5 cursor-pointer shadow-sm shadow-emerald-200"
                      >
                        Approve Dispatch
                      </button>
                      <button
                        onClick={() => {
                          const altUnit = units.find(u => u.available)?.unit_id || "APP01";
                          handleOverride(selectedIncident.incident_id, altUnit, "MANUAL_OVERRIDE");
                        }}
                        className="flex-1 py-2 px-3 border border-slate-250 bg-white hover:bg-slate-50 text-slate-700 rounded-xl text-xs font-bold font-mono uppercase transition-colors flex items-center justify-center gap-1.5 cursor-pointer shadow-sm"
                      >
                        Override Unit
                      </button>
                    </>
                  ) : (
                    <div className="w-full bg-white border border-slate-200/60 p-2.5 rounded-xl flex items-center justify-between text-xs font-mono">
                      <span className="text-slate-400 uppercase text-[8px] font-bold">Assigned Units</span>
                      <div className="flex gap-1.5">
                        {selectedIncident.recommended_units?.map(uid => (
                          <span key={uid} className="bg-slate-900 text-white font-bold px-2.5 py-0.5 rounded-lg text-[9px] font-mono shadow-sm">
                            {uid}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* Segment 3: Emergency Handoff Channels */}
              <div className="flex-1 bg-[#f8fafc] border border-slate-200/50 p-4 rounded-xl flex flex-col justify-between">
                <div>
                  <span className="text-[9px] text-slate-500 uppercase font-bold font-mono tracking-wider flex items-center gap-1.5 mb-3 pb-1 border-b border-slate-200/40">
                    <ClipboardList className="w-3.5 h-3.5 text-blue-500" />
                    Emergency Handoff Channels
                  </span>
                  
                  <div className="grid grid-cols-2 gap-2 mt-2">
                    {[
                      { id: "POLICE", label: "Police", icon: <Shield className="w-3.5 h-3.5" />, color: "bg-blue-50 border border-blue-100 hover:bg-blue-100 text-blue-700 font-bold" },
                      { id: "MEDICAL TEAM", label: "Medical", icon: <HeartPulse className="w-3.5 h-3.5" />, color: "bg-rose-50 border border-rose-100 hover:bg-rose-100 text-rose-700 font-bold" },
                      { id: "HAZMAT", label: "Hazmat", icon: <AlertOctagon className="w-3.5 h-3.5" />, color: "bg-amber-50 border border-amber-100 hover:bg-amber-100 text-amber-700 font-bold" },
                      { id: "FIRE SUPPORT", label: "Fire Support", icon: <Flame className="w-3.5 h-3.5" />, color: "bg-slate-900 border border-slate-800 hover:bg-slate-800 text-white font-bold" },
                    ].map(s => {
                      const isContacted = contactedServices[selectedIncident.incident_id]?.[s.id];
                      return (
                        <button
                          key={s.id}
                          onClick={() => openHandoffModal(s.id)}
                          className={`py-2 px-2.5 rounded-xl flex items-center justify-center gap-1.5 transition-all cursor-pointer font-mono text-[8px] uppercase tracking-wider shadow-sm hover:scale-[1.03] active:scale-[0.97] ${
                            isContacted
                              ? "bg-emerald-100 border border-emerald-350 text-emerald-800"
                              : s.color
                          }`}
                        >
                          {s.icon}
                          <span>{s.label}</span>
                          {isContacted && <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-ping"></span>}
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="text-[8px] text-slate-400 font-mono mt-3 leading-tight border-t border-slate-200/40 pt-2 text-center">
                  Direct dispatch of handoff summaries to secondary responder networks.
                </div>
              </div>

            </div>

          ) : (

            /* METRICS SUMMARY GRID ROW - Floating at bottom of map (Screenshot 2 style) */
            <div className="absolute bottom-6 left-6 right-6 bg-white border border-slate-200 rounded-2xl shadow-lg p-4 max-w-4xl mx-auto z-10 grid grid-cols-2 md:grid-cols-4 gap-4 transition-all duration-200">

              {/* Metric 1 */}
              <div className="p-3 bg-slate-50/50 border border-slate-100 rounded-xl flex flex-col font-mono">
                <span className="text-[8px] text-slate-400 font-bold uppercase tracking-wide">Fleet Utilization</span>
                <div className="flex items-baseline justify-between mt-1">
                  <span className="text-xl font-black text-slate-900">{utilizationPct}%</span>
                  <span className="text-[9px] font-bold text-slate-500">Active</span>
                </div>
                {/* Util visual bar */}
                <div className="h-1.5 bg-slate-200 rounded-full mt-2 overflow-hidden">
                  <div className="h-full bg-slate-900 transition-all duration-300" style={{ width: `${utilizationPct}%` }}></div>
                </div>
              </div>

              {/* Metric 2 */}
              <div className="p-3 bg-slate-50/50 border border-slate-100 rounded-xl flex flex-col font-mono">
                <span className="text-[8px] text-slate-400 font-bold uppercase tracking-wide">Available Units</span>
                <div className="flex items-baseline justify-between mt-1">
                  <span className="text-xl font-black text-slate-900">{availableUnitsCount} / {totalUnitsCount || 20}</span>
                  <span className="text-[9px] font-bold text-emerald-600">Ready</span>
                </div>
                <div className="h-1.5 bg-slate-200 rounded-full mt-2 overflow-hidden">
                  <div className="h-full bg-emerald-500" style={{ width: totalUnitsCount > 0 ? `${(availableUnitsCount / totalUnitsCount) * 100}%` : "0%" }}></div>
                </div>
              </div>

              {/* Metric 3 */}
              <div className="p-3 bg-slate-50/50 border border-slate-100 rounded-xl flex flex-col font-mono">
                <span className="text-[8px] text-slate-400 font-bold uppercase tracking-wide">Current Congestion</span>
                <div className="flex items-baseline justify-between mt-1">
                  <span className="text-xl font-black text-slate-900">
                    {scenario === "cyclone" ? "+80%" : scenario === "surge" ? "+60%" : "Normal"}
                  </span>
                  <span className="text-[9px] font-bold text-slate-500">Traffic</span>
                </div>
                <div className="h-1.5 bg-slate-200 rounded-full mt-2 overflow-hidden">
                  <div className="h-full bg-blue-500" style={{ width: scenario === "cyclone" ? "80%" : scenario === "surge" ? "60%" : "30%" }}></div>
                </div>
              </div>

              {/* Metric 4 */}
              <div className="p-3 bg-slate-50/50 border border-slate-100 rounded-xl flex flex-col font-mono">
                <span className="text-[8px] text-slate-400 font-bold uppercase tracking-wide">System Operations</span>
                <div className="flex items-baseline justify-between mt-1">
                  <span className="text-xl font-black text-slate-900">{overridesLog.length}</span>
                  <span className="text-[9px] font-bold text-amber-600">Overrides</span>
                </div>
                {/* simple ticks indicator */}
                <div className="flex gap-1.5 mt-2.5">
                  {[...Array(5)].map((_, i) => (
                    <span key={i} className={`h-1.5 flex-1 rounded-full ${i < overridesLog.length ? "bg-amber-500" : "bg-slate-200"}`}></span>
                  ))}
                </div>
              </div>

            </div>
          )}

        </main>
      )}

      {/* 5. OPERATIONS AUDIT LOG TIMELINE - Far Right Panel */}
      <aside className="w-[280px] bg-white border-l border-slate-200 p-5 flex flex-col shrink-0 z-10 shadow-sm">
        <h2 className="font-extrabold text-xs uppercase tracking-wider text-slate-400 font-mono mb-4 flex items-center gap-2 border-b border-slate-100 pb-2">
          <ShieldAlert className="w-4 h-4 text-amber-500" />
          Audit & Overrides Log
        </h2>

        <div className="flex-1 overflow-y-auto flex flex-col gap-3 pr-1 font-mono">
          {overridesLog.length === 0 ? (
            <div className="text-center py-16 text-[10px] text-slate-400 uppercase font-bold tracking-wider font-mono">
              NO ACTIONS LOGGED
            </div>
          ) : (
            overridesLog.map((log, idx) => (
              <div key={idx} className="p-3.5 bg-slate-50 border border-slate-200 rounded-xl flex flex-col gap-2 shadow-sm text-left">
                <div className="flex justify-between items-center text-[8px] text-slate-400 border-b border-slate-200/50 pb-1.5">
                  <span className="font-extrabold text-slate-700">{log.approved_by}</span>
                  <span>{log.timestamp}</span>
                </div>
                <p className="text-[10px] text-slate-600 leading-relaxed font-sans">
                  Incident <strong className="text-slate-800 font-mono text-[9px]">{log.incident_id}</strong>:
                  Overridden to <strong className="text-slate-800 font-mono text-[9px]">{log.dispatcher_decision}</strong>.
                </p>
                <div>
                  <span className="inline-block text-[8px] font-black uppercase px-2 py-0.5 bg-amber-50 text-amber-700 border border-amber-100 rounded-full font-mono">
                    {log.trigger_type}
                  </span>
                </div>
              </div>
            ))
          )}
        </div>
      </aside>

      {/* 7. EMERGENCY SERVICE HANDOFF MODAL */}
      {handoffModalOpen && (
        <div className="fixed inset-0 bg-slate-900/40 z-50 flex items-center justify-center p-4 backdrop-blur-sm animate-fade-in">
          <div className="bg-white border border-slate-200 rounded-2xl shadow-2xl max-w-xl w-full p-6 text-left relative overflow-hidden animate-scale-up">
            
            <div className="absolute -right-8 -top-8 w-28 h-28 bg-blue-500/5 rounded-full blur-2xl"></div>

            <div className="flex items-center gap-3.5 mb-5 pb-3.5 border-b border-slate-100">
              <div className={`w-10 h-10 rounded-xl flex items-center justify-center border shadow-sm ${
                handoffModalService === "POLICE" ? "bg-blue-50 border-blue-100 text-blue-600" :
                handoffModalService === "MEDICAL TEAM" ? "bg-rose-50 border-rose-100 text-rose-600" :
                handoffModalService === "HAZMAT" ? "bg-amber-50 border-amber-100 text-amber-600" :
                "bg-slate-900 border-slate-800 text-white"
              }`}>
                {handoffModalService === "POLICE" ? <Shield className="w-5.5 h-5.5" /> :
                 handoffModalService === "MEDICAL TEAM" ? <HeartPulse className="w-5.5 h-5.5" /> :
                 handoffModalService === "HAZMAT" ? <AlertOctagon className="w-5.5 h-5.5" /> :
                 <Flame className="w-5.5 h-5.5" />}
              </div>
              <div>
                <span className={`text-[8px] font-extrabold uppercase px-2 py-0.5 rounded font-mono border ${
                  handoffModalService === "POLICE" ? "bg-blue-50 border-blue-100 text-blue-700" :
                  handoffModalService === "MEDICAL TEAM" ? "bg-rose-50 border-rose-100 text-rose-700" :
                  handoffModalService === "HAZMAT" ? "bg-amber-50 border-amber-100 text-amber-700" :
                  "bg-slate-900 border-slate-800 text-slate-200"
                }`}>
                  {handoffModalService} HANDOFF CHANNEL
                </span>
                <h2 className="font-extrabold text-base text-slate-900 mt-1">
                  Draft Emergency Handoff Note
                </h2>
              </div>
            </div>

            <p className="text-xs text-slate-500 font-sans mb-3 leading-relaxed">
              Verify and customize the details below before transmitting. This note will be dispatched directly to the <strong>{handoffModalService}</strong> responder node.
            </p>

            <div className="mb-5">
              <label className="text-[9px] uppercase font-bold tracking-wider text-slate-400 font-mono block mb-1.5">Handoff Note Content</label>
              <textarea
                value={handoffModalDraft}
                onChange={e => setHandoffModalDraft(e.target.value)}
                rows={8}
                className="w-full bg-[#f8fafc] border border-slate-200/80 rounded-xl px-4 py-3 text-xs text-slate-750 focus:outline-none focus:border-blue-500 font-mono leading-relaxed shadow-inner resize-none"
              />
            </div>

            <div className="flex gap-3 font-mono">
              <button
                onClick={() => {
                  setHandoffModalOpen(false);
                  setHandoffModalService(null);
                  setHandoffModalDraft("");
                }}
                disabled={sendingHandoff}
                className="flex-1 py-2.5 px-4 rounded-xl font-bold text-xs bg-white hover:bg-slate-50 text-slate-700 border border-slate-250 shadow-sm uppercase transition-colors flex items-center justify-center gap-1.5 cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={sendHandoffNote}
                disabled={sendingHandoff}
                className="flex-1 py-2.5 px-4 rounded-xl font-bold text-xs bg-emerald-600 hover:bg-emerald-700 disabled:bg-emerald-400 text-white border border-emerald-500 shadow-sm shadow-emerald-100 uppercase transition-all flex items-center justify-center gap-1.5 cursor-pointer"
              >
                {sendingHandoff ? (
                  <>
                    <Activity className="w-3.5 h-3.5 animate-spin" />
                    Transmitting...
                  </>
                ) : (
                  <>
                    <ClipboardList className="w-3.5 h-3.5" />
                    Transmit Note
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 8. INCIDENT CONCLUSION & CLOSURE REPORT MODAL */}
      {closureModalOpen && (
        <div className="fixed inset-0 bg-slate-900/40 z-50 flex items-center justify-center p-4 backdrop-blur-sm animate-fade-in">
          <div className="bg-white border border-slate-200 rounded-2xl shadow-2xl max-w-xl w-full p-6 text-left relative overflow-hidden animate-scale-up">
            
            <div className="absolute -right-8 -top-8 w-28 h-28 bg-amber-500/5 rounded-full blur-2xl"></div>

            <div className="flex items-center gap-3.5 mb-5 pb-3.5 border-b border-slate-100">
              <div className="w-10 h-10 rounded-xl bg-amber-50 border border-amber-100 flex items-center justify-center text-amber-600 shadow-sm">
                <CheckCircle2 className="w-5.5 h-5.5" />
              </div>
              <div>
                <span className="text-[8px] font-extrabold uppercase px-2 py-0.5 rounded font-mono border bg-amber-50 border-amber-100 text-amber-700">
                  CLEAN CONCLUSION NOTE
                </span>
                <h2 className="font-extrabold text-base text-slate-900 mt-1">
                  Incident Closure Report
                </h2>
              </div>
            </div>

            <p className="text-xs text-slate-500 font-sans mb-3 leading-relaxed">
              Verify the finalized AI-compiled conclusion and closure report below. Submitting will archive the report and resolve the active incident.
            </p>

            <div className="mb-5">
              <label className="text-[9px] uppercase font-bold tracking-wider text-slate-400 font-mono block mb-1.5">Official Archive Report</label>
              <textarea
                value={closureNoteText}
                onChange={e => setClosureNoteText(e.target.value)}
                rows={10}
                className="w-full bg-[#f8fafc] border border-slate-200/80 rounded-xl px-4 py-3 text-xs text-slate-750 focus:outline-none focus:border-amber-500 font-mono leading-relaxed shadow-inner resize-none"
              />
            </div>

            <div className="flex gap-3 font-mono">
              <button
                onClick={() => {
                  setClosureModalOpen(false);
                  setClosureNoteText("");
                }}
                disabled={resolvingIncident}
                className="flex-1 py-2.5 px-4 rounded-xl font-bold text-xs bg-white hover:bg-slate-50 text-slate-700 border border-slate-250 shadow-sm uppercase transition-colors flex items-center justify-center gap-1.5 cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={submitIncidentClosure}
                disabled={resolvingIncident}
                className="flex-1 py-2.5 px-4 rounded-xl font-bold text-xs bg-emerald-600 hover:bg-emerald-700 disabled:bg-emerald-400 text-white border border-emerald-500 shadow-sm shadow-emerald-100 uppercase transition-all flex items-center justify-center gap-1.5 cursor-pointer animate-pulse"
              >
                {resolvingIncident ? (
                  <>
                    <Activity className="w-3.5 h-3.5 animate-spin" />
                    Archiving Report...
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Submit Final Report
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 9. SHIFT HANDOFF & FOLLOW-UP NOTE MODAL */}
      {followupModalOpen && (
        <div className="fixed inset-0 bg-slate-900/40 z-50 flex items-center justify-center p-4 backdrop-blur-sm animate-fade-in">
          <div className="bg-white border border-slate-200 rounded-2xl shadow-2xl max-w-xl w-full p-6 text-left relative overflow-hidden animate-scale-up">
            
            <div className="absolute -right-8 -top-8 w-28 h-28 bg-amber-500/5 rounded-full blur-2xl"></div>

            <div className="flex items-center gap-3.5 mb-5 pb-3.5 border-b border-slate-100">
              <div className="w-10 h-10 rounded-xl bg-amber-50 border border-amber-100 flex items-center justify-center text-amber-600 shadow-sm">
                <Calendar className="w-5.5 h-5.5" />
              </div>
              <div>
                <span className="text-[8px] font-extrabold uppercase px-2 py-0.5 rounded font-mono border bg-amber-50 border-amber-100 text-amber-700">
                  SHIFT HANDOFF / FOLLOW-UP
                </span>
                <h2 className="font-extrabold text-base text-slate-900 mt-1">
                  Tomorrow Follow-Up Note
                </h2>
              </div>
            </div>

            <p className="text-xs text-slate-500 font-sans mb-3 leading-relaxed">
              Verify the AI-generated shift handoff note below. Submitting will flag this incident with a follow-up reminder and hand it over to tomorrow's shift crew.
            </p>

            <div className="mb-5">
              <label className="text-[9px] uppercase font-bold tracking-wider text-slate-400 font-mono block mb-1.5">Official Shift Handoff Record</label>
              <textarea
                value={followupNoteText}
                onChange={e => setFollowupNoteText(e.target.value)}
                rows={10}
                className="w-full bg-[#f8fafc] border border-slate-200/80 rounded-xl px-4 py-3 text-xs text-slate-750 focus:outline-none focus:border-amber-500 font-mono leading-relaxed shadow-inner resize-none"
              />
            </div>

            <div className="flex gap-3 font-mono">
              <button
                onClick={() => {
                  setFollowupModalOpen(false);
                  setFollowupNoteText("");
                }}
                disabled={savingFollowup}
                className="flex-1 py-2.5 px-4 rounded-xl font-bold text-xs bg-white hover:bg-slate-50 text-slate-700 border border-slate-250 shadow-sm uppercase transition-colors flex items-center justify-center gap-1.5 cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={submitIncidentFollowup}
                disabled={savingFollowup}
                className="flex-1 py-2.5 px-4 rounded-xl font-bold text-xs bg-amber-500 hover:bg-amber-600 disabled:bg-amber-300 text-white border border-amber-500 shadow-sm shadow-amber-100 uppercase transition-all flex items-center justify-center gap-1.5 cursor-pointer animate-pulse"
              >
                {savingFollowup ? (
                  <>
                    <Activity className="w-3.5 h-3.5 animate-spin" />
                    Saving Handoff...
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Log Handoff Note
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 10. INTER-DEPARTMENTAL TRANSFER MODAL */}
      {handoffDeptModalOpen && (
        <div className="fixed inset-0 bg-slate-900/40 z-50 flex items-center justify-center p-4 backdrop-blur-sm animate-fade-in">
          <div className="bg-white border border-slate-200 rounded-2xl shadow-2xl max-w-xl w-full p-6 text-left relative overflow-hidden animate-scale-up">
            
            <div className="absolute -right-8 -top-8 w-28 h-28 bg-blue-500/5 rounded-full blur-2xl"></div>

            <div className="flex items-center gap-3.5 mb-5 pb-3.5 border-b border-slate-100">
              <div className="w-10 h-10 rounded-xl bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shadow-sm">
                <Shield className="w-5.5 h-5.5" />
              </div>
              <div>
                <span className="text-[8px] font-extrabold uppercase px-2 py-0.5 rounded font-mono border bg-blue-50 border-blue-100 text-blue-700">
                  DEPT-TO-DEPT HANDOFF
                </span>
                <h2 className="font-extrabold text-base text-slate-900 mt-1">
                  Inter-Departmental Scene Handoff
                </h2>
              </div>
            </div>

            <p className="text-xs text-slate-500 font-sans mb-3 leading-relaxed">
              Verify the AI-compiled inter-departmental scene transition report below. Submitting will transfer control from TNFRS and mark the incident status as handed over.
            </p>

            <div className="mb-5">
              <label className="text-[9px] uppercase font-bold tracking-wider text-slate-400 font-mono block mb-1.5">Official Handoff Memo</label>
              <textarea
                value={handoffDeptNoteText}
                onChange={e => setHandoffDeptNoteText(e.target.value)}
                rows={10}
                className="w-full bg-[#f8fafc] border border-slate-200/80 rounded-xl px-4 py-3 text-xs text-slate-750 focus:outline-none focus:border-blue-500 font-mono leading-relaxed shadow-inner resize-none"
              />
            </div>

            <div className="flex gap-3 font-mono">
              <button
                onClick={() => {
                  setHandoffDeptModalOpen(false);
                  setHandoffDeptNoteText("");
                }}
                disabled={savingDeptHandoff}
                className="flex-1 py-2.5 px-4 rounded-xl font-bold text-xs bg-white hover:bg-slate-50 text-slate-700 border border-slate-250 shadow-sm uppercase transition-colors flex items-center justify-center gap-1.5 cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={submitIncidentDeptHandoff}
                disabled={savingDeptHandoff}
                className="flex-1 py-2.5 px-4 rounded-xl font-bold text-xs bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white border border-blue-500 shadow-sm shadow-blue-100 uppercase transition-all flex items-center justify-center gap-1.5 cursor-pointer animate-pulse"
              >
                {savingDeptHandoff ? (
                  <>
                    <Activity className="w-3.5 h-3.5 animate-spin" />
                    Transmitting Memo...
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Log Scene Handoff
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 6. DETAILED ESCALATION WARNING POPUP */}
      {activeEscalation && (
        <div className="fixed inset-0 bg-slate-900/40 z-50 flex items-center justify-center p-4 backdrop-blur-sm animate-fade-in">
          <div className="bg-white border border-rose-100 rounded-2xl shadow-2xl max-w-xl w-full p-6 text-left relative overflow-hidden animate-scale-up">

            <div className="absolute -right-8 -top-8 w-28 h-28 bg-rose-500/5 rounded-full blur-2xl"></div>

            <div className="flex items-center gap-3.5 mb-5 pb-3.5 border-b border-slate-100">
              <div className="w-10 h-10 rounded-xl bg-rose-50 border border-rose-100 flex items-center justify-center text-rose-500">
                <ShieldAlert className="w-5.5 h-5.5" />
              </div>
              <div>
                <span className="text-[8px] font-extrabold uppercase bg-rose-50 text-rose-600 border border-rose-100 px-2 py-0.5 rounded font-mono">
                  RISK ESCALATION WARNING
                </span>
                <h2 className="font-extrabold text-base text-slate-900 mt-1">Incident Dispatch Conflict Detected</h2>
              </div>
            </div>

            <div className="bg-slate-50 p-4 border border-slate-200/80 rounded-xl mb-5 font-mono">
              <span className="text-[9px] text-slate-400 uppercase font-bold block mb-1.5 flex items-center gap-1.5">
                <Cpu className="w-3.5 h-3.5 text-blue-500" />
                Explainable AI (XAI) Insight
              </span>
              <p className="text-xs text-slate-600 italic leading-relaxed bg-white border border-slate-200 p-3 rounded-lg">
                "{activeEscalation.reason ? activeEscalation.reason.replace(/\[\w+\]\s*/g, "") : "Risk score exceeded normal dispatch safety limits."}"
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs font-mono mb-6">
              <div className="bg-slate-50 border border-slate-200 p-3 rounded-xl">
                <span className="text-[8px] text-slate-400 uppercase block font-bold">Recommended Unit</span>
                <span className="font-extrabold text-slate-800 flex items-center gap-1.5 mt-0.5">
                  <Truck className="w-4 h-4 text-slate-500" />
                  {activeEscalation.recommended_units?.join(", ") || "None"}
                </span>
              </div>
              <div className="bg-slate-50 border border-slate-250 p-3 rounded-xl">
                <span className="text-[8px] text-slate-400 uppercase block font-bold">Confidence Interval</span>
                <span className="font-extrabold text-slate-800 flex items-center gap-1.5 mt-0.5">
                  <Clock className="w-4 h-4 text-slate-500" />
                  {activeEscalation.ci_lower} – {activeEscalation.ci_upper} min
                </span>
              </div>
            </div>

            <div className="flex gap-3 font-mono">
              <button
                onClick={() => handleOverride(activeEscalation.incident_id, activeEscalation.recommended_units[0], activeEscalation.trigger_type)}
                className="flex-1 py-2 px-4 rounded-xl font-bold text-xs bg-emerald-600 hover:bg-emerald-700 text-white border border-emerald-500 shadow-sm shadow-emerald-100 uppercase transition-colors flex items-center justify-center gap-1.5 cursor-pointer"
              >
                Approve Dispatch
              </button>
              <button
                onClick={() => {
                  const altUnit = units.find(u => u.available && !activeEscalation.recommended_units.includes(u.unit_id))?.unit_id || "APP01";
                  handleOverride(activeEscalation.incident_id, altUnit, "MANUAL_OVERRIDE");
                }}
                className="flex-1 py-2 px-4 rounded-xl font-bold text-xs bg-white hover:bg-slate-50 text-slate-700 border border-slate-250 shadow-sm uppercase transition-colors flex items-center justify-center gap-1.5 cursor-pointer"
              >
                Override Unit
              </button>
            </div>
          </div>
        </div>
      )}
      {/* Toast Notification */}
      {toast && (
        <div className="fixed top-6 right-6 z-[100] bg-emerald-600 text-white border border-emerald-500 rounded-2xl shadow-2xl p-4 flex items-center gap-3.5 animate-slide-in max-w-sm">
          <div className="w-9 h-9 rounded-xl bg-white/20 flex items-center justify-center text-white shrink-0 shadow-inner">
            <CheckCircle2 className="w-5 h-5" />
          </div>
          <div>
            <h4 className="font-extrabold text-xs uppercase tracking-wider font-mono">Transmission Successful</h4>
            <p className="text-[11px] text-emerald-100 font-sans mt-0.5 leading-tight">{toast.message}</p>
          </div>
        </div>
      )}

    </div>
  );
}
