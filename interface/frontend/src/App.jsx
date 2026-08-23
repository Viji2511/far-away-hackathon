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
  Building2,
  BarChart3,
  Zap,
  Target,
  GitBranch,
  Shield,
  HeartPulse,
  AlertOctagon,
  ChevronDown,
  ChevronUp,
  RefreshCw,
  FileText
} from "lucide-react";

// ── GGDO Strategic Extension: inline sub-components styled in clean light/white theme ──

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
        <div key={r.district} className="bg-white border border-slate-200 rounded-xl p-3 text-[10px] font-mono">
          <div className="flex justify-between items-center mb-1">
            <span className="font-bold text-slate-800 truncate max-w-[150px]">{r.district}</span>
            <span className={`font-black px-1.5 py-0.5 rounded text-[9px] ${r.coverage_pct >= 80 ? "bg-emerald-50 text-emerald-700 border border-emerald-100" : r.coverage_pct >= 50 ? "bg-amber-50 text-amber-700 border border-amber-100" : "bg-rose-50 text-rose-700 border border-rose-100"}`}>
              {r.coverage_pct}%
            </span>
          </div>
          <div className="flex justify-between text-slate-500">
            <span>Pop: {(r.total_population || 0).toLocaleString()}</span>
            <span>Avg RT: {r.avg_response_time_min ?? "—"}m</span>
          </div>
          <div className="h-1 bg-slate-100 rounded-full mt-2 overflow-hidden">
            <div className="h-full bg-blue-600 transition-all" style={{ width: `${r.coverage_pct || 0}%` }} />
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
        <div key={r.station_id} className={`bg-white border rounded-xl p-3 text-[10px] font-mono ${r.station_type === "candidate" ? "border-violet-250 bg-violet-50/20" : "border-slate-200"}`}>
          <div className="flex justify-between items-center">
            <span className="font-bold text-slate-800">{r.station_id}</span>
            <span className={`text-[8px] font-black uppercase px-1.5 py-0.5 rounded ${r.station_type === "candidate" ? "bg-violet-100 text-violet-755 border border-violet-200" : "bg-slate-100 text-slate-500 border border-slate-200"}`}>
              {r.station_type}
            </span>
          </div>
          <div className="text-slate-500 mt-0.5">{r.district}</div>
          <div className="flex justify-between text-slate-650 mt-1.5">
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
    <div className="flex flex-col gap-3 text-left">
      {/* Summary */}
      <div className="bg-rose-50/50 border border-rose-100 rounded-xl p-3 text-[10px] font-mono flex flex-col gap-1">
        <span className="text-rose-700 font-black uppercase text-[8px] tracking-wider mb-1">Gap Summary</span>
        <div className="flex justify-between"><span className="text-rose-600">Uncovered Nodes</span><span className="font-bold text-rose-800">{gap_summary?.uncovered_count}</span></div>
        <div className="flex justify-between"><span className="text-rose-600">High-Pop Gaps</span><span className="font-bold text-rose-800">{gap_summary?.high_pop_gap_count}</span></div>
        <div className="flex justify-between"><span className="text-rose-600">Rural/Hill Gaps</span><span className="font-bold text-rose-800">{gap_summary?.rural_hill_gap_count}</span></div>
        <div className="flex justify-between"><span className="text-rose-600">Hazard Gaps</span><span className="font-bold text-rose-800">{gap_summary?.hazard_gap_count}</span></div>
        <div className="flex justify-between"><span className="text-rose-600">Uncovered Pop.</span><span className="font-bold text-rose-800">{(gap_summary?.total_uncovered_population || 0).toLocaleString()}</span></div>
      </div>

      {/* High-pop gaps */}
      <span className="text-[8px] font-black uppercase text-slate-400 font-mono">High-Population Gap Areas</span>
      {(high_population_gaps || []).slice(0, 4).map(g => (
        <div key={g.node_id} className="bg-white border border-rose-100 rounded-xl p-3 text-[10px] font-mono">
          <div className="flex justify-between"><span className="font-bold text-rose-700">{g.district}</span><span className="text-slate-400">{g.zone_type}</span></div>
          <div className="flex justify-between text-slate-650 mt-1">
            <span>Pop: {(g.population || 0).toLocaleString()}</span>
            <span>RT: {g.response_time_min ?? "∞"}m / {g.threshold_min}m limit</span>
          </div>
        </div>
      ))}

      {/* Hazard gaps */}
      <span className="text-[8px] font-black uppercase text-slate-400 font-mono">Hazard Zone Gaps</span>
      {(hazard_coverage_gaps || []).map(h => (
        <div key={h.hazard_id} className="bg-orange-50/50 border border-orange-100 rounded-xl p-3 text-[10px] font-mono">
          <div className="flex justify-between"><span className="font-bold text-orange-700">{h.name}</span><span className="text-orange-500 uppercase text-[8px]">{h.type}</span></div>
          <div className="flex justify-between text-slate-650 mt-1">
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
  const ruleColors = { P1: "text-blue-700 bg-blue-50 border border-blue-100", P2: "text-amber-700 bg-amber-50 border border-amber-100", P3: "text-red-700 bg-red-50 border border-red-100", P4: "text-green-700 bg-green-50 border border-green-100" };
  return (
    <div className="flex flex-col gap-2 text-left">
      {log.map((entry, i) => {
        const rule = (entry.rule_applied || "").slice(0, 2);
        const color = ruleColors[rule] || "text-slate-600 bg-slate-50 border border-slate-200";
        return (
          <div key={i} className="bg-white border border-slate-200 rounded-xl p-3 text-[10px] font-mono flex flex-col gap-1 shadow-sm">
            <div className="flex justify-between items-center mb-1">
              <span className="text-slate-400">Iter {entry.iteration}</span>
              <span className={`font-black px-1.5 py-0.5 rounded text-[8px] ${color}`}>{entry.rule_applied}</span>
            </div>
            <p className="text-slate-600 text-[10px] leading-relaxed font-sans">{entry.description}</p>
            <div className="flex justify-between text-slate-400 mt-1 border-t border-slate-100 pt-1.5 text-[9px]">
              <span>Coverage: {(entry.coverage_score * 100).toFixed(1)}%</span>
              <span>Stations: {entry.station_count}</span>
            </div>
            {entry.stations_added?.length > 0 && <div className="text-emerald-600 text-[8px] font-bold mt-1">+ {entry.stations_added.join(", ")}</div>}
            {entry.stations_removed?.length > 0 && <div className="text-rose-600 text-[8px] font-bold">− {entry.stations_removed.join(", ")}</div>}
          </div>
        );
      })}
    </div>
  );
}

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
  const [activeSidebarTab, setActiveSidebarTab] = useState("map"); // 'map' (Console), 'fleet', 'strategic', 'archive', 'settings'
  const [filterAvailableOnly, setFilterAvailableOnly] = useState(false);
  const [auditLogExpanded, setAuditLogExpanded] = useState(true);
  const [rightSidebarTab, setRightSidebarTab] = useState("support");
  const [dispatchBriefing, setDispatchBriefing] = useState(null);

  // ── Emergency Logs Archive State (fetches on-ground database reports) ──
  const [archiveNotes, setArchiveNotes] = useState([]);
  const [selectedArchiveNote, setSelectedArchiveNote] = useState(null);
  const [loadingArchive, setLoadingArchive] = useState(false);

  // ── GGDO Strategic Extension state ─────
  const [strategicStatus, setStrategicStatus] = useState(null);   // /strategic/status
  const [strategicResult, setStrategicResult] = useState(null);   // /strategic/run result
  const [strategicRunning, setStrategicRunning] = useState(false);  // loading flag
  const [strategicTab, setStrategicTab] = useState("overview"); // overview|districts|stations|gaps|log
  const [showHeatmap, setShowHeatmap] = useState(true);
  const [showCandidates, setShowCandidates] = useState(true);
  const [showHazards, setShowHazards] = useState(true);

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
  const [closureTab, setClosureTab] = useState("final"); // final | followup | depthandoff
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
  const dispatchBriefingShown = useRef(false);

  // Fetch static data on mount (so dashboard is active on load!)
  useEffect(() => {
    // Fetch units
    const baseUrls = getBackendUrls();
    const unitsUrl = baseUrls.http.replace(/\/override$/, "/units");
    fetch(unitsUrl)
      .then(r => r.json())
      .then(d => {
        if (Array.isArray(d)) setUnits(d);
      })
      .catch(e => console.error("Error fetching units initially:", e));

    // Fetch coverage geometry
    const coverageUrl = baseUrls.http.replace(/\/override$/, "/coverage");
    fetch(coverageUrl)
      .then(r => r.json())
      .then(d => {
        if (map.current && map.current.getSource("coverage")) {
          map.current.getSource("coverage").setData(d);
        }
      })
      .catch(e => console.error("Error fetching coverage map initially:", e));

    // Fetch strategic status
    fetch("/strategic/status")
      .then(r => r.json())
      .then(d => setStrategicStatus(d))
      .catch(() => { });
  }, []);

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
            "#10b981", // Emerald green if covered
            "#f59e0b"  // Amber orange if uncovered
          ],
          "fill-opacity": 0.06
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

      // ── GGDO Strategic map sources & layers ──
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
          "fill-opacity": 0.14
        },
        layout: { visibility: "none" }
      });
      map.current.addLayer({
        id: "strategic-heatmap-outline",
        type: "line",
        source: "strategic-heatmap",
        paint: { "line-color": "#94a3b8", "line-width": 0.3, "line-opacity": 0.3 },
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
          "circle-radius": 9,
          "circle-color": "#8b5cf6",
          "circle-stroke-width": 1.5,
          "circle-stroke-color": "#ffffff",
          "circle-opacity": 0.95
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
          "circle-radius": ["+", 6, ["*", ["get", "severity"], 7]],
          "circle-color": "#ef4444",
          "circle-stroke-width": 1.5,
          "circle-stroke-color": "#ffffff",
          "circle-opacity": 0.7
        },
        layout: { visibility: "none" }
      });
    });
  }, []);

  // Fetch Archive logs on Archive tab click
  const fetchArchiveNotes = async () => {
    setLoadingArchive(true);
    try {
      const urls = getBackendUrls();
      const notesUrl = urls.http.replace(/\/override$/, "/api/emergency/notes");
      const res = await fetch(notesUrl);
      const data = await res.json();
      if (data.success && Array.isArray(data.notes)) {
        // Sort latest notes first
        const sorted = [...data.notes].sort((a, b) => {
          return new Date(b.timestamp.replace(/-/g, "/")) - new Date(a.timestamp.replace(/-/g, "/"));
        });
        setArchiveNotes(sorted);
        if (sorted.length > 0 && !selectedArchiveNote) {
          setSelectedArchiveNote(sorted[0]);
        }
      }
    } catch (e) {
      console.error("Failed to fetch emergency notes:", e);
    } finally {
      setLoadingArchive(false);
    }
  };

  useEffect(() => {
    if (activeSidebarTab === "archive") {
      fetchArchiveNotes();
    }
  }, [activeSidebarTab]);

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

  const _squarePoly = (lat, lon, size) => {
    const h = size / 2;
    return [
      [lon - h, lat - h], [lon + h, lat - h],
      [lon + h, lat + h], [lon - h, lat + h], [lon - h, lat - h]
    ];
  };

  // Update Map layers, markers, and shapes
  useEffect(() => {
    if (!map.current) return;

    markersRef.current.forEach(m => m.remove());
    markersRef.current = [];

    // Unit markers (clean dark circle styling)
    units.forEach(u => {
      const el = document.createElement("div");
      el.className = `w-7 h-7 rounded-full border-2 border-white shadow-md flex items-center justify-center text-white font-mono font-bold text-[9px] transition-all duration-300 ${u.available
          ? "bg-slate-800 hover:bg-slate-700 hover:scale-110"
          : "bg-slate-300 text-slate-500 opacity-60 border-dashed"
        }`;
      el.innerHTML = `<span title="Unit: ${u.unit_id} (${u.appliance_type})">${u.unit_id.replace("APP", "")}</span>`;

      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([u.lon, u.lat])
        .addTo(map.current);
      markersRef.current.push(marker);
    });

    // Incident markers (flashing alerts)
    incidents.forEach(inc => {
      if (inc.status === "resolved") return;
      const el = document.createElement("div");

      const pulseColor = inc.status === "escalated" ? "bg-amber-400" : "bg-red-500";
      const iconBg = inc.status === "escalated" ? "bg-amber-500" : "bg-red-600";

      el.innerHTML = `
        <div class="relative w-8 h-8 flex items-center justify-center cursor-pointer">
          <div class="absolute inset-0 rounded-full ${pulseColor} animate-ping opacity-25"></div>
          <div class="relative w-6.5 h-6.5 rounded-full ${iconBg} border border-white flex items-center justify-center text-white shadow shadow-black/10">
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
    dispatchBriefingShown.current = false;
    setDispatchBriefing(null);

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
        if (!dispatchBriefingShown.current && data.incidents.length > 0) {
          const briefingIncident = data.incidents.find(incident => incident.status !== "resolved") || data.incidents[0];
          const dispatchUnit = data.units.find(unit => briefingIncident.recommended_units?.includes(unit.unit_id));
          setDispatchBriefing({ incident: briefingIncident, dispatchUnit });
          dispatchBriefingShown.current = true;
        }
        setClockTime(data.clock);
        setSimStep(data.step);

        if (map.current && map.current.getSource("coverage")) {
          map.current.getSource("coverage").setData(data.coverage);
        }

        const escalated = data.incidents.find(i => i.status === "escalated" || i.status === "pending" && i.should_escalate);
        if (escalated) {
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
    const radiusKm = upperLimitMin * 0.4;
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
    coords.push(coords[0]);

    if (map.current.getSource("conformal-circle")) {
      map.current.getSource("conformal-circle").setData({
        type: "FeatureCollection",
        features: [{
          type: "Feature",
          geometry: { type: "Polygon", coordinates: [coords] }
        }]
      });
    }
  };

  const clearUncertaintyRadius = () => {
    if (map.current && map.current.getSource("conformal-circle")) {
      map.current.getSource("conformal-circle").setData({ type: "FeatureCollection", features: [] });
    }
  };

  // Dispatch overrides submission
  const handleOverride = async (incidentId, chosenUnitId, triggerType) => {
    if (simRunning && socket.current && socket.current.readyState === WebSocket.OPEN) {
      socket.current.send(JSON.stringify({
        type: "override_dispatch",
        incident_id: incidentId,
        unit_id: chosenUnitId,
        approved_by: dispatcherName,
        trigger_type: triggerType
      }));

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
      const crowd = sev >= 3 ? "Large (100+ people)" : "Moderate (30-50 people)";
      return `Police Assistance Request
Incident ID: ${incId}
Location: Lat ${lat}, Lon ${lon}
Incident Type: ${type}
Priority: ${priority}
Crowd size/behavior: ${crowd}
Requested Action: Dispatch Police units for crowd control, perimeter security, and traffic management.`;
    } else if (serviceName === "HAZMAT") {
      return `Hazmat Assistance Request
Incident ID: ${incId}
Location: Lat ${lat}, Lon ${lon}
Incident Type: ${type}
Priority: ${priority}
Requested Action: Dispatch Hazmat containment team for chemical identification and isolation support.`;
    } else if (serviceName === "FIRE SUPPORT") {
      return `Fire Support Request
Incident ID: ${incId}
Location: Lat ${lat}, Lon ${lon}
Incident Type: ${type}
Priority: ${priority}
Requested Action: Dispatch auxiliary fire support units and high-capacity water tenders.`;
    } else {
      const injured = sev >= 3 ? "5-8 persons" : "1-2 persons";
      return `Medical Assistance Request
Incident ID: ${incId}
Location: Lat ${lat}, Lon ${lon}
Incident Type: ${type}
Priority: ${priority}
Injured: ${injured}
Requested Action: Dispatch EMS/ambulance support for treatment and evacuation.`;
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
    
    setHandoffModalService(serviceName);
    setHandoffModalDraft("Preparing a dispatch handoff from the incident details...");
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
        setHandoffModalDraft(generateHandoffDraft(serviceName, selectedIncident));
      }
    } catch (e) {
      console.error("Failed to generate emergency template:", e);
      setHandoffModalDraft(generateHandoffDraft(serviceName, selectedIncident));
    }
  };

  const sendHandoffNote = () => {
    if (!selectedIncident || !handoffModalService) return;
    setSendingHandoff(true);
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
      // Refresh archived notes
      fetchArchiveNotes();
    }, 1200);
  };

  const generateClosureNote = async () => {
    if (!selectedIncident) return;
    setGeneratingClosure(true);
    setClosureNoteText("Preparing the closure report from the scene details...");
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
Type & Location: ${selectedIncident.type}
Scene Metrics:
- Water/foam volume expended: ${closureWaterUsed} Liters
- Confirmed casualties: ${closureCasualties}
- Estimated damage: ${closureDamage}
Final Cause: ${closureCause}
Officer Remarks: ${closureRemarks}`);
      }
    } catch (e) {
      console.error("Failed to generate conclusion report:", e);
      setClosureNoteText(`--- INCIDENT CONCLUSION REPORT ---
Incident ID: ${selectedIncident.incident_id}
Scene Metrics:
- Water/foam volume expended: ${closureWaterUsed} Liters\n- Confirmed casualties: ${closureCasualties}`);
    } finally {
      setGeneratingClosure(false);
    }
  };

  const submitIncidentClosure = async () => {
    if (!selectedIncident) return;
    setResolvingIncident(true);

    try {
      if (simRunning && socket.current && socket.current.readyState === WebSocket.OPEN) {
        socket.current.send(JSON.stringify({
          type: "resolve_incident",
          incident_id: selectedIncident.incident_id
        }));
      } else {
        const urls = getBackendUrls();
        const endpoint = urls.http.replace(/\/override$/, `/api/emergency/resolve/${selectedIncident.incident_id}`);
        await fetch(endpoint, { method: "POST" });
      }

      setIncidents(prev => prev.map(inc => {
        if (inc.incident_id === selectedIncident.incident_id) {
          return { ...inc, status: "resolved" };
        }
        return inc;
      }));

      showToast(`Incident ${selectedIncident.incident_id} successfully closed and clean conclusion report archived.`);
      setClosureModalOpen(false);
      setSelectedIncident(null);
      fetchArchiveNotes();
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
    setFollowupNoteText("Preparing the shift handoff from the scene details...");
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
State: ${followupProgress} - Scheduled for ${followupDate}
Next Actions: ${followupNextActions}
Remarks: ${followupRemarks}`);
      }
    } catch (e) {
      console.error("Failed to generate follow-up note:", e);
      setFollowupNoteText(`=== SHIFT HANDOFF & FOLLOW-UP NOTE ===
Incident ID: ${selectedIncident.incident_id}`);
    } finally {
      setGeneratingFollowup(false);
    }
  };

  const submitIncidentFollowup = async () => {
    if (!selectedIncident) return;
    setSavingFollowup(true);

    try {
      if (simRunning && socket.current && socket.current.readyState === WebSocket.OPEN) {
        socket.current.send(JSON.stringify({
          type: "followup_incident",
          incident_id: selectedIncident.incident_id
        }));
      } else {
        const urls = getBackendUrls();
        const endpoint = urls.http.replace(/\/override$/, `/api/emergency/mark_followup/${selectedIncident.incident_id}`);
        await fetch(endpoint, { method: "POST" });
      }

      setIncidents(prev => prev.map(inc => {
        if (inc.incident_id === selectedIncident.incident_id) {
          return { ...inc, status: "followup" };
        }
        return inc;
      }));

      showToast(`Handoff logged. Incident ${selectedIncident.incident_id} flagged for shift follow-up on ${followupDate}.`);
      setFollowupModalOpen(false);
      setSelectedIncident(null);
      fetchArchiveNotes();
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
    setHandoffDeptNoteText("Preparing the department handoff from the scene details...");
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
Receiving Agency: ${handoffTargetDept}
Reason: ${handoffReason}
Remarks: ${handoffRemarks}`);
      }
    } catch (e) {
      console.error("Failed to generate department handoff:", e);
      setHandoffDeptNoteText(`=== TNFRS INTER-DEPARTMENTAL SCENE HANDOFF ===`);
    } finally {
      setGeneratingDeptHandoff(false);
    }
  };

  const submitIncidentDeptHandoff = async () => {
    if (!selectedIncident) return;
    setSavingDeptHandoff(true);

    try {
      if (simRunning && socket.current && socket.current.readyState === WebSocket.OPEN) {
        socket.current.send(JSON.stringify({
          type: "handed_over_incident",
          incident_id: selectedIncident.incident_id
        }));
      } else {
        const urls = getBackendUrls();
        const endpoint = urls.http.replace(/\/override$/, `/api/emergency/mark_handed_over/${selectedIncident.incident_id}`);
        await fetch(endpoint, { method: "POST" });
      }

      setIncidents(prev => prev.map(inc => {
        if (inc.incident_id === selectedIncident.incident_id) {
          return { ...inc, status: "handed_over" };
        }
        return inc;
      }));

      showToast(`Handoff complete. Incident ${selectedIncident.incident_id} control transferred to ${handoffTargetDept}.`);
      setHandoffDeptModalOpen(false);
      setSelectedIncident(null);
      fetchArchiveNotes();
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

  // Metrics Calculations
  const activeIncidentCount = incidents.filter(i => i.status !== "resolved").length;
  const availableUnitsCount = units.filter(u => u.available).length;
  const totalUnitsCount = units.length;
  const utilizationPct = totalUnitsCount > 0 ? Math.round(((totalUnitsCount - availableUnitsCount) / totalUnitsCount) * 100) : 0;

  return (
    <div className="app-shell flex h-screen bg-slate-50 text-slate-800 font-sans overflow-hidden antialiased">

      {/* Unified Left Sidebar */}
      <aside className="workspace-sidebar w-[380px] bg-white border-r border-slate-200 flex flex-col shrink-0 z-10 shadow-sm overflow-hidden">
        
        {/* Header Console Info (Firefighter theme branding) */}
        <div className="p-4 border-b border-slate-200 bg-white flex flex-col gap-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-9 h-9 rounded-xl bg-red-650 flex items-center justify-center text-white shadow-sm shadow-red-500/20">
                <Flame className="w-5 h-5 animate-pulse" />
              </div>
              <div className="text-left">
                <h1 className="text-sm font-black tracking-tight text-slate-900 leading-none">TNFRS Dispatch</h1>
                <span className="text-[8px] text-slate-400 font-mono tracking-wider uppercase">Chennai Control Room</span>
              </div>
            </div>
            <span className="text-[9px] font-mono font-bold flex items-center gap-1 bg-emerald-50 text-emerald-700 border border-emerald-100 px-2 py-0.5 rounded-full">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block animate-pulse"></span>
              ONLINE
            </span>
          </div>
          
          <div className="flex items-center justify-between text-[10px] text-slate-500 font-mono border-t border-slate-100 pt-2.5">
            <span className="flex items-center gap-1"><User className="w-3.5 h-3.5 text-slate-400" /> Disp: {dispatcherName}</span>
            <span className="font-bold text-slate-800">{activeIncidentCount} Active Alerts</span>
          </div>
        </div>

        {selectedIncident ? (
          
          /* Selected Incident Detail view */
          <div className="flex-1 flex flex-col overflow-hidden bg-white animate-fade-in">
            {/* Header / Back Action */}
            <div className="p-4 border-b border-slate-200 bg-slate-50/50 flex items-center justify-between shrink-0">
              <button
                onClick={() => setSelectedIncident(null)}
                className="text-[10px] text-slate-650 hover:text-slate-900 border border-slate-350 hover:border-slate-400 bg-white px-3 py-1.5 rounded-xl font-bold flex items-center gap-1 transition-all cursor-pointer shadow-sm active:scale-95"
              >
                ← Back to Console
              </button>
              <span className="text-[9px] bg-red-105 text-red-800 border border-red-200 px-2 py-0.5 rounded font-bold uppercase tracking-wide font-mono">
                {selectedIncident.incident_id}
              </span>
            </div>

            {/* Scrollable details */}
            <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-4 custom-scrollbar text-left">
              
              {/* Type and Location */}
              <div className="flex flex-col gap-0.5">
                <span className="text-[8px] font-bold text-slate-400 uppercase font-mono tracking-wider">Active Incident</span>
                <h3 className="font-extrabold text-base text-slate-905">{selectedIncident.type}</h3>
                <div className="flex justify-between items-center text-[10px] text-slate-505 font-mono mt-1">
                  <span className="flex items-center gap-1"><MapPin className="w-3 h-3 text-red-500" /> Lat: {selectedIncident.lat.toFixed(4)}, Lon: {selectedIncident.lon.toFixed(4)}</span>
                  <span className={`text-[8.5px] font-extrabold uppercase px-2 py-0.5 rounded font-mono ${selectedIncident.severity === 4 ? "bg-red-50 text-red-700 border border-red-100" : selectedIncident.severity === 3 ? "bg-amber-50 text-amber-700 border border-amber-100" : "bg-blue-50 text-blue-700 border border-blue-100"}`}>
                    Severity {selectedIncident.severity}
                  </span>
                </div>
              </div>

              {/* Dispatch recommendations */}
              <div className="border border-slate-200 rounded-xl p-3 bg-slate-50/50 flex flex-col gap-2.5 font-mono">
                <span className="text-[8px] font-bold text-slate-450 uppercase tracking-wide border-b border-slate-100 pb-1 flex items-center gap-1"><Cpu className="w-3 h-3 text-blue-505" /> Dispatch Recommendation</span>
                
                <div className="grid grid-cols-2 gap-3 mt-0.5">
                  <div>
                    <span className="text-[8px] text-slate-400 uppercase font-bold block">Assigned Appliance</span>
                    <span className="font-bold text-slate-800 text-xs flex items-center gap-1 mt-0.5">
                      <Truck className="w-3.5 h-3.5 text-slate-500" />
                      {selectedIncident.recommended_units?.join(", ") || "None"}
                    </span>
                  </div>
                  <div>
                    <span className="text-[8px] text-slate-400 uppercase font-bold block">Est. Response Time</span>
                    <span className="font-bold text-slate-800 text-xs flex items-center gap-1 mt-0.5">
                      <Clock className="w-3.5 h-3.5 text-slate-500" />
                      {selectedIncident.predicted_rt ? `${selectedIncident.predicted_rt} min` : "Calculating..."}
                    </span>
                  </div>
                </div>

                {selectedIncident.ci_lower && (
                  <div className="flex flex-col gap-1.5 mt-2 border-t border-slate-100 pt-2 text-[9px]">
                    <div className="flex justify-between text-slate-500">
                      <span>90% Confidence bounds:</span>
                      <span className="text-slate-850 font-bold">{selectedIncident.ci_lower} – {selectedIncident.ci_upper} min</span>
                    </div>
                    <div className="relative h-2 bg-slate-100 border border-slate-250 rounded-full flex items-center">
                      <div className="absolute h-full bg-blue-500/10 border-l border-r border-blue-400/40" style={{ left: "20%", right: "15%" }}></div>
                      <div className="absolute w-2 h-2 rounded-full bg-blue-600 shadow-sm" style={{ left: "55%" }}></div>
                    </div>
                  </div>
                )}
              </div>

              {/* Dispatch rationale */}
              <div className="bg-slate-50/55 border border-slate-200 p-3 rounded-xl">
                <span className="text-[8.5px] text-slate-400 uppercase font-bold font-mono tracking-wider flex items-center gap-1.5 mb-1.5">
                  <Cpu className="w-3.5 h-3.5 text-blue-500" /> Dispatch Rationale
                </span>
                <p className="text-[10px] text-slate-650 leading-relaxed font-mono italic">
                  {selectedIncident.reason ? `"${selectedIncident.reason.replace(/\[\w+\]\s*/g, "")}"` : "Optimized based on real-time availability, distances, and predictive model confidence thresholds."}
                </p>
                
                {/* Override Actions */}
                {selectedIncident.status === "escalated" ? (
                  <div className="flex gap-2 mt-3 font-mono">
                    <button
                      onClick={() => handleOverride(selectedIncident.incident_id, selectedIncident.recommended_units[0], selectedIncident.trigger_type)}
                      className="flex-1 py-2 px-3 border border-emerald-600 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-[10px] font-bold uppercase transition-colors cursor-pointer shadow-sm"
                    >
                      Approve Recommendation
                    </button>
                    <button
                      onClick={() => {
                        const altUnit = units.find(u => u.available)?.unit_id || "APP01";
                        handleOverride(selectedIncident.incident_id, altUnit, "MANUAL_OVERRIDE");
                      }}
                      className="flex-1 py-2 px-3 border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 rounded-xl text-[10px] font-bold uppercase transition-colors cursor-pointer shadow-sm"
                    >
                      Override Unit
                    </button>
                  </div>
                ) : (
                  <div className="mt-3 flex items-center justify-between text-[10px] font-mono border-t border-slate-100 pt-2.5">
                    <span className="text-slate-400 uppercase text-[8px] font-bold">Appliance Status</span>
                    <span className="bg-emerald-50 text-emerald-700 border border-emerald-100 font-bold px-2 py-0.5 rounded-lg text-[9px] uppercase">
                      DISPATCH COMMITTED
                    </span>
                  </div>
                )}
              </div>

              {/* Milestones timeline */}
              <div className="flex flex-col gap-2 bg-slate-50/20 border border-slate-200 rounded-xl p-3.5">
                <span className="text-[9px] font-bold uppercase tracking-wider text-slate-400 font-mono mb-2 block">Incident Timeline</span>
                <div className="flex flex-col relative pl-5 border-l border-slate-200 gap-4 font-mono text-[10px]">
                  {/* call handle */}
                  <div className="relative">
                    <span className="absolute -left-[25px] top-0.5 w-3.5 h-3.5 rounded-full bg-emerald-500 border border-white flex items-center justify-center text-white shadow shadow-emerald-400/20">
                      <CheckCircle2 className="w-2.5 h-2.5" />
                    </span>
                    <div>
                      <span className="text-[8px] bg-emerald-50 text-emerald-700 border border-emerald-100 font-bold px-1 py-0.2 rounded uppercase">COMPLETED</span>
                      <h4 className="font-bold text-slate-900 mt-0.5">Emergency Call Handling</h4>
                    </div>
                  </div>
                  {/* mobilization */}
                  <div className="relative">
                    <span className="absolute -left-[25px] top-0.5 w-3.5 h-3.5 rounded-full bg-emerald-500 border border-white flex items-center justify-center text-white shadow shadow-emerald-400/20">
                      <CheckCircle2 className="w-2.5 h-2.5" />
                    </span>
                    <div>
                      <span className="text-[8px] bg-emerald-50 text-emerald-700 border border-emerald-100 font-bold px-1 py-0.2 rounded uppercase">COMPLETED</span>
                      <h4 className="font-bold text-slate-900 mt-0.5">Station Turnout</h4>
                    </div>
                  </div>
                  {/* transit */}
                  <div className="relative">
                    <span className={`absolute -left-[25px] top-0.5 w-3.5 h-3.5 rounded-full border border-white flex items-center justify-center text-white shadow ${selectedIncident.status === "dispatched" || selectedIncident.status === "escalated" ? "bg-blue-500 animate-pulse" : "bg-emerald-500"}`}>
                      {selectedIncident.status === "dispatched" || selectedIncident.status === "escalated" ? <Activity className="w-2 animate-spin" /> : <CheckCircle2 className="w-2.5 h-2.5" />}
                    </span>
                    <div>
                      <span className={`text-[8px] border font-bold px-1 py-0.2 rounded uppercase ${selectedIncident.status === "dispatched" || selectedIncident.status === "escalated" ? "bg-blue-50 text-blue-700 border-blue-100" : "bg-emerald-50 text-emerald-700 border-emerald-100"}`}>
                        {selectedIncident.status === "dispatched" || selectedIncident.status === "escalated" ? "EN ROUTE" : "ARRIVED"}
                      </span>
                      <h4 className="font-bold text-slate-900 mt-0.5">Vehicle Transit ({selectedIncident.distance_km || 4.2} km)</h4>
                    </div>
                  </div>
                  {/* scene resolution */}
                  <div className="relative">
                    <span className={`absolute -left-[25px] top-0.5 w-3.5 h-3.5 rounded-full border border-white flex items-center justify-center ${selectedIncident.status === "resolved" ? "bg-emerald-500 text-white" : "bg-slate-200 text-slate-400"}`}>
                      <Calendar className="w-2 h-2" />
                    </span>
                    <div>
                      <span className={`text-[8px] border font-bold px-1 py-0.2 rounded uppercase ${selectedIncident.status === "resolved" ? "bg-emerald-50 text-emerald-700 border-emerald-100" : "bg-slate-100 text-slate-500 border-slate-200"}`}>
                        {selectedIncident.status === "resolved" ? "RESOLVED" : "ACTIVE"}
                      </span>
                      <h4 className={`font-bold mt-0.5 ${selectedIncident.status === "resolved" ? "text-slate-900" : "text-slate-450"}`}>Scene Mitigation & Closure</h4>
                    </div>
                  </div>
                </div>
              </div>

              {false && <>
              {/* Emergency Support Channels */}
              <div className="flex flex-col gap-2">
                <span className="text-[9px] font-bold uppercase tracking-wider text-slate-400 font-mono flex items-center gap-1"><Shield className="w-3.5 h-3.5 text-blue-500" /> Emergency Support Channels</span>
                <div className="flex flex-col gap-2">
                  {[
                    { id: "POLICE", label: "Police", icon: <Shield className="w-4 h-4" />, color: "blue" },
                    { id: "HAZMAT", label: "Hazmat", icon: <AlertOctagon className="w-4 h-4" />, color: "amber" },
                    { id: "MEDICAL TEAM", label: "Medical Team", icon: <HeartPulse className="w-4 h-4" />, color: "rose" },
                    { id: "FIRE SUPPORT", label: "Fire Support", icon: <Flame className="w-4 h-4" />, color: "slate" }
                  ].map(s => {
                    const isContacted = contactedServices[selectedIncident.incident_id]?.[s.id];
                    return (
                      <button
                        key={s.id}
                        onClick={() => openHandoffModal(s.id)}
                        className={`w-full p-3 rounded-xl border flex items-center justify-between text-left cursor-pointer transition-all hover:shadow-sm ${isContacted ? "bg-emerald-50 border-emerald-200 text-emerald-700" : s.color === "blue" ? "bg-blue-50 border-blue-100 text-blue-700 hover:bg-blue-100" : s.color === "amber" ? "bg-amber-50 border-amber-100 text-amber-700 hover:bg-amber-100" : s.color === "rose" ? "bg-rose-50 border-rose-100 text-rose-700 hover:bg-rose-100" : "bg-slate-900 border-slate-800 text-white hover:bg-slate-800"}`}
                      >
                        <div className="flex items-center gap-2 font-mono text-[10px] font-bold uppercase">
                          {s.icon}
                          <span>{s.label}</span>
                        </div>
                        <span className="text-[8px] font-mono font-bold uppercase">{isContacted ? "Contacted" : "Call"}</span>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Closure & Shift Handoff Forms Tabbed Panel */}
              <div className="border border-slate-200 rounded-xl p-3.5 bg-slate-50/20 flex flex-col gap-3">
                <span className="text-[9px] font-bold uppercase tracking-wider text-slate-400 font-mono border-b border-slate-200 pb-1 mb-1">Handoff & Closure Panel</span>

                {/* Form Tabs */}
                <div className="grid grid-cols-3 gap-1 p-1 bg-slate-100 rounded-xl font-mono text-[8px] font-bold">
                  <button
                    onClick={() => setClosureTab("final")}
                    className={`py-1.5 rounded-lg transition-all cursor-pointer ${
                      closureTab === "final" ? "bg-white text-slate-800 shadow-sm" : "text-slate-500 hover:text-slate-800"
                    }`}
                  >
                    RESOLVE
                  </button>
                  <button
                    onClick={() => setClosureTab("depthandoff")}
                    className={`py-1.5 rounded-lg transition-all cursor-pointer ${
                      closureTab === "depthandoff" ? "bg-blue-600 text-white shadow-sm" : "text-slate-500 hover:text-slate-800"
                    }`}
                  >
                    DEPT TRANSFER
                  </button>
                  <button
                    onClick={() => setClosureTab("followup")}
                    className={`py-1.5 rounded-lg transition-all cursor-pointer ${
                      closureTab === "followup" ? "bg-amber-500 text-white shadow-sm" : "text-slate-500 hover:text-slate-800"
                    }`}
                  >
                    SHIFT HANDOFF
                  </button>
                </div>

                <div className="flex flex-col gap-3 font-mono text-[10px] mt-1">
                  
                  {closureTab === "final" ? (
                    <>
                      {/* Water Used */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[8px] uppercase font-bold text-slate-500">Water/Foam Used (Liters)</label>
                        <input
                          type="number"
                          value={closureWaterUsed}
                          onChange={e => setClosureWaterUsed(e.target.value)}
                          className="bg-white border border-slate-200 rounded-xl px-3 py-1.5 text-xs text-slate-800 focus:outline-none focus:border-slate-400"
                        />
                      </div>

                      {/* Casualties */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[8px] uppercase font-bold text-slate-500">Confirmed Casualties</label>
                        <input
                          type="number"
                          value={closureCasualties}
                          onChange={e => setClosureCasualties(e.target.value)}
                          className="bg-white border border-slate-200 rounded-xl px-3 py-1.5 text-xs text-slate-800 focus:outline-none focus:border-slate-400"
                        />
                      </div>

                      {/* Damage */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[8px] uppercase font-bold text-slate-500">Estimated Property Damage (INR)</label>
                        <input
                          type="text"
                          value={closureDamage}
                          onChange={e => setClosureDamage(e.target.value)}
                          className="bg-white border border-slate-200 rounded-xl px-3 py-1.5 text-xs text-slate-800 focus:outline-none focus:border-slate-400"
                        />
                      </div>

                      {/* Cause */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[8px] uppercase font-bold text-slate-500">Probable Cause</label>
                        <select
                          value={closureCause}
                          onChange={e => setClosureCause(e.target.value)}
                          className="bg-white border border-slate-200 rounded-xl px-3 py-1.5 text-xs text-slate-800 focus:outline-none focus:border-slate-400 cursor-pointer"
                        >
                          <option value="Under Investigation">Under Investigation</option>
                          <option value="Electrical Short Circuit">Electrical Short Circuit</option>
                          <option value="Commercial Gas Leak">Commercial Gas Leak</option>
                          <option value="Accidental Arson / Ignition">Accidental Arson / Ignition</option>
                          <option value="Domestic Cooking Spark">Domestic Cooking Spark</option>
                        </select>
                      </div>

                      {/* Remarks */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[8px] uppercase font-bold text-slate-500">Officer Conclusion Remarks</label>
                        <textarea
                          value={closureRemarks}
                          onChange={e => setClosureRemarks(e.target.value)}
                          rows={3}
                          className="bg-white border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-800 focus:outline-none focus:border-slate-400 font-sans resize-none"
                        />
                      </div>

                      <button
                        onClick={generateClosureNote}
                        disabled={generatingClosure}
                        className="w-full mt-1.5 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-850 disabled:bg-slate-350 text-white font-bold text-[10px] uppercase transition-all flex items-center justify-center gap-1.5 cursor-pointer shadow-sm active:scale-97"
                      >
                        {generatingClosure ? (
                          <><Activity className="w-3.5 h-3.5 animate-spin" /> Compiling Closure Note...</>
                        ) : (
                          <><CheckCircle2 className="w-3.5 h-3.5" /> Submit Scene Closure</>
                        )}
                      </button>
                    </>
                  ) : closureTab === "depthandoff" ? (
                    <>
                      {/* Dept Target */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[8px] uppercase font-bold text-slate-500">Hand Control Over To</label>
                        <select
                          value={handoffTargetDept}
                          onChange={e => setHandoffTargetDept(e.target.value)}
                          className="bg-white border border-slate-200 rounded-xl px-3 py-1.5 text-xs text-slate-800 focus:outline-none focus:border-blue-400 cursor-pointer font-bold"
                        >
                          <option value="POLICE">Police Command (Traffic & Security)</option>
                          <option value="MEDICAL TEAM">Medical Team (Casualty Care)</option>
                          <option value="HAZMAT">Hazmat Command (Decontamination)</option>
                          <option value="CIVIL AUTHORITIES">Civil Authorities (Utilities & Safety)</option>
                        </select>
                      </div>

                      {/* Reason */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[8px] uppercase font-bold text-slate-500">Tasks Required of Receiving Agency</label>
                        <textarea
                          value={handoffReason}
                          onChange={e => setHandoffReason(e.target.value)}
                          rows={3}
                          className="bg-white border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-800 focus:outline-none focus:border-blue-400 font-sans resize-none"
                        />
                      </div>

                      {/* Transfer Remarks */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[8px] uppercase font-bold text-slate-500">Transfer Officer Remarks</label>
                        <textarea
                          value={handoffRemarks}
                          onChange={e => setHandoffRemarks(e.target.value)}
                          rows={2}
                          className="bg-white border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-800 focus:outline-none focus:border-blue-400 font-sans resize-none"
                        />
                      </div>

                      <button
                        onClick={generateDeptHandoffNote}
                        disabled={generatingDeptHandoff}
                        className="w-full mt-1.5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:bg-blue-350 text-white font-bold text-[10px] uppercase transition-all flex items-center justify-center gap-1.5 cursor-pointer shadow-sm active:scale-97"
                      >
                        {generatingDeptHandoff ? (
                          <><Activity className="w-3.5 h-3.5 animate-spin" /> Compiling Handoff Note...</>
                        ) : (
                          <><Shield className="w-3.5 h-3.5" /> Hand Over Scene</>
                        )}
                      </button>
                    </>
                  ) : (
                    <>
                      {/* Current Progress */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[8px] uppercase font-bold text-slate-500">Current Progress State</label>
                        <select
                          value={followupProgress}
                          onChange={e => setFollowupProgress(e.target.value)}
                          className="bg-white border border-slate-200 rounded-xl px-3 py-1.5 text-xs text-slate-800 focus:outline-none focus:border-amber-400 cursor-pointer font-bold"
                        >
                          <option value="Under Containment">Under Containment</option>
                          <option value="Smoldering / Hotspots Active">Smoldering / Hotspots Active</option>
                          <option value="Perimeter Security Established">Perimeter Security Established</option>
                          <option value="Investigation Pending">Investigation Pending</option>
                        </select>
                      </div>

                      {/* Scheduled Date */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[8px] uppercase font-bold text-slate-500">Follow-up Date</label>
                        <input
                          type="date"
                          value={followupDate}
                          onChange={e => setFollowupDate(e.target.value)}
                          className="bg-white border border-slate-200 rounded-xl px-3 py-1.5 text-xs text-slate-800 focus:outline-none focus:border-amber-400"
                        />
                      </div>

                      {/* Tomorrow Actions */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[8px] uppercase font-bold text-slate-500">Scheduled Actions Required</label>
                        <textarea
                          value={followupNextActions}
                          onChange={e => setFollowupNextActions(e.target.value)}
                          rows={2}
                          className="bg-white border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-800 focus:outline-none focus:border-amber-400 font-sans resize-none"
                        />
                      </div>

                      {/* Handoff remarks */}
                      <div className="flex flex-col gap-1">
                        <label className="text-[8px] uppercase font-bold text-slate-500">Handoff Officer Notes</label>
                        <textarea
                          value={followupRemarks}
                          onChange={e => setFollowupRemarks(e.target.value)}
                          rows={2}
                          className="bg-white border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-800 focus:outline-none focus:border-amber-400 font-sans resize-none"
                        />
                      </div>

                      <button
                        onClick={generateFollowupNote}
                        disabled={generatingFollowup}
                        className="w-full mt-1.5 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-600 disabled:bg-amber-350 text-white font-bold text-[10px] uppercase transition-all flex items-center justify-center gap-1.5 cursor-pointer shadow-sm active:scale-97"
                      >
                        {generatingFollowup ? (
                          <><Activity className="w-3.5 h-3.5 animate-spin" /> Compiling Handoff Note...</>
                        ) : (
                          <><Calendar className="w-3.5 h-3.5" /> Log Shift Handoff</>
                        )}
                      </button>
                    </>
                  )}

                </div>
              </div>

              </>}

            </div>
          </div>

        ) : (
          
          /* Main view: Tabbed lists and settings */
          <div className="flex-1 flex flex-col overflow-hidden">
            
            {/* Simple white sub-sidebar header */}
            <div className="px-4 py-2 bg-slate-50 border-b border-slate-200 flex justify-between items-center text-xs font-mono font-bold">
              <span className="text-slate-500 uppercase text-[9px]">Console Tabs</span>
              <span className="text-slate-800 capitalize text-[9px]">{activeSidebarTab} Active</span>
            </div>

            {/* Light Navigation tabs inside Left Sidebar */}
            <div className="grid grid-cols-3 border-b border-slate-200 bg-white text-[9px] font-mono font-bold uppercase shrink-0">
              {[
                { id: "map", label: "Console", icon: <MapIcon className="w-4 h-4" /> },
                { id: "fleet", label: "Fleet", icon: <Truck className="w-4 h-4" /> },
                { id: "settings", label: "Settings", icon: <Settings className="w-4 h-4" /> }
              ].map(t => (
                <button
                  key={t.id}
                  onClick={() => setActiveSidebarTab(t.id)}
                  className={`py-2.5 flex flex-col items-center justify-center gap-1 border-b-2 transition-all cursor-pointer ${
                    activeSidebarTab === t.id
                      ? "text-slate-900 border-slate-900 bg-slate-50"
                      : "text-slate-400 border-transparent hover:text-slate-700 hover:bg-slate-50/50"
                  }`}
                >
                  {t.icon}
                  <span className="text-[7.5px] scale-95">{t.label}</span>
                </button>
              ))}
            </div>

            {/* Scrollable list contents based on selected tab */}
            <div className="flex-1 overflow-y-auto p-4 bg-slate-50/30 custom-scrollbar flex flex-col gap-3">
              
              {/* Tab Content: MAP CONSOLE */}
              {activeSidebarTab === "map" && (
                <>
                  <div className="flex justify-between items-center text-[10px] font-mono text-slate-450 border-b border-slate-100 pb-1 mb-1 text-left">
                    <span>ACTIVE EMERGENCY SCENES</span>
                    <span>{incidents.filter(i => i.status !== "resolved").length} REPORTED</span>
                  </div>
                  
                  {incidents.filter(i => i.status !== "resolved").length === 0 ? (
                    <div className="text-center py-16 text-slate-400 flex flex-col items-center gap-3 bg-white border border-slate-200 rounded-2xl p-6">
                      <div className="w-12 h-12 rounded-full border border-slate-200 bg-slate-50 flex items-center justify-center text-slate-350">
                        <Activity className="w-5 h-5" />
                      </div>
                      <p className="font-mono uppercase text-[9px] font-bold tracking-wider text-slate-500 leading-normal">
                        No active emergencies<br/>reported on shift
                      </p>
                    </div>
                  ) : (
                    incidents.filter(i => i.status !== "resolved").map(inc => {
                      let badgeColor = "bg-slate-150 text-slate-700 border-slate-250";
                      let borderLeft = "border-l-4 border-slate-400 shadow-sm";

                      if (inc.severity === 4) {
                        badgeColor = "bg-red-50 text-red-700 border border-red-100";
                        borderLeft = "border-l-4 border-red-500 shadow-sm";
                      } else if (inc.severity === 3) {
                        badgeColor = "bg-amber-50 text-amber-800 border border-amber-100";
                        borderLeft = "border-l-4 border-amber-500 shadow-sm";
                      } else if (inc.severity === 2) {
                        badgeColor = "bg-blue-50 text-blue-700 border border-blue-100";
                        borderLeft = "border-l-4 border-blue-500 shadow-sm";
                      }

                      return (
                        <div
                          key={inc.incident_id}
                          onClick={() => setSelectedIncident(inc)}
                          className={`p-3 bg-white border border-slate-200 rounded-xl text-left cursor-pointer transition-all duration-150 flex flex-col gap-2 hover:bg-slate-50 ${borderLeft}`}
                        >
                          <div className="flex justify-between items-start">
                            <span className="text-xs font-extrabold text-slate-900 tracking-tight">{inc.type}</span>
                            <span className={`text-[8px] font-black uppercase px-2 py-0.5 rounded font-mono border ${badgeColor}`}>
                              SEV {inc.severity}
                            </span>
                          </div>

                          <div className="flex items-center justify-between text-[9px] text-slate-400 font-mono pt-1 border-t border-slate-100/50">
                            <span>ID: {inc.incident_id}</span>
                            <span className={`capitalize font-bold flex items-center gap-1 ${
                                 inc.status === "followup" ? "text-violet-600 animate-pulse" :
                                 inc.status === "handed_over" ? "text-indigo-650 font-black animate-pulse" :
                                 inc.status === "escalated" ? "text-amber-605 font-black animate-bounce" :
                                 inc.status === "dispatched" ? "text-emerald-600" : "text-blue-500"
                              }`}>
                               <span className={`w-1.5 h-1.5 rounded-full inline-block ${
                                   inc.status === "followup" ? "bg-violet-500" :
                                   inc.status === "handed_over" ? "bg-indigo-500" :
                                   inc.status === "escalated" ? "bg-amber-500" :
                                   inc.status === "dispatched" ? "bg-emerald-500" : "bg-blue-500"
                                 }`}></span>
                              {inc.status === "followup" ? "Shift Follow-Up" : 
                               inc.status === "handed_over" ? "Dept Transferred" : 
                               inc.status}
                            </span>
                          </div>
                        </div>
                      );
                    })
                  )}
                </>
              )}

              {/* Tab Content: FLEET MONITOR */}
              {activeSidebarTab === "fleet" && (
                <>
                  <div className="flex items-center justify-between text-[10px] font-mono text-slate-450 border-b border-slate-100 pb-1 mb-1">
                    <span className="uppercase">Appliance Fleet Status</span>
                    <span>{availableUnitsCount} / {totalUnitsCount || 20} Ready</span>
                  </div>

                  <div className="flex items-center gap-2 px-3 py-2 bg-white border border-slate-200 rounded-xl shadow-inner font-mono text-[10px]">
                    <label className="flex items-center gap-2 text-slate-600 cursor-pointer select-none">
                      <input
                        type="checkbox"
                        checked={filterAvailableOnly}
                        onChange={e => setFilterAvailableOnly(e.target.checked)}
                        className="accent-slate-800 w-3.5 h-3.5 border-slate-350 rounded cursor-pointer"
                      />
                      <span>Show Available Appliances Only</span>
                    </label>
                  </div>

                  <div className="flex flex-col gap-2 custom-scrollbar">
                    {units.length === 0 ? (
                      <div className="text-center py-12 text-slate-400 bg-white border border-slate-200 rounded-xl">
                        <Truck className="w-6 h-6 mx-auto mb-2 text-slate-350" />
                        <p className="font-mono text-[9px] uppercase font-bold tracking-wider">No Fleet Data Received</p>
                      </div>
                    ) : (
                      units
                        .filter(u => !filterAvailableOnly || u.available)
                        .map(u => (
                          <div
                            key={u.unit_id}
                            className="p-3 bg-white border border-slate-200 rounded-xl flex items-center justify-between hover:bg-slate-50/60 shadow-sm text-left transition-all"
                          >
                            <div className="flex items-center gap-3">
                              <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-[10px] font-mono font-bold border ${u.available
                                  ? "bg-slate-800 border-slate-700 text-white shadow-sm"
                                  : "bg-slate-100 border-slate-200 text-slate-400"
                                }`}>
                                {u.unit_id.replace("APP", "")}
                              </div>
                              <div>
                                <p className="text-xs font-bold text-slate-900 leading-normal">{u.appliance_type}</p>
                                <p className="text-[8px] text-slate-400 font-mono uppercase tracking-wide">{u.station_id} STATION</p>
                              </div>
                            </div>

                            <span className={`text-[8.5px] font-bold font-mono px-2 py-0.5 rounded-full border ${u.available
                                ? "bg-emerald-50 text-emerald-700 border-emerald-100"
                                : "bg-slate-50 text-slate-450 border-slate-200"
                              }`}>
                              {u.available ? "READY" : `BUSY (${u.eta_return}m)`}
                            </span>
                          </div>
                        ))
                    )}
                  </div>
                </>
              )}

              {/* Tab Content: STRATEGIC PLANNING */}
              {activeSidebarTab === "strategic" && (
                <div className="flex flex-col gap-3 font-mono">
                  
                  {/* Strategic Subnav tabs */}
                  <div className="flex border border-slate-250 bg-white rounded-xl text-[8.5px] font-bold uppercase shrink-0 overflow-hidden">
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
                        className={`flex-1 py-2 flex flex-col items-center justify-center gap-0.5 transition-colors cursor-pointer border-r border-slate-200 last:border-r-0 ${strategicTab === t.id
                            ? "text-blue-700 bg-slate-50 font-extrabold"
                            : "text-slate-400 hover:text-slate-700"
                          }`}
                      >
                        {t.icon}
                        <span className="scale-95">{t.label}</span>
                      </button>
                    ))}
                  </div>

                  {/* Run / Layers Controls */}
                  <div className="bg-white border border-slate-200 rounded-xl p-3 flex flex-col gap-3 shadow-sm text-left">
                    <button
                      onClick={runStrategicOptimization}
                      disabled={strategicRunning}
                      className="w-full py-2.5 rounded-xl bg-slate-900 hover:bg-slate-850 disabled:bg-slate-350 text-white font-bold text-xs uppercase tracking-wide transition-colors flex items-center justify-center gap-2 cursor-pointer shadow-sm active:scale-97"
                    >
                      {strategicRunning
                        ? <><Activity className="w-3.5 h-3.5 animate-spin" /> Running GGDO Optimization...</>
                        : <><Zap className="w-3.5 h-3.5" /> Run Strategic Optimization</>}
                    </button>

                    <div className="flex flex-col gap-2 border-t border-slate-100 pt-3 text-[10px]">
                      <span className="text-slate-400 uppercase font-bold text-[8px] tracking-wide mb-0.5 block">Strategic Map Layers</span>
                      {[
                        { label: "Predictive Heatmap", state: showHeatmap, set: setShowHeatmap, color: "text-emerald-700" },
                        { label: "Proposed Candidate Stations", state: showCandidates, set: setShowCandidates, color: "text-blue-700" },
                        { label: "Hazard Zones Heatmap", state: showHazards, set: setShowHazards, color: "text-red-700" },
                      ].map(({ label, state, set, color }) => (
                        <label key={label} className="flex items-center justify-between cursor-pointer select-none">
                          <span className={`font-bold ${color}`}>{label}</span>
                          <input
                            type="checkbox"
                            checked={state}
                            onChange={e => set(e.target.checked)}
                            className="accent-slate-900 w-3.5 h-3.5 border-slate-300 rounded cursor-pointer"
                          />
                        </label>
                      ))}
                    </div>
                  </div>

                  {/* Strategic Sub-Tab Contents */}
                  <div className="flex-1 overflow-y-auto">
                    {strategicTab === "overview" && (
                      <div className="flex flex-col gap-3 text-left">
                        {!strategicResult && strategicStatus && (
                          <div className="bg-blue-50/50 border border-blue-100 rounded-xl p-3 text-[10px]">
                            <p className="font-bold mb-1.5 text-blue-800 border-b border-blue-100 pb-1">Current State (Existing Stations)</p>
                            <div className="flex justify-between mt-1"><span>Coverage</span><span className="font-black text-slate-800">{strategicStatus.current_coverage?.coverage_pct ?? "—"}%</span></div>
                            <div className="flex justify-between mt-1"><span>Avg Response</span><span className="font-black text-slate-800">{strategicStatus.current_coverage?.avg_response_time_min ?? "—"} min</span></div>
                            <div className="flex justify-between mt-1"><span>Stations</span><span className="font-black text-slate-800">{strategicStatus.current_coverage?.station_count ?? 20}</span></div>
                            <p className="text-blue-600 mt-2.5 text-[8.5px] italic leading-normal">Calculated using Graph Grammar Dijkstra Optimization. Run optimization to see proposed station candidates.</p>
                          </div>
                        )}

                        {strategicResult && (
                          <>
                            {/* Before / After comparison */}
                            <div className="grid grid-cols-2 gap-2 text-[9px] font-mono">
                              <div className="bg-slate-50 border border-slate-200 rounded-xl p-3 flex flex-col gap-1.5">
                                <span className="text-[8px] font-black uppercase text-slate-400 border-b border-slate-100 pb-1">BEFORE</span>
                                <div className="flex justify-between"><span className="text-slate-500">Coverage</span><span className="font-bold text-slate-800">{strategicResult.before_metrics?.coverage_pct}%</span></div>
                                <div className="flex justify-between"><span className="text-slate-505">Avg RT</span><span className="font-bold text-slate-800">{strategicResult.before_metrics?.avg_response_time_min}m</span></div>
                                <div className="flex justify-between"><span className="text-slate-550">Stations</span><span className="font-bold text-slate-800">{strategicResult.before_metrics?.station_count}</span></div>
                              </div>
                              <div className="bg-blue-50 border border-blue-200 rounded-xl p-3 flex flex-col gap-1.5">
                                <span className="text-[8px] font-black uppercase text-blue-700 border-b border-blue-200 pb-1">AFTER</span>
                                <div className="flex justify-between"><span className="text-blue-605 font-bold">Coverage</span><span className="font-extrabold text-blue-800">{strategicResult.after_metrics?.coverage_pct}%</span></div>
                                <div className="flex justify-between"><span className="text-blue-605 font-bold">Avg RT</span><span className="font-extrabold text-blue-800">{strategicResult.after_metrics?.avg_response_time_min}m</span></div>
                                <div className="flex justify-between"><span className="text-blue-605 font-bold">Stations</span><span className="font-extrabold text-blue-800">{strategicResult.after_metrics?.station_count}</span></div>
                              </div>
                            </div>

                            {/* Improvement banner */}
                            <div className="bg-emerald-50 border border-emerald-100 rounded-xl p-3 text-[10px] font-mono flex flex-col gap-1">
                              <span className="text-emerald-700 font-black uppercase text-[8px] tracking-wide mb-1 border-b border-emerald-100 pb-0.5">Optimized Gains</span>
                              <div className="flex justify-between mt-0.5"><span className="text-emerald-600">Stations Added</span><span className="font-bold text-emerald-800">+{strategicResult.comparison?.improvement?.stations_added}</span></div>
                              <div className="flex justify-between"><span className="text-emerald-600">Coverage Gained</span><span className="font-bold text-emerald-800">+{strategicResult.comparison?.improvement?.coverage_pct_gained}%</span></div>
                              <div className="flex justify-between"><span className="text-emerald-600">Newly Covered Pop.</span><span className="font-bold text-emerald-800">{(strategicResult.comparison?.improvement?.population_newly_covered || 0).toLocaleString()}</span></div>
                              <div className="flex justify-between"><span className="text-emerald-650">RT Reduction</span><span className="font-bold text-emerald-800">{strategicResult.comparison?.improvement?.avg_rt_improvement_min} min</span></div>
                            </div>

                            {/* Candidates */}
                            <div className="flex flex-col gap-1.5 mt-2">
                              <span className="text-[8px] font-black uppercase text-slate-400 font-mono">Proposed Candidate Locations ({strategicResult.candidates?.length})</span>
                              {(strategicResult.candidates || []).map(c => (
                                <div key={c.station_id} className="bg-white border border-slate-200 rounded-xl p-3 text-[10px] font-mono flex flex-col gap-0.5 shadow-sm">
                                  <div className="flex justify-between font-bold text-blue-700">
                                    <span>{c.station_id}</span>
                                    <span className="text-[8px] bg-blue-50 px-1 py-0.2 rounded border border-blue-100">PROPOSED</span>
                                  </div>
                                  <span className="text-slate-800 font-sans mt-0.5">{c.name}</span>
                                  <span className="text-slate-400 text-[9px] mt-1">{c.district} · {c.latitude.toFixed(4)}, {c.longitude.toFixed(4)}</span>
                                </div>
                              ))}
                            </div>
                          </>
                        )}

                        {!strategicResult && !strategicStatus && (
                          <div className="text-center py-12 text-slate-400 bg-white border border-slate-200 rounded-xl">
                            <Building2 className="w-8 h-8 mx-auto mb-2 text-slate-350" />
                            <p className="uppercase font-bold">Run optimization to begin</p>
                          </div>
                        )}
                      </div>
                    )}

                    {strategicTab === "districts" && <DistrictTable />}
                    {strategicTab === "stations" && <StationTable />}
                    {strategicTab === "gaps" && <GapsPanel />}
                    {strategicTab === "log" && <IterationLog log={strategicResult?.iteration_log || []} />}
                  </div>

                </div>
              )}

              {/* Tab Content: EMERGENCY LOGS ARCHIVE */}
              {activeSidebarTab === "archive" && (
                <div className="flex flex-col gap-3 font-mono">
                  <div className="flex items-center justify-between text-[10px] font-mono text-slate-450 border-b border-slate-100 pb-1 mb-1 text-left">
                    <span className="uppercase">Archived Emergency Notes</span>
                    <button
                      onClick={fetchArchiveNotes}
                      disabled={loadingArchive}
                      className="text-slate-505 hover:text-slate-900 transition-colors p-1 cursor-pointer"
                      title="Refresh archive"
                    >
                      <RefreshCw className={`w-3.5 h-3.5 ${loadingArchive ? "animate-spin" : ""}`} />
                    </button>
                  </div>

                  {/* Split List & Detail layout */}
                  {selectedArchiveNote ? (
                    <div className="bg-white border border-slate-250 rounded-xl p-3 flex flex-col gap-2.5 text-left animate-fade-in">
                      <div className="flex justify-between items-start border-b border-slate-100 pb-2">
                        <div>
                          <div className="flex items-center gap-1.5">
                            <span className="text-[8px] bg-slate-900 text-white font-extrabold px-1.5 py-0.2 rounded font-mono">
                              {selectedArchiveNote.category === "clean_closure" ? "CLOSURE REPORT" :
                               selectedArchiveNote.category === "unresolved_followup" ? "SHIFT HANDOFF" :
                               selectedArchiveNote.category === "dept_handoff" ? "DEPT TRANS" : "ON-GROUND"}
                            </span>
                            {selectedArchiveNote.service_name && (
                              <span className="text-[8px] bg-blue-50 text-blue-700 border border-blue-100 font-extrabold px-1.5 py-0.2 rounded">
                                {selectedArchiveNote.service_name}
                              </span>
                            )}
                          </div>
                          <span className="text-[10px] font-bold text-slate-900 block mt-1">Incident: {selectedArchiveNote.incident_id}</span>
                        </div>
                        <button
                          onClick={() => setSelectedArchiveNote(null)}
                          className="text-[9px] text-slate-505 hover:text-slate-900 border border-slate-200 bg-slate-50 px-2 py-0.8 rounded hover:scale-105 active:scale-95 transition-all cursor-pointer font-bold"
                        >
                          Close Detail
                        </button>
                      </div>

                      <div className="text-[9px] text-slate-400">Date Logged: {selectedArchiveNote.timestamp}</div>
                      
                      <div className="bg-slate-50 border border-slate-200 rounded-xl p-3 font-mono text-[9px] leading-relaxed text-slate-700 whitespace-pre-wrap max-h-[300px] overflow-y-auto custom-scrollbar">
                        {selectedArchiveNote.note_text}
                      </div>
                    </div>
                  ) : null}

                  {/* List View */}
                  <div className="flex flex-col gap-2 max-h-[360px] overflow-y-auto custom-scrollbar">
                    {loadingArchive ? (
                      <p className="text-slate-400 text-[10px] py-12 text-center">Loading archived reports...</p>
                    ) : archiveNotes.length === 0 ? (
                      <div className="text-center py-12 text-slate-400 bg-white border border-slate-200 rounded-xl p-6">
                        <FileText className="w-6 h-6 mx-auto mb-2 text-slate-300" />
                        <p className="font-mono text-[9px] uppercase font-bold tracking-wider leading-normal">No Archived Emergency Reports</p>
                      </div>
                    ) : (
                      archiveNotes.map((note, idx) => {
                        let catName = "Support Alert";
                        let catBg = "bg-slate-100 text-slate-700 border-slate-200";
                        if (note.category === "clean_closure") {
                          catName = "Closure Report";
                          catBg = "bg-slate-900 text-white border-slate-900";
                        } else if (note.category === "unresolved_followup") {
                          catName = "Shift Follow-up";
                          catBg = "bg-amber-50 text-amber-700 border-amber-100";
                        } else if (note.category === "dept_handoff") {
                          catName = `Handoff to ${note.service_name || "Agency"}`;
                          catBg = "bg-blue-50 text-blue-700 border-blue-100";
                        }

                        return (
                          <div
                            key={idx}
                            onClick={() => setSelectedArchiveNote(note)}
                            className={`p-3 bg-white border rounded-xl hover:bg-slate-50 cursor-pointer text-left transition-all ${
                              selectedArchiveNote === note ? "border-slate-805 shadow-sm bg-slate-50/50" : "border-slate-200"
                            }`}
                          >
                            <div className="flex justify-between items-start mb-1">
                              <span className="text-[10px] font-black text-slate-900">{note.incident_id}</span>
                              <span className={`text-[8px] font-bold uppercase px-1.5 py-0.2 rounded border ${catBg}`}>
                                {catName}
                              </span>
                            </div>
                            <p className="text-[10px] text-slate-500 truncate mt-1">
                              {note.note_text.substring(0, 100).replace(/[-=*\n]/g, " ")}...
                            </p>
                            <div className="flex justify-between items-center text-[8px] text-slate-400 border-t border-slate-100 pt-1.5 mt-2">
                              <span>Log: {note.timestamp.split(" ")[0]}</span>
                              <span>Time: {note.timestamp.split(" ")[1] || ""}</span>
                            </div>
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>
              )}

              {/* Tab Content: SYSTEM CONFIG & SETTINGS */}
              {activeSidebarTab === "settings" && (
                <div className="flex flex-col gap-4 text-left font-mono">
                  
                  {/* Settings section */}
                  <div className="bg-white border border-slate-200 rounded-xl p-4 flex flex-col gap-3.5 shadow-sm">
                    <span className="text-[9px] font-bold uppercase tracking-wider text-slate-400 border-b border-slate-105 pb-1.5 block">Dispatcher Settings</span>

                    <div className="flex flex-col gap-1.5 text-left">
                      <label className="text-[8.5px] uppercase font-bold tracking-wider text-slate-500">Dispatcher Name</label>
                      <input
                        type="text"
                        value={dispatcherName}
                        onChange={e => setDispatcherName(e.target.value)}
                        className="w-full bg-slate-50 border border-slate-250 rounded-xl px-3.5 py-2 text-xs text-slate-800 focus:outline-none focus:border-slate-400 font-sans shadow-inner"
                      />
                    </div>

                    <div className="flex flex-col gap-1.5 text-left mt-1.5">
                      <label className="text-[8.5px] uppercase font-bold tracking-wider text-slate-505">Simulation Scenario</label>
                      <select
                        value={scenario}
                        onChange={e => setScenario(e.target.value)}
                        disabled={simRunning}
                        className="w-full bg-slate-50 border border-slate-255 rounded-xl px-3.5 py-2 text-xs text-slate-850 focus:outline-none focus:border-slate-400 font-sans cursor-pointer font-bold"
                      >
                        <option value="normal">Normal Shift</option>
                        <option value="surge">Concurrent Surge (5+ simultaneous)</option>
                        <option value="cyclone">Cyclone Scenario (Degraded Roads)</option>
                      </select>
                    </div>

                    <button
                      onClick={startSimulation}
                      className={`w-full py-2.5 rounded-xl border tracking-wide uppercase text-xs font-bold transition-all duration-200 cursor-pointer shadow-sm active:scale-97 ${simRunning
                          ? "bg-slate-100 hover:bg-slate-200 text-slate-700 border-slate-350"
                          : "bg-blue-600 hover:bg-blue-700 text-white border-blue-500 shadow-blue-100"
                        }`}
                    >
                      {simRunning ? "Restart Simulation" : "Trigger Simulation"}
                    </button>
                  </div>

                  {/* Simulation details panel */}
                  <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm text-[10px] text-slate-505 flex flex-col gap-2.5">
                    <span className="text-[9px] font-bold uppercase tracking-wider text-slate-400 border-b border-slate-100 pb-1.5 block">Simulation Status</span>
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
                      <span className="text-emerald-700 font-bold bg-emerald-50 border border-emerald-100 px-2 py-0.2 rounded">ESTABLISHED</span>
                    </div>
                  </div>

                  {/* Collapsible Dispatch Overrides Audit Log */}
                  <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
                    <button
                      onClick={() => setAuditLogExpanded(!auditLogExpanded)}
                      className="w-full px-4 py-3 bg-slate-50 flex items-center justify-between border-b border-slate-200 cursor-pointer hover:bg-slate-100 transition-colors"
                    >
                      <span className="font-extrabold text-xs uppercase text-slate-800 flex items-center gap-1.5">
                        <ShieldAlert className="w-4 h-4 text-amber-500" />
                        Dispatch Overrides Log
                      </span>
                      {auditLogExpanded ? <ChevronUp className="w-4 h-4 text-slate-505" /> : <ChevronDown className="w-4 h-4 text-slate-505" />}
                    </button>

                    {auditLogExpanded && (
                      <div className="p-4 flex flex-col gap-2.5 max-h-[300px] overflow-y-auto custom-scrollbar animate-fade-in">
                        {overridesLog.length === 0 ? (
                          <div className="text-center py-8 text-[9px] text-slate-450 uppercase font-bold tracking-wider">
                            NO OVERRIDES RECORDED
                          </div>
                        ) : (
                          overridesLog.map((log, idx) => (
                            <div key={idx} className="p-3 bg-slate-50 border border-slate-200 rounded-xl flex flex-col gap-1.5 text-left text-[10px] shadow-sm">
                              <div className="flex justify-between items-center text-[8px] text-slate-400 border-b border-slate-200/50 pb-1.5">
                                <span className="font-extrabold text-slate-755">{log.approved_by}</span>
                                <span>{log.timestamp}</span>
                              </div>
                              <p className="text-[10px] text-slate-650 leading-relaxed font-sans">
                                Incident <strong className="text-slate-800 font-mono text-[9px]">{log.incident_id}</strong> overridden to appliance <strong className="text-slate-800 font-mono text-[9px]">{log.dispatcher_decision}</strong>.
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
                    )}
                  </div>

                </div>
              )}

            </div>
          </div>
        )}
      </aside>

      {/* Main Operations Map Space */}
      <main className="operations-main flex-1 flex flex-col relative h-full">

        {/* Floating Top Map Toolbar */}
        <header className="map-toolbar absolute top-4 left-4 right-4 h-14 bg-white/95 border border-slate-200/80 rounded-2xl flex items-center justify-between px-6 z-10 shadow-sm shrink-0">
          <div className="flex items-center gap-2">
            <Server className="w-4 h-4 text-emerald-500" />
            <span className="text-[9px] font-bold uppercase tracking-wider text-slate-505 font-mono">Connection Status:</span>
            <span className="text-emerald-700 font-mono font-bold text-[9px] flex items-center gap-1 bg-emerald-50 border border-emerald-100 px-2.5 py-0.5 rounded-full">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block animate-pulse"></span>
              API ONLINE
            </span>
          </div>

          <div className="flex items-center gap-3">
            {simRunning && (
              <div className="flex items-center gap-2 bg-slate-900 border border-slate-850 text-white px-3 py-1 rounded-xl shadow font-mono text-[10px] font-bold tracking-wider">
                <Clock className="w-3.5 h-3.5 text-blue-400" />
                {formatClock(clockTime)}
              </div>
            )}

            <span className="text-[9.5px] font-mono font-bold bg-slate-100 text-slate-800 border border-slate-250 px-3 py-1.5 rounded-xl uppercase">
              Scenario: {scenario}
            </span>
          </div>
        </header>

        {/* Map Canvas */}
        <div ref={mapContainer} className="map-canvas flex-1 h-full w-full" />

        {/* Floating General Metrics HUD (floating at bottom of map) */}
        <div className="absolute bottom-6 left-6 right-6 bg-white border border-slate-200 rounded-2xl shadow-lg p-3.5 max-w-4xl mx-auto z-10 grid grid-cols-2 md:grid-cols-4 gap-3.5 transition-all duration-200 text-left">
          
          <div className="p-2.5 bg-slate-50/50 border border-slate-100 rounded-xl flex flex-col font-mono">
            <span className="text-[8px] text-slate-400 font-bold uppercase tracking-wide">Fleet Utilization</span>
            <div className="flex items-baseline justify-between mt-1">
              <span className="text-lg font-black text-slate-900">{utilizationPct}%</span>
              <span className="text-[8px] font-bold text-slate-505">Active</span>
            </div>
            <div className="h-1.5 bg-slate-200 rounded-full mt-2 overflow-hidden">
              <div className="h-full bg-slate-900 transition-all duration-300" style={{ width: `${utilizationPct}%` }}></div>
            </div>
          </div>

          <div className="p-2.5 bg-slate-50/50 border border-slate-100 rounded-xl flex flex-col font-mono">
            <span className="text-[8px] text-slate-400 font-bold uppercase tracking-wide">Available Fleet</span>
            <div className="flex items-baseline justify-between mt-1">
              <span className="text-lg font-black text-slate-900">{availableUnitsCount} / {totalUnitsCount || 20}</span>
              <span className="text-[8px] font-bold text-emerald-600">Ready</span>
            </div>
            <div className="h-1.5 bg-slate-250 rounded-full mt-2 overflow-hidden">
              <div className="h-full bg-emerald-500" style={{ width: totalUnitsCount > 0 ? `${(availableUnitsCount / totalUnitsCount) * 100}%` : "0%" }}></div>
            </div>
          </div>

          <div className="p-2.5 bg-slate-50/50 border border-slate-100 rounded-xl flex flex-col font-mono">
            <span className="text-[8px] text-slate-400 font-bold uppercase tracking-wide">Road Congestion</span>
            <div className="flex items-baseline justify-between mt-1">
              <span className="text-lg font-black text-slate-900">
                {scenario === "cyclone" ? "+80%" : scenario === "surge" ? "+60%" : "Normal"}
              </span>
              <span className="text-[8px] font-bold text-slate-505">Traffic</span>
            </div>
            <div className="h-1.5 bg-slate-250 rounded-full mt-2 overflow-hidden">
              <div className="h-full bg-blue-500" style={{ width: scenario === "cyclone" ? "80%" : scenario === "surge" ? "60%" : "20%" }}></div>
            </div>
          </div>

          <div className="p-2.5 bg-slate-50/50 border border-slate-100 rounded-xl flex flex-col font-mono">
            <span className="text-[8px] text-slate-400 font-bold uppercase tracking-wide">Operational Logs</span>
            <div className="flex items-baseline justify-between mt-1">
              <span className="text-lg font-black text-slate-900">{overridesLog.length}</span>
              <span className="text-[8px] font-bold text-amber-600">Overrides</span>
            </div>
            <div className="flex gap-1.5 mt-2.5">
              {[...Array(5)].map((_, i) => (
                <span key={i} className={`h-1.5 flex-1 rounded-full ${i < overridesLog.length ? "bg-amber-500" : "bg-slate-200"}`}></span>
              ))}
            </div>
          </div>

        </div>
      </main>

      {/* Right-side response workflow */}
      <aside className="w-[300px] bg-white border-l border-slate-200 flex flex-col shrink-0 z-10 shadow-sm">
        <div className="p-4 border-b border-slate-200">
          <div className="flex items-center justify-between">
            <span className="text-[9px] font-black uppercase tracking-wider text-slate-400 font-mono">Response Workflow</span>
            <span className="text-[8px] font-bold text-emerald-700 bg-emerald-50 border border-emerald-100 px-2 py-0.5 rounded-full">LIVE</span>
          </div>
          <p className="text-[10px] text-slate-500 mt-2 font-sans">
            {selectedIncident ? `Working on ${selectedIncident.incident_id}` : "Select an incident on the left to take action."}
          </p>
        </div>

        <div className="grid grid-cols-2 border-b border-slate-200 shrink-0">
          {[
            { id: "support", label: "Emergency Support Channels", icon: <Shield className="w-3.5 h-3.5" /> },
            { id: "closure", label: "Handoff & Closure Panel", icon: <ClipboardList className="w-3.5 h-3.5" /> }
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setRightSidebarTab(tab.id)}
              title={tab.label}
              className={`min-h-[72px] min-w-0 px-2 py-2 flex flex-col items-center justify-center gap-1 text-center font-sans text-[9px] leading-tight font-bold uppercase border-b-2 cursor-pointer transition-colors ${rightSidebarTab === tab.id ? "text-slate-900 border-slate-900 bg-slate-50" : "text-slate-400 border-transparent hover:text-slate-700 hover:bg-slate-50"}`}
            >
              {tab.icon}
              <span className="max-w-full break-words">{tab.label}</span>
            </button>
          ))}
        </div>

        <div className="flex-1 overflow-y-auto p-4 custom-scrollbar">
          {!selectedIncident ? (
            <div className="text-center py-12 text-slate-400">
              <MapPin className="w-6 h-6 mx-auto mb-2 text-slate-300" />
              <p className="text-[9px] font-mono font-bold uppercase leading-relaxed">Select an active incident<br />to enable actions</p>
            </div>
          ) : rightSidebarTab === "support" ? (
            <div className="flex flex-col gap-3">
              <div className="bg-blue-50 border border-blue-100 rounded-xl p-3 text-left">
                <p className="text-[9px] font-black uppercase text-blue-800 font-mono">Secondary Dispatch</p>
                <p className="text-[10px] text-blue-700 mt-1 leading-relaxed">Call the support system needed at this scene. Each request opens a verified handoff memo.</p>
              </div>
              {[
                { id: "POLICE", label: "Police", icon: <Shield className="w-4 h-4" />, color: "blue" },
                { id: "HAZMAT", label: "Hazmat", icon: <AlertOctagon className="w-4 h-4" />, color: "amber" },
                { id: "MEDICAL TEAM", label: "Medical Team", icon: <HeartPulse className="w-4 h-4" />, color: "rose" },
                { id: "FIRE SUPPORT", label: "Fire Support", icon: <Flame className="w-4 h-4" />, color: "slate" }
              ].map(service => {
                const contacted = contactedServices[selectedIncident.incident_id]?.[service.id];
                return (
                  <button
                    key={service.id}
                    onClick={() => openHandoffModal(service.id)}
                    className={`w-full p-3 rounded-xl border flex items-center justify-between text-left cursor-pointer transition-all hover:shadow-sm ${contacted ? "bg-emerald-50 border-emerald-200 text-emerald-700" : service.color === "blue" ? "bg-blue-50 border-blue-100 text-blue-700 hover:bg-blue-100" : service.color === "amber" ? "bg-amber-50 border-amber-100 text-amber-700 hover:bg-amber-100" : service.color === "rose" ? "bg-rose-50 border-rose-100 text-rose-700 hover:bg-rose-100" : "bg-slate-900 border-slate-800 text-white hover:bg-slate-800"}`}
                  >
                    <span className="flex items-center gap-2 font-mono text-[10px] font-bold uppercase">{service.icon}{service.label}</span>
                    <span className="text-[8px] font-mono font-bold uppercase">{contacted ? "Contacted" : "Call"}</span>
                  </button>
                );
              })}
            </div>
          ) : (
            <div className="flex flex-col gap-3 text-left">
              <div className="grid grid-cols-3 gap-1 p-1 bg-slate-100 rounded-xl font-mono text-[8px] font-bold">
                {[
                  { id: "final", label: "Clean Closure" },
                  { id: "depthandoff", label: "Rest 2 Handoff" },
                  { id: "followup", label: "Unresolved" }
                ].map(tab => (
                  <button
                    key={tab.id}
                    onClick={() => setClosureTab(tab.id)}
                    className={`py-2 rounded-lg uppercase cursor-pointer transition-colors ${closureTab === tab.id ? tab.id === "final" ? "bg-white text-slate-800 shadow-sm" : tab.id === "depthandoff" ? "bg-blue-600 text-white" : "bg-amber-500 text-white" : "text-slate-500 hover:text-slate-800"}`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>
              <div className={`rounded-xl p-3 border ${rightSidebarTab === "closure" ? "bg-slate-50 border-slate-200" : rightSidebarTab === "handoff" ? "bg-blue-50 border-blue-100" : "bg-amber-50 border-amber-100"}`}>
                <p className="text-[9px] font-black uppercase font-mono text-slate-800">
                  {closureTab === "final" ? "Clean Closure" : closureTab === "depthandoff" ? "Rest 2 Handoff" : "Unresolved Follow-up"}
                </p>
                <p className="text-[10px] text-slate-600 mt-2 leading-relaxed">
                  {closureTab === "final" ? "Close the scene only after the final report is verified and archived." : closureTab === "depthandoff" ? "Transfer command to the receiving department and release fire crews." : "Keep the incident open and schedule the next shift's follow-up actions."}
                </p>
              </div>
              <button
                onClick={closureTab === "final" ? generateClosureNote : closureTab === "depthandoff" ? generateDeptHandoffNote : generateFollowupNote}
                className={`w-full py-2.5 rounded-xl text-white font-mono text-[10px] font-bold uppercase cursor-pointer shadow-sm ${closureTab === "final" ? "bg-slate-900 hover:bg-slate-800" : closureTab === "depthandoff" ? "bg-blue-600 hover:bg-blue-700" : "bg-amber-500 hover:bg-amber-600"}`}
              >
                {closureTab === "final" ? "Open Clean Closure" : closureTab === "depthandoff" ? "Prepare Handoff" : "Log Unresolved Follow-up"}
              </button>
              <p className="text-[9px] text-slate-400 font-mono leading-relaxed">Incident: {selectedIncident.incident_id}</p>
            </div>
          )}
        </div>
      </aside>

      {/* ── SECONDARY MODALS (styled cleanly in pure white) ── */}

      {/* Dispatch briefing shown once after a simulation starts */}
      {dispatchBriefing && (
        <div className="fixed inset-0 bg-slate-950/45 z-[60] flex items-center justify-center p-4 backdrop-blur-sm animate-fade-in">
          <div className="bg-white border border-slate-200 rounded-2xl shadow-2xl max-w-xl w-full p-6 text-left animate-scale-up">
            <div className="flex items-center gap-3 pb-4 border-b border-slate-100">
              <div className="w-10 h-10 rounded-xl bg-red-50 border border-red-100 text-red-600 flex items-center justify-center"><Flame className="w-5 h-5" /></div>
              <div>
                <span className="text-[8px] font-black uppercase text-red-600 bg-red-50 border border-red-100 px-2 py-0.5 rounded font-mono">Dispatch initiated</span>
                <h2 className="text-base font-black text-slate-900 mt-1">New emergency response is underway</h2>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3 my-5 font-mono text-[10px]">
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-3"><span className="block text-[8px] uppercase text-slate-400 font-bold">Incident</span><strong className="block mt-1 text-slate-900">{dispatchBriefing.incident.incident_id}</strong><span className="text-slate-500">{dispatchBriefing.incident.type}</span></div>
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-3"><span className="block text-[8px] uppercase text-slate-400 font-bold">Dispatch from</span><strong className="block mt-1 text-slate-900">{dispatchBriefing.dispatchUnit?.station_id || "Nearest available station"}</strong><span className="text-slate-500">Unit {dispatchBriefing.incident.recommended_units?.join(", ") || "Pending assignment"}</span></div>
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-3"><span className="block text-[8px] uppercase text-slate-400 font-bold">Scene location</span><strong className="block mt-1 text-slate-900">{dispatchBriefing.incident.lat?.toFixed(4)}, {dispatchBriefing.incident.lon?.toFixed(4)}</strong></div>
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-3"><span className="block text-[8px] uppercase text-slate-400 font-bold">Response estimate</span><strong className="block mt-1 text-slate-900">{dispatchBriefing.incident.predicted_rt ? `${dispatchBriefing.incident.predicted_rt} min` : "Calculating"}</strong><span className="text-slate-500">Severity {dispatchBriefing.incident.severity}</span></div>
            </div>
            <p className="text-[11px] text-slate-500 leading-relaxed mb-5">The route is being managed by TNFRS dispatch. Review the incident details, then use the Support tab on the right to call Police, Hazmat, Medical Team, or Fire Support.</p>
            <button onClick={() => { setSelectedIncident(dispatchBriefing.incident); setRightSidebarTab("support"); setDispatchBriefing(null); }} className="w-full py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-mono text-[10px] font-bold uppercase cursor-pointer">OK, open response workflow</button>
          </div>
        </div>
      )}

      {/* Emergency Service Support Alert Modal */}
      {handoffModalOpen && (
        <div className="fixed inset-0 bg-slate-900/30 z-50 flex items-center justify-center p-4 backdrop-blur-sm animate-fade-in">
          <div className="bg-white border border-slate-250 rounded-2xl shadow-2xl max-w-lg w-full p-6 text-left relative overflow-hidden animate-scale-up">
            
            <div className="flex items-center gap-3.5 mb-4 pb-3 border-b border-slate-100">
              <div className={`w-10 h-10 rounded-xl flex items-center justify-center border shadow-sm ${
                handoffModalService === "POLICE" ? "bg-blue-50 border-blue-100 text-blue-600" :
                handoffModalService === "MEDICAL TEAM" ? "bg-rose-50 border-rose-100 text-rose-600" :
                handoffModalService === "HAZMAT" ? "bg-amber-50 border-amber-100 text-amber-600" :
                "bg-slate-900 border-slate-805 text-white"
              }`}>
                {handoffModalService === "POLICE" ? <Shield className="w-5.5 h-5.5" /> :
                 handoffModalService === "MEDICAL TEAM" ? <HeartPulse className="w-5.5 h-5.5" /> :
                 handoffModalService === "HAZMAT" ? <AlertOctagon className="w-5.5 h-5.5" /> :
                 <Flame className="w-5.5 h-5.5" />}
              </div>
              <div>
                <span className="text-[8px] font-extrabold uppercase px-2 py-0.5 rounded font-mono border bg-slate-50 border-slate-200 text-slate-650">
                  Transmitting Support Channel Request
                </span>
                <h2 className="font-extrabold text-sm text-slate-950 mt-1">
                  Draft Emergency Alert to {handoffModalService}
                </h2>
              </div>
            </div>

            <p className="text-[11px] text-slate-500 font-sans mb-3 leading-relaxed">
              Verify and customize details. This memo is transmitted directly to secondary dispatchers to coordinate on-ground response.
            </p>

            <div className="mb-4">
              <label className="text-[8px] uppercase font-bold tracking-wider text-slate-400 font-mono block mb-1">Handoff Alert Content</label>
              <textarea
                value={handoffModalDraft}
                onChange={e => setHandoffModalDraft(e.target.value)}
                rows={6}
                className="w-full bg-slate-50 border border-slate-250 rounded-xl px-4 py-3 text-xs text-slate-800 focus:outline-none focus:border-blue-500 font-mono leading-relaxed shadow-inner resize-none"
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
                className="flex-1 py-2 rounded-xl font-bold text-[10px] bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 shadow-sm uppercase cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={sendHandoffNote}
                disabled={sendingHandoff}
                className="flex-1 py-2 rounded-xl font-bold text-[10px] bg-emerald-600 hover:bg-emerald-700 disabled:bg-emerald-450 text-white border border-emerald-500 shadow-sm uppercase transition-all flex items-center justify-center gap-1.5 cursor-pointer"
              >
                {sendingHandoff ? "Transmitting..." : "Transmit Alert"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Incident Conclusion Closure Report Modal */}
      {closureModalOpen && (
        <div className="fixed inset-0 bg-slate-900/30 z-50 flex items-center justify-center p-4 backdrop-blur-sm animate-fade-in">
          <div className="bg-white border border-slate-250 rounded-2xl shadow-2xl max-w-lg w-full p-6 text-left relative overflow-hidden animate-scale-up">
            
            <div className="flex items-center gap-3.5 mb-4 pb-3 border-b border-slate-100">
              <div className="w-10 h-10 rounded-xl bg-slate-900 border border-slate-850 flex items-center justify-center text-white shadow-sm">
                <CheckCircle2 className="w-5.5 h-5.5" />
              </div>
              <div>
                <span className="text-[8px] font-extrabold uppercase px-2 py-0.5 rounded font-mono border bg-slate-50 border-slate-200 text-slate-655">
                  Archiving Scene Closure
                </span>
                <h2 className="font-extrabold text-sm text-slate-950 mt-1">
                  Incident Conclusion Report
                </h2>
              </div>
            </div>

            <p className="text-[11px] text-slate-500 font-sans mb-3 leading-relaxed">
              Verify the finalized incident conclusion memo. Submitting will archive the report and mark the active scene as resolved.
            </p>

            <div className="mb-4">
              <label className="text-[8px] uppercase font-bold tracking-wider text-slate-400 font-mono block mb-1">Official Conclusion Log</label>
              <textarea
                value={closureNoteText}
                onChange={e => setClosureNoteText(e.target.value)}
                rows={8}
                className="w-full bg-slate-50 border border-slate-255 rounded-xl px-4 py-3 text-xs text-slate-800 focus:outline-none focus:border-slate-400 font-mono leading-relaxed shadow-inner resize-none"
              />
            </div>

            <div className="flex gap-3 font-mono">
              <button
                onClick={() => {
                  setClosureModalOpen(false);
                  setClosureNoteText("");
                }}
                disabled={resolvingIncident}
                className="flex-1 py-2 rounded-xl font-bold text-[10px] bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 shadow-sm uppercase cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={submitIncidentClosure}
                disabled={resolvingIncident}
                className="flex-1 py-2 rounded-xl font-bold text-[10px] bg-slate-900 hover:bg-slate-850 disabled:bg-slate-450 text-white border border-slate-950 shadow-sm uppercase transition-all flex items-center justify-center gap-1.5 cursor-pointer"
              >
                {resolvingIncident ? "Archiving..." : "Archive and Resolve"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Shift Follow-up Handoff Modal */}
      {followupModalOpen && (
        <div className="fixed inset-0 bg-slate-900/30 z-50 flex items-center justify-center p-4 backdrop-blur-sm animate-fade-in">
          <div className="bg-white border border-slate-250 rounded-2xl shadow-2xl max-w-lg w-full p-6 text-left relative overflow-hidden animate-scale-up">
            
            <div className="flex items-center gap-3.5 mb-4 pb-3 border-b border-slate-100">
              <div className="w-10 h-10 rounded-xl bg-amber-50 border border-amber-100 flex items-center justify-center text-amber-600 shadow-sm">
                <Calendar className="w-5.5 h-5.5" />
              </div>
              <div>
                <span className="text-[8px] font-extrabold uppercase px-2 py-0.5 rounded font-mono border bg-amber-50 border-amber-100 text-amber-700">
                  Shift Handoff Log
                </span>
                <h2 className="font-extrabold text-sm text-slate-955 mt-1">
                  Tomorrow Shift Follow-up Report
                </h2>
              </div>
            </div>

            <p className="text-[11px] text-slate-500 font-sans mb-3 leading-relaxed">
              Verify the shift handover memo. This flags the scene as a pending follow-up and logs details to tomorrow's shift command queue.
            </p>

            <div className="mb-4">
              <label className="text-[8px] uppercase font-bold tracking-wider text-slate-400 font-mono block mb-1">Official Shift Memo</label>
              <textarea
                value={followupNoteText}
                onChange={e => setFollowupNoteText(e.target.value)}
                rows={8}
                className="w-full bg-slate-50 border border-slate-255 rounded-xl px-4 py-3 text-xs text-slate-800 focus:outline-none focus:border-amber-500 font-mono leading-relaxed shadow-inner resize-none"
              />
            </div>

            <div className="flex gap-3 font-mono">
              <button
                onClick={() => {
                  setFollowupModalOpen(false);
                  setFollowupNoteText("");
                }}
                disabled={savingFollowup}
                className="flex-1 py-2 rounded-xl font-bold text-[10px] bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 shadow-sm uppercase cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={submitIncidentFollowup}
                disabled={savingFollowup}
                className="flex-1 py-2 rounded-xl font-bold text-[10px] bg-amber-500 hover:bg-amber-600 disabled:bg-amber-350 text-white border border-amber-550 shadow-sm uppercase transition-all flex items-center justify-center gap-1.5 cursor-pointer"
              >
                {savingFollowup ? "Saving..." : "Log Shift Handoff"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Inter-Departmental Transfer Memo Modal */}
      {handoffDeptModalOpen && (
        <div className="fixed inset-0 bg-slate-900/30 z-50 flex items-center justify-center p-4 backdrop-blur-sm animate-fade-in">
          <div className="bg-white border border-slate-250 rounded-2xl shadow-2xl max-w-lg w-full p-6 text-left relative overflow-hidden animate-scale-up">
            
            <div className="flex items-center gap-3.5 mb-4 pb-3 border-b border-slate-100">
              <div className="w-10 h-10 rounded-xl bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shadow-sm">
                <Shield className="w-5.5 h-5.5" />
              </div>
              <div>
                <span className="text-[8px] font-extrabold uppercase px-2 py-0.5 rounded font-mono border bg-blue-50 border-blue-100 text-blue-700">
                  Transfer of Command Memo
                </span>
                <h2 className="font-extrabold text-sm text-slate-955 mt-1">
                  Inter-Agency Command Handover Memo
                </h2>
              </div>
            </div>

            <p className="text-[11px] text-slate-500 font-sans mb-3 leading-relaxed">
              Verify details below. Submitting will transfer control from TNFRS, release fire crews, and record the scene as handed over to the receiving agency.
            </p>

            <div className="mb-4">
              <label className="text-[8px] uppercase font-bold tracking-wider text-slate-400 font-mono block mb-1">Official Transfer Memo</label>
              <textarea
                value={handoffDeptNoteText}
                onChange={e => setHandoffDeptNoteText(e.target.value)}
                rows={8}
                className="w-full bg-slate-50 border border-slate-255 rounded-xl px-4 py-3 text-xs text-slate-800 focus:outline-none focus:border-blue-505 font-mono leading-relaxed shadow-inner resize-none"
              />
            </div>

            <div className="flex gap-3 font-mono">
              <button
                onClick={() => {
                  setHandoffDeptModalOpen(false);
                  setHandoffDeptNoteText("");
                }}
                disabled={savingDeptHandoff}
                className="flex-1 py-2 rounded-xl font-bold text-[10px] bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 shadow-sm uppercase cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={submitIncidentDeptHandoff}
                disabled={savingDeptHandoff}
                className="flex-1 py-2 rounded-xl font-bold text-[10px] bg-blue-600 hover:bg-blue-700 disabled:bg-blue-350 text-white border border-blue-500 shadow-sm uppercase transition-all flex items-center justify-center gap-1.5 cursor-pointer"
              >
                {savingDeptHandoff ? "Transmitting..." : "Log Scene Handover"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Detailed Risk Escalation Warning Popup */}
      {activeEscalation && (
        <div className="fixed inset-0 bg-slate-900/30 z-50 flex items-center justify-center p-4 backdrop-blur-sm animate-fade-in">
          <div className="bg-white border border-rose-100 rounded-2xl shadow-2xl max-w-lg w-full p-6 text-left relative overflow-hidden animate-scale-up">

            <div className="flex items-center gap-3.5 mb-4 pb-3 border-b border-slate-100">
              <div className="w-10 h-10 rounded-xl bg-rose-50 border border-rose-100 flex items-center justify-center text-rose-505 shadow-sm">
                <ShieldAlert className="w-5.5 h-5.5" />
              </div>
              <div>
                <span className="text-[8px] font-extrabold uppercase bg-rose-50 text-rose-600 border border-rose-100 px-2 py-0.5 rounded font-mono">
                  RISK ESCALATION WARNING
                </span>
                <h2 className="font-extrabold text-sm text-slate-905 mt-1">Incident Dispatch Conflict Detected</h2>
              </div>
            </div>

            <div className="bg-slate-55 border border-slate-200 rounded-xl mb-4 font-mono text-[10px] p-3.5">
              <span className="text-[8.5px] text-slate-400 uppercase font-bold block mb-1 flex items-center gap-1.5">
                <Cpu className="w-3.5 h-3.5 text-blue-505" /> Dispatch Rationale
              </span>
              <p className="text-[10px] text-slate-650 italic leading-relaxed bg-white border border-slate-200 p-2.5 rounded-lg">
                "{activeEscalation.reason ? activeEscalation.reason.replace(/\[\w+\]\s*/g, "") : "Risk score exceeded normal dispatch safety limits."}"
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3 text-[10px] font-mono mb-5 text-left">
              <div className="bg-slate-50 border border-slate-200 p-3 rounded-xl">
                <span className="text-[8px] text-slate-400 uppercase block font-bold">Recommended Unit</span>
                <span className="font-extrabold text-slate-805 flex items-center gap-1.5 mt-0.5">
                  <Truck className="w-4 h-4 text-slate-505" />
                  {activeEscalation.recommended_units?.join(", ") || "None"}
                </span>
              </div>
              <div className="bg-slate-50 border border-slate-255 p-3 rounded-xl">
                <span className="text-[8px] text-slate-400 uppercase block font-bold">Confidence Interval</span>
                <span className="font-extrabold text-slate-805 flex items-center gap-1.5 mt-0.5">
                  <Clock className="w-4 h-4 text-slate-505" />
                  {activeEscalation.ci_lower} – {activeEscalation.ci_upper} min
                </span>
              </div>
            </div>

            <div className="flex gap-3 font-mono">
              <button
                onClick={() => handleOverride(activeEscalation.incident_id, activeEscalation.recommended_units[0], activeEscalation.trigger_type)}
                className="flex-1 py-2 rounded-xl font-bold text-[10px] bg-emerald-600 hover:bg-emerald-700 text-white border border-emerald-500 shadow-sm uppercase cursor-pointer"
              >
                Approve Dispatch
              </button>
              <button
                onClick={() => {
                  const altUnit = units.find(u => u.available && !activeEscalation.recommended_units.includes(u.unit_id))?.unit_id || "APP01";
                  handleOverride(activeEscalation.incident_id, altUnit, "MANUAL_OVERRIDE");
                }}
                className="flex-1 py-2 rounded-xl font-bold text-[10px] bg-white hover:bg-slate-50 text-slate-700 border border-slate-250 shadow-sm uppercase cursor-pointer"
              >
                Override Unit
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Toast Notification */}
      {toast && (
        <div className="fixed top-6 right-6 z-[100] bg-slate-900 border border-slate-800 text-white rounded-2xl shadow-2xl p-4 flex items-center gap-3.5 animate-slide-in max-w-sm text-left">
          <div className="w-9 h-9 rounded-xl bg-white/10 flex items-center justify-center text-white shrink-0 shadow-inner">
            <CheckCircle2 className="w-5 h-5 text-emerald-450" />
          </div>
          <div>
            <h4 className="font-extrabold text-[10px] uppercase tracking-wider font-mono">Transmission Logged</h4>
            <p className="text-[10.5px] text-slate-350 font-sans mt-0.5 leading-tight">{toast.message}</p>
          </div>
        </div>
      )}

    </div>
  );
}
