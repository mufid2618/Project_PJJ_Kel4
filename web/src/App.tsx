import { useEffect, useMemo, useRef, useState } from "react";
import {
  MapContainer,
  TileLayer,
  ImageOverlay,
  GeoJSON,
  ScaleControl,
  useMap,
  useMapEvents,
} from "react-leaflet";
import L from "leaflet";
import type { GeoJsonObject } from "geojson";
import type { Bounds, Kind, Manifest, Region, RecordRow } from "./types";
const dataRoot = import.meta.env.BASE_URL + "data/";
const photo =
  "https://upload.wikimedia.org/wikipedia/commons/8/87/Mangrove_Ujungpangkah_Gresik.jpg";
const photoSource =
  "https://commons.wikimedia.org/wiki/File:Mangrove_Ujungpangkah_Gresik.jpg";
const years = [2019, 2020, 2021, 2022, 2023, 2024, 2025];
const fmt = (n: unknown, d = 2) =>
  typeof n === "number" && Number.isFinite(n)
    ? n.toLocaleString("id-ID", {
        minimumFractionDigits: d,
        maximumFractionDigits: d,
      })
    : "—";
const signed = (n: unknown, d = 2) =>
  typeof n === "number" ? (n > 0 ? "+" : "") + fmt(n, d) : "—";
const num = (r: RecordRow | undefined, k: string) =>
  typeof r?.[k] === "number" ? (r[k] as number) : null;
const labels: Record<Kind, string> = {
  classification: "Klasifikasi mangrove",
  full: "Klasifikasi dua kelas",
  ndvi: "NDVI (vegetasi)",
  evi: "EVI (vegetasi)",
  change: "Perubahan tutupan",
  overlap: "Kesesuaian RF–GMW",
  count: "Observasi valid",
};
const regions: Record<Region, string> = {
  all: "Seluruh AOI",
  mainland: "Daratan Gresik",
  bawean: "Pulau Bawean",
};
const fallback: Record<Region, Bounds> = {
  all: [
    [-7.42, 112.36],
    [-5.7, 112.79],
  ],
  mainland: [
    [-7.42, 112.36],
    [-6.8, 112.79],
  ],
  bawean: [
    [-5.93, 112.53],
    [-5.7, 112.75],
  ],
};
const icons: Record<string, string> = {
  home: "M3 10 12 3l9 7v11h-6v-7H9v7H3Z",
  map: "M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2Z M9 3v16 M15 5v16",
  chart: "M3 3v18h18 M7 16l5-6 4 3 5-8",
  shield: "M12 3l8 3v6c0 5-4 8-8 10-4-2-8-5-8-10V6Z M8 12l3 3 5-6",
  book: "M12 5c-3-2-6-2-9-1v16c3-1 6-1 9 1 3-2 6-2 9-1V4c-3-1-6-1-9 1Z M12 5v16",
  download: "M12 3v12 M7 10l5 5 5-5 M4 16v5h16v-5",
  info: "M12 11v6 M12 7h.01 M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0",
  layers: "M12 3l10 6-10 6L2 9Z M2 13l10 6 10-6 M2 17l10 6 10-6",
  leaf: "M20 3C8 3 2 9 5 17c8 4 15-2 15-14Z M3 21 15 9",
  target:
    "M12 2v4 M12 18v4 M2 12h4 M18 12h4 M19 12a7 7 0 1 1-14 0 7 7 0 0 1 14 0 M12 9v6 M9 12h6",
  expand: "M8 3H3v5 M16 3h5v5 M3 16v5h5 M21 16v5h-5",
};
function Icon({ name, size = 18 }: { name: string; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={icons[name] || icons.info} />
    </svg>
  );
}
function Fit({ bounds, token }: { bounds: Bounds; token: number }) {
  const map = useMap();
  const b = JSON.stringify(bounds);
  useEffect(() => {
    map.fitBounds(JSON.parse(b), { padding: [16, 16], maxZoom: 13 });
  }, [map, b, token]);
  useEffect(() => {
    const ro = new ResizeObserver(() => map.invalidateSize());
    ro.observe(map.getContainer());
    return () => ro.disconnect();
  }, [map]);
  return null;
}
function Coordinates() {
  const [s, set] = useState("");
  useMapEvents({
    mousemove: (e) =>
      set(`${e.latlng.lat.toFixed(5)}, ${e.latlng.lng.toFixed(5)}`),
    mouseout: () => set(""),
  });
  return <div className="coords">WGS 84 {s || "• 20 m (analisis)"}</div>;
}
function ZoomRegion({ bounds, token }: { bounds: Bounds; token: number }) {
  return <Fit bounds={bounds} token={token} />;
}
function Trend({
  data,
  common = [],
  index = false,
}: {
  data: Manifest["annual"];
  common?: RecordRow[];
  index?: boolean;
}) {
  const series = index
    ? [
        {
          name: "NDVI",
          color: "#2e7841",
          values: data.map((r) => r.ndvi_mean),
        },
        { name: "EVI", color: "#a38a41", values: data.map((r) => r.evi_mean) },
      ]
    : [
        {
          name: "Teramati",
          color: "#2e7841",
          values: data.map((r) => r.mangrove_ha),
        },
        {
          name: "Cakupan tetap",
          color: "#a38a41",
          values: data.map((r) =>
            num(
              common.find((c) => c.year === r.year),
              "common_mangrove_ha",
            ),
          ),
        },
      ];
  const all = series
    .flatMap((s) => s.values)
    .filter((v): v is number => v !== null && Number.isFinite(v));
  if (!all.length)
    return <div className="empty">Data grafik belum tersedia.</div>;
  const lo = index ? 0 : Math.floor(Math.min(...all) / 500) * 500,
    hi = index ? 1 : Math.ceil(Math.max(...all) / 500) * 500 || 500;
  const X = (i: number) => 65 + (i * 480) / Math.max(1, data.length - 1);
  const Y = (n: number) => 145 - ((n - lo) / Math.max(0.001, hi - lo)) * 120;
  return (
    <>
      <svg
        className="trend-svg"
        viewBox="0 0 570 180"
        role="img"
        aria-label={
          index ? "Grafik indeks vegetasi" : "Grafik luas mangrove tahunan"
        }
      >
        {Array.from({ length: 5 }, (_, i) => {
          const v = lo + ((hi - lo) * i) / 4;
          return (
            <g key={i}>
              <line x1="65" x2="545" y1={Y(v)} y2={Y(v)} stroke="#e2e6df" />
              <text x="57" y={Y(v) + 4} textAnchor="end">
                {fmt(v, index ? 2 : 0)}
              </text>
            </g>
          );
        })}
        {series.map((s, j) => {
          const pts = s.values.flatMap((v, i) =>
            v === null ? [] : [`${X(i)},${Y(v)}`],
          );
          return (
            <g key={s.name}>
              {pts.length > 1 && j === 0 && !index && (
                <polygon
                  points={`${X(0)},145 ${pts.join(" ")} ${X(data.length - 1)},145`}
                  fill="#e3eddd"
                />
              )}
              {s.values.map((v, i) =>
                v !== null && i > 0 && s.values[i - 1] !== null ? (
                  <line
                    key={i}
                    x1={X(i - 1)}
                    y1={Y(s.values[i - 1]!)}
                    x2={X(i)}
                    y2={Y(v)}
                    stroke={s.color}
                    strokeWidth="2.5"
                    strokeDasharray={j && !index ? "5 3" : undefined}
                  />
                ) : null,
              )}
              {s.values.map((v, i) =>
                v !== null ? (
                  <circle
                    key={i}
                    cx={X(i)}
                    cy={Y(v)}
                    r="4"
                    fill={s.color}
                    stroke="white"
                  >
                    <title>
                      {data[i].year}: {fmt(v, index ? 3 : 2)} {s.name}
                    </title>
                  </circle>
                ) : null,
              )}
            </g>
          );
        })}
        {data.map((r, i) => (
          <text key={r.year} x={X(i)} y="166" textAnchor="middle">
            {r.year}
          </text>
        ))}
      </svg>
      <div className="chart-legend">
        {series
          .filter((s) => s.values.some((v) => v !== null))
          .map((s) => (
            <span key={s.name}>
              <i style={{ background: s.color }} />
              {s.name}
            </span>
          ))}
      </div>
    </>
  );
}
function Donut({ change }: { change: Manifest["change"] | undefined }) {
  if (!change)
    return <div className="empty">Hasil perubahan belum tersedia.</div>;
  const values = [
    { label: "Gain (bertambah)", v: change.gain_ha, c: "#59a74b" },
    { label: "Loss (berkurang)", v: change.loss_ha, c: "#c76a43" },
    { label: "Mangrove tetap", v: change.stable_mangrove_ha, c: "#8eaa91" },
  ];
  const total = values.reduce((n, v) => n + v.v, 0);
  let offset = 0;
  return (
    <div className="donut-layout">
      <svg
        viewBox="0 0 140 140"
        role="img"
        aria-label="Distribusi piksel mangrove pada dua tahun"
      >
        <circle
          cx="70"
          cy="70"
          r="51"
          fill="none"
          stroke="#eef0eb"
          strokeWidth="19"
        />
        {values.map((v) => {
          const len = total ? (320.442 * v.v) / total : 0;
          const start = offset;
          offset += len;
          return (
            <circle
              key={v.label}
              cx="70"
              cy="70"
              r="51"
              fill="none"
              stroke={v.c}
              strokeWidth="19"
              strokeDasharray={`${len} ${320.442 - len}`}
              strokeDashoffset={-start}
              transform="rotate(-90 70 70)"
            />
          );
        })}
        <text x="70" y="67" textAnchor="middle" className="donut-num">
          {signed(change.net_ha, 0)} ha
        </text>
        <text x="70" y="84" textAnchor="middle" className="donut-sub">
          Net change
        </text>
      </svg>
      <div>
        {values.map((v) => (
          <div className="donut-row" key={v.label}>
            <i style={{ background: v.c }} />
            <span>{v.label}</span>
            <strong>{fmt(v.v)} ha</strong>
          </div>
        ))}
        <small>
          Area mangrove pada salah satu/kedua tahun, bukan seluruh AOI.
        </small>
      </div>
    </div>
  );
}
function Legend({ kind }: { kind: Kind }) {
  let entries: [string, string][] =
    kind === "classification"
      ? [
          ["#3edc67", "Mangrove"],
          ["transparent", "Non-mangrove / NoData (transparan)"],
        ]
      : kind === "full"
        ? [
            ["#3edc67", "Mangrove"],
            ["#b5ab87", "Non-mangrove"],
          ]
        : kind === "change"
          ? [
              ["#4ddf67", "Gain"],
              ["#ec5341", "Loss"],
              ["#118057", "Stable mangrove"],
              ["transparent", "Stable non / NoData"],
            ]
          : kind === "overlap"
            ? [
                ["#1cb46b", "Overlap"],
                ["#eca63b", "RF only"],
                ["#4b93db", "GMW only"],
                ["transparent", "Neither / NoData"],
              ]
            : [];
  return (
    <div className="legend">
      <h4>Legenda {kind === "classification" ? "klasifikasi" : ""}</h4>
      {entries.length ? (
        entries.map(([c, t]) => (
          <div key={t}>
            <i style={{ background: c }} />
            {t}
          </div>
        ))
      ) : (
        <>
          <div className={"ramp " + (kind === "count" ? "count" : "")} />
          <div className="ramp-label">
            <span>{kind === "count" ? "0" : "−0,2"}</span>
            <span>{kind === "count" ? "70+" : "1,0"}</span>
          </div>
          <small>Skala tampilan, bukan ambang kesehatan.</small>
        </>
      )}
    </div>
  );
}
const nav = [
  ["home", "Beranda"],
  ["map", "Peta"],
  ["chart", "Analisis"],
  ["shield", "Evaluasi"],
  ["book", "Metodologi"],
  ["download", "Data"],
  ["info", "Tentang"],
];
export default function App() {
  const [model, setModel] = useState<"S1" | "S2">("S2");
  const base = dataRoot + (model === "S2" ? "pro_s2/" : "pro/");
  const evalLabel =
    model === "S2" ? "Validation eksploratif" : "Test berbasis GMW";
  const [page, setPage] = useState("Beranda"),
    [data, setData] = useState<Manifest | null>(null),
    [aoi, setAoi] = useState<GeoJsonObject | null>(null),
    [admin, setAdmin] = useState<GeoJsonObject | null>(null),
    [error, setError] = useState("Memuat hasil penelitian…"),
    [year, setYear] = useState(2019),
    [kind, setKind] = useState<Kind>("classification"),
    [region, setRegion] = useState<Region>("mainland"),
    [opacity, setOpacity] = useState(0.9),
    [showAOI, setShowAOI] = useState(true),
    [showAdmin, setShowAdmin] = useState(false),
    [basemap, setBasemap] = useState("satellite"),
    [fitToken, setFitToken] = useState(0),
    [reload, setReload] = useState(0),
    [expanded, setExpanded] = useState(false),
    [imageUrl, setImageUrl] = useState(
      import.meta.env.BASE_URL + "images/mangrove-gresik.jpg",
    );
  const mapRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let live = true;
    setError("Memuat hasil penelitian…");
    setData(null);
    setAoi(null);
    setAdmin(null);
    (async () => {
      try {
        const res = await fetch(base + "manifest.json", { cache: "no-store" });
        if (!res.ok) throw Error("Paket data belum tersedia.");
        const m: Manifest = await res.json();
        if (
          m.schema_version !== 1 ||
          m.status !== "results" ||
          m.model !== model ||
          !m.layers?.length ||
          !m.annual?.length
        )
          throw Error("Manifest tidak valid.");
        const get = async (p: string) => {
          const r = await fetch(base + p);
          if (!r.ok) throw Error("Geometri tidak tersedia");
          return r.json();
        };
        const g = await get(m.aoi);
        let ad = null;
        if (m.admin) {
          try {
            ad = await get(m.admin);
          } catch {}
        }
        if (live) {
          setData(m);
          setAoi(g);
          setAdmin(ad);
          setError("");
        }
      } catch (e) {
        if (live) {
          setData(null);
          setAoi(null);
          setAdmin(null);
          setError(
            `${String(e)} Jalankan python -m src.${model === "S2" ? "export_web_s2" : "export_web_pro"} dari root projek.`,
          );
        }
      }
    })();
    return () => {
      live = false;
    };
  }, [reload, base, model]);
  const common = data?.extras?.annual_common_valid || [],
    regional = data?.extras?.regional_annual || [],
    pairs = data?.extras?.change_pairs || [],
    overlap = data?.extras?.rf_gmw_overlap || [];
  const annual = data?.annual || [],
    row = annual.find((r) => r.year === year),
    rr =
      region === "all"
        ? undefined
        : regional.find((r) => r.region === region && r.year === year),
    metric = data?.metrics.find((m) => m.year === year),
    change = data?.change;
  const layers = (data?.layers || []).filter(
    (l) =>
      l.kind === kind &&
      (kind === "change" || l.year === year) &&
      (region === "all" || !l.region || l.region === region),
  );
  const bounds = useMemo<Bounds>(() => {
    const ls = (data?.layers || []).filter(
      (l) =>
        l.kind === "classification" &&
        (region === "all" || l.region === region),
    );
    if (!ls.length) return fallback[region];
    const b = L.latLngBounds(ls[0].bounds);
    ls.forEach((l) => b.extend(l.bounds));
    return [
      [b.getSouth(), b.getWest()],
      [b.getNorth(), b.getEast()],
    ];
  }, [data, region]);
  const first = annual[0],
    last = annual[annual.length - 1];
  const n = data?.metrics.reduce((s, m) => s + m.n_valid, 0) || 0,
    correct =
      data?.metrics.reduce(
        (s, m) => s + m.confusion_matrix[0][0] + m.confusion_matrix[1][1],
        0,
      ) || 0;
  const navigate = (p: string) => {
    setPage(p);
    setExpanded(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };
  const home = page === "Beranda",
    mapPage = page === "Peta";
  const stats = [
    {
      label: "Luas mangrove (2019)",
      value: first ? fmt(first.mangrove_ha) + " ha" : "—",
      icon: "leaf",
      note: "Luas teramati",
    },
    {
      label: "Luas mangrove (2025)",
      value: last ? fmt(last.mangrove_ha) + " ha" : "—",
      icon: "leaf",
      note: "Luas teramati",
    },
    {
      label: "Perubahan 2019–2025",
      value: change ? signed(change.net_ha) + " ha" : "—",
      icon: "chart",
      note: "Net change · area valid bersama",
    },
    {
      label: model === "S2" ? "OA validation S2" : "OA test S1",
      value: n ? fmt((100 * correct) / n) + "%" : "—",
      icon: "target",
      note: n ? `${n} sampel · ${evalLabel}` : "Evaluasi belum tersedia",
    },
  ];
  const mapPanel = (
    <div className={"workspace " + (expanded ? "expanded" : "")} ref={mapRef}>
      <aside className="settings panel">
        <h3>
          <Icon name="layers" /> Pengaturan Peta
        </h3>
        <div className="settings-body">
          <label className="field">
            Tahun pengamatan
            <select
              value={year}
              disabled={kind === "change"}
              onChange={(e) => setYear(+e.target.value)}
            >
              {years.map((y) => (
                <option key={y}>{y}</option>
              ))}
            </select>
          </label>
          <fieldset>
            <legend>Layer analisis</legend>
            {(
              [
                "classification",
                "ndvi",
                "evi",
                "change",
                "overlap",
                "count",
                "full",
              ] as Kind[]
            ).map((k) => (
              <label className="choice" key={k}>
                <input
                  type="radio"
                  name="layer"
                  checked={kind === k}
                  onChange={() => setKind(k)}
                />
                {labels[k]}
              </label>
            ))}
          </fieldset>
          <fieldset>
            <legend>Batas wilayah</legend>
            <label className="toggle">
              AOI penelitian
              <input
                type="checkbox"
                checked={showAOI}
                onChange={(e) => setShowAOI(e.target.checked)}
              />
            </label>
            <label className="toggle">
              Batas administrasi
              <input
                type="checkbox"
                disabled={!admin}
                checked={showAdmin}
                onChange={(e) => setShowAdmin(e.target.checked)}
              />
            </label>
          </fieldset>
          <label className="field">
            <span>
              Opasitas layer <b>{Math.round(opacity * 100)}%</b>
            </span>
            <input
              type="range"
              min="0"
              max="1"
              step=".05"
              value={opacity}
              onChange={(e) => setOpacity(+e.target.value)}
            />
          </label>
          <label className="field">
            Peta dasar
            <select
              value={basemap}
              onChange={(e) => setBasemap(e.target.value)}
            >
              <option value="satellite">Citra satelit (Esri)</option>
              <option value="osm">OpenStreetMap</option>
              <option value="none">Tanpa peta dasar</option>
            </select>
          </label>
          <Legend kind={kind} />
        </div>
      </aside>
      <div className="map-stack">
        <section className="map-panel panel">
          <div className="map-toolbar">
            <div>
              <b>{labels[kind]}</b>
              <small>
                {kind === "change" ? "2019–2025" : year} · RF {model}
              </small>
            </div>
            <div className="map-actions">
              <select
                aria-label="Wilayah peta"
                value={region}
                onChange={(e) => setRegion(e.target.value as Region)}
              >
                {Object.entries(regions).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
              <button
                title="Fokus wilayah"
                onClick={() => setFitToken((t) => t + 1)}
              >
                <Icon name="target" />
              </button>
              <button
                title={expanded ? "Tutup layar penuh" : "Perbesar peta"}
                onClick={() => setExpanded((v) => !v)}
              >
                <Icon name="expand" />
              </button>
            </div>
          </div>
          <div className="map-canvas">
            <MapContainer
              center={[-6.97, 112.57]}
              zoom={10}
              zoomControl={true}
              scrollWheelZoom={true}
              style={{ width: "100%", height: "100%", background: "#163e48" }}
            >
              {basemap === "satellite" && (
                <TileLayer
                  key="sat"
                  url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
                  attribution="Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community"
                  maxNativeZoom={18}
                  maxZoom={20}
                />
              )}
              {basemap === "osm" && (
                <TileLayer
                  key="osm"
                  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                  attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                  maxZoom={19}
                />
              )}
              {layers.map((l) => (
                <ImageOverlay
                  key={model + l.id}
                  url={base + l.url}
                  bounds={l.bounds}
                  opacity={opacity}
                  className="scientific-overlay"
                />
              ))}
              {aoi && showAOI && (
                <GeoJSON
                  key="aoi"
                  data={aoi}
                  style={{
                    color: "#e8edba",
                    weight: 1.4,
                    fillOpacity: 0,
                    dashArray: "5 4",
                  }}
                  interactive={false}
                />
              )}
              {admin && showAdmin && (
                <GeoJSON
                  key="admin"
                  data={admin}
                  style={{ color: "#fff", weight: 1.2, fillOpacity: 0 }}
                  interactive={false}
                />
              )}
              <ZoomRegion bounds={bounds} token={fitToken} />
              <ScaleControl position="bottomleft" imperial={false} />
              <Coordinates />
            </MapContainer>
            <div className="north">
              <span>N</span>
              <svg width="22" height="32" viewBox="0 0 22 32">
                <path
                  d="M11 2 21 29 11 22 1 29Z"
                  fill="white"
                  stroke="#1c3429"
                />
              </svg>
            </div>
            {!layers.length && (
              <div className="map-notice">Layer belum tersedia</div>
            )}
            <div className="map-inset">
              <span>Wilayah penelitian</span>
              <button
                className={region === "mainland" ? "active" : ""}
                onClick={() => setRegion("mainland")}
              >
                Daratan Gresik
              </button>
              <button
                className={region === "bawean" ? "active" : ""}
                onClick={() => setRegion("bawean")}
              >
                Pulau Bawean
              </button>
              <button
                className={region === "all" ? "active" : ""}
                onClick={() => setRegion("all")}
              >
                Seluruh AOI
              </button>
            </div>
          </div>
          <div className="year-strip">
            {years.map((y) => (
              <button
                key={y}
                disabled={kind === "change"}
                className={year === y ? "active" : ""}
                onClick={() => setYear(y)}
              >
                {y}
              </button>
            ))}
          </div>
        </section>
        <div className="chart-grid">
          <section className="panel chart-panel">
            <h3>Tren Luas Mangrove 2019–2025</h3>
            <Trend data={annual} common={common} />
            <small>
              Luas (ha) · cakupan tetap dibandingkan dengan luas teramati.
            </small>
          </section>
          <section className="panel chart-panel">
            <h3>Perubahan Tutupan Mangrove (2019–2025)</h3>
            <Donut change={change} />
          </section>
        </div>
      </div>
      <aside className="panel info-panel">
        <h3>Informasi {kind === "change" ? "2019–2025" : year}</h3>
        <span className="region-tag">
          {kind === "change" ? "Seluruh AOI" : regions[region]}
        </span>
        {kind === "change" ? (
          <>
            <dl>
              {[
                ["Gain", change?.gain_ha],
                ["Loss", change?.loss_ha],
                ["Net change", change?.net_ha],
                ["Area valid bersama", change?.comparable_ha],
              ].map(([k, v]) => (
                <div key={String(k)}>
                  <dt>{k}</dt>
                  <dd>{fmt(v)} ha</dd>
                </div>
              ))}
            </dl>
            <small>
              Statistik perubahan di panel ini mencakup seluruh AOI.
            </small>
          </>
        ) : (
          <dl>
            {[
              [
                "Luas mangrove",
                rr ? num(rr, "mangrove_ha") : row?.mangrove_ha,
                " ha",
                2,
              ],
              [
                "Cakupan AOI",
                rr ? num(rr, "coverage_pct") : row?.coverage_pct,
                "%",
                2,
              ],
              [
                "NDVI rata-rata",
                rr ? num(rr, "ndvi_mean") : row?.ndvi_mean,
                "",
                3,
              ],
              [
                "EVI rata-rata",
                rr ? num(rr, "evi_mean") : row?.evi_mean,
                "",
                3,
              ],
              [
                model === "S2" ? "OA validation S2" : "OA test S1",
                metric ? metric.overall_accuracy * 100 : null,
                "%",
                2,
              ],
            ].map(([k, v, u, d]) => (
              <div key={String(k)}>
                <dt>{k}</dt>
                <dd>
                  {fmt(v, Number(d))}
                  {u}
                </dd>
              </div>
            ))}
          </dl>
        )}
        <div className="explain">
          <Icon name="info" size={19} />
          <span>
            {model === "S2"
              ? "S2: pemetaan eksploratif dengan elevasi dan slope. Validation bukan test independen."
              : "S1: baseline spektral. Test berbasis label GMW, bukan validasi independen lapangan."}
          </span>
        </div>
        <button className="primary wide" onClick={() => navigate("Analisis")}>
          <Icon name="chart" /> Lihat analisis lengkap
        </button>
      </aside>
    </div>
  );
  return (
    <>
      <header className="header">
        <div className="header-inner">
          <button className="brand" onClick={() => navigate("Beranda")}>
            <div className="brand-mark">
              <Icon name="leaf" size={27} />
            </div>
            <span>
              <b>Mangrove Gresik</b>
              <small>WebGIS Analisis Mangrove</small>
            </span>
          </button>
          <nav aria-label="Navigasi utama">
            {nav.map(([i, p]) => (
              <button
                key={p}
                className={page === p ? "active" : ""}
                onClick={() => navigate(p)}
              >
                <Icon name={i} size={17} />
                {p}
              </button>
            ))}
          </nav>
        </div>
      </header>
      {home && (
        <section className="hero">
          <img
            src={imageUrl}
            onError={() => {
              if (imageUrl !== photo) setImageUrl(photo);
            }}
            alt="Hutan mangrove Ujungpangkah, Gresik"
          />
          <div className="hero-inner">
            <div className="hero-copy">
              <div className="eyebrow">
                PENGINDERAAN JARAK JAUH · KELOMPOK 4
              </div>
              <h1>Analisis Spasial-Temporal Mangrove Kabupaten Gresik</h1>
              <p>
                Perubahan luas dan kondisi vegetasi mangrove tahun 2019–2025
                menggunakan Sentinel-2, NDVI, EVI, dan Random Forest.
              </p>
              <div className="hero-buttons">
                <button
                  className="white-button"
                  onClick={() => navigate("Peta")}
                >
                  <Icon name="map" /> Buka Peta
                </button>
                <button
                  className="outline-button"
                  onClick={() => navigate("Analisis")}
                >
                  <Icon name="chart" /> Lihat Analisis
                </button>
              </div>
            </div>
          </div>
          <a
            className="photo-credit"
            href={photoSource}
            target="_blank"
            rel="noreferrer"
          >
            Ujungpangkah · Pemprov Jawa Timur, 2023
          </a>
        </section>
      )}
      <main className="shell">
        <section className="model-switch">
          <div>
            <strong>Model pemetaan</strong>
            <small>
              {model === "S2"
                ? "S2 · Spektral, NDVI/EVI, elevasi, slope"
                : "S1 · Spektral dan NDVI/EVI"}
            </small>
          </div>
          <div
            className="model-options"
            role="group"
            aria-label="Model pemetaan"
          >
            {(["S1", "S2"] as const).map((m) => (
              <button
                key={m}
                aria-pressed={model === m}
                className={model === m ? "active" : ""}
                onClick={() => {
                  if (m !== model) {
                    setData(null);
                    setAoi(null);
                    setAdmin(null);
                    setError("Memuat hasil penelitian…");
                    setModel(m);
                  }
                }}
              >
                {m === "S2" ? "S2 · Topografi" : "S1 · Baseline"}
              </button>
            ))}
          </div>
        </section>
        {error && (
          <div className="notice">
            <Icon name="info" />
            {error}
            <button onClick={() => setReload((r) => r + 1)}>Muat ulang</button>
          </div>
        )}
        {home && (
          <div className="kpis">
            {stats.map((s) => (
              <section className="kpi" key={s.label}>
                <div className="kpi-icon">
                  <Icon name={s.icon} size={29} />
                </div>
                <div>
                  <span>{s.label}</span>
                  <strong>{s.value}</strong>
                  <small>{s.note}</small>
                </div>
              </section>
            ))}
          </div>
        )}
        {mapPage && (
          <div className="page-title">
            <div>
              <div className="eyebrow">ATLAS PESISIR · 2019–2025</div>
              <h1>Eksplorasi peta</h1>
              <p>
                Telusuri klasifikasi, indeks vegetasi, dan perubahan tutupan.
              </p>
            </div>
            <button
              className="secondary"
              onClick={() => setReload((v) => v + 1)}
            >
              Muat ulang data
            </button>
          </div>
        )}
        {(home || mapPage) && mapPanel}
        {page === "Analisis" && (
          <>
            <div className="page-title">
              <div>
                <div className="eyebrow">HASIL PENELITIAN · {model}</div>
                <h1>Analisis spasial-temporal</h1>
                <p>
                  Perbandingan luas, kondisi vegetasi, dan kesesuaian referensi.
                </p>
              </div>
            </div>
            <div className="analysis-grid">
              <section className="panel chart-panel">
                <h3>Tren luas mangrove</h3>
                <Trend data={annual} common={common} />
              </section>
              <section className="panel chart-panel">
                <h3>NDVI dan EVI rata-rata</h3>
                <Trend data={annual} index />
              </section>
              <section className="panel chart-panel">
                <h3>Perubahan 2019–2025</h3>
                <Donut change={change} />
                <p>
                  Delta NDVI stable mangrove:{" "}
                  {signed(change?.stable_ndvi_delta, 4)} · Delta EVI:{" "}
                  {signed(change?.stable_evi_delta, 4)}
                </p>
              </section>
              <section className="panel chart-panel">
                <h3>Cakupan valid tahunan</h3>
                {annual.map((r) => (
                  <div className="barrow" key={r.year}>
                    <span>{r.year}</span>
                    <div>
                      <i style={{ width: `${r.coverage_pct}%` }} />
                    </div>
                    <b>{fmt(r.coverage_pct)}%</b>
                  </div>
                ))}
              </section>
            </div>
            <DataTable
              title="Statistik tahunan"
              rows={annual as unknown as RecordRow[]}
              columns={[
                "year",
                "mangrove_ha",
                "coverage_pct",
                "ndvi_mean",
                "evi_mean",
              ]}
            />
            <DataTable
              title="Common valid area"
              rows={common}
              columns={[
                "year",
                "common_valid_ha",
                "common_mangrove_ha",
                "common_ndvi_mean",
                "common_evi_mean",
              ]}
            />
            <DataTable
              title="Perubahan antartahun"
              rows={pairs}
              columns={[
                "start_year",
                "end_year",
                "comparable_ha",
                "gain_ha",
                "loss_ha",
                "net_ha",
              ]}
            />
            <DataTable
              title="Analisis regional"
              rows={regional}
              columns={[
                "region",
                "year",
                "coverage_pct",
                "mangrove_ha",
                "common_mangrove_ha",
                "jaccard_iou",
              ]}
            />
            <DataTable
              title="Kesesuaian RF–GMW"
              rows={overlap}
              columns={[
                "year",
                "overlap_ha",
                "rf_only_ha",
                "gmw_only_ha",
                "jaccard_iou",
              ]}
            />
            {model === "S2" && (
              <DataTable
                title="Perbandingan spasial S1 original, S1 matched dan S2"
                rows={data?.extras?.model_comparison || []}
                columns={[
                  "year",
                  "region",
                  "model",
                  "mangrove_ha",
                  "jaccard_iou",
                  "mangrove_elev_gt_50_ha",
                ]}
              />
            )}
            <p className="muted">
              RF-only bukan bukti kesalahan atau mangrove baru. Selisih luas
              teramati tidak sama dengan net change pada cakupan bersama.
            </p>
          </>
        )}
        {page === "Evaluasi" && (
          <>
            <div className="page-title">
              <div>
                <div className="eyebrow">VALIDASI MODEL · REFERENSI GMW</div>
                <h1>Evaluasi klasifikasi</h1>
                <p>
                  {evalLabel} · {model}. Hasil bukan akurasi independen
                  lapangan.
                </p>
              </div>
              <select value={year} onChange={(e) => setYear(+e.target.value)}>
                {years.map((y) => (
                  <option key={y}>{y}</option>
                ))}
              </select>
            </div>
            <div className="analysis-grid">
              <section className="panel chart-panel">
                <h3>Confusion matrix {year}</h3>
                {metric ? (
                  <>
                    <div className="matrix">
                      <span>Referensi / Prediksi</span>
                      <b>Non-mangrove</b>
                      <b>Mangrove</b>
                      {metric.confusion_matrix.map((r, i) => (
                        <div className="matrix-row" key={i}>
                          <b>{i ? "Mangrove" : "Non-mangrove"}</b>
                          {r.map((v, j) => (
                            <strong
                              key={j}
                              className={i === j ? "correct" : "wrong"}
                            >
                              {v}
                            </strong>
                          ))}
                        </div>
                      ))}
                    </div>
                    <p>
                      {metric.n_valid}/{metric.n_requested} sampel valid
                    </p>
                  </>
                ) : (
                  <div className="empty">Data belum tersedia</div>
                )}
              </section>
              <section className="panel chart-panel">
                <h3>Metrik {year}</h3>
                <dl>
                  {[
                    ["Overall accuracy", metric?.overall_accuracy],
                    ["Macro F1", metric?.macro_f1],
                    ["Precision mangrove", metric?.mangrove_precision],
                    ["Recall mangrove", metric?.mangrove_recall],
                    ["Kappa", metric?.kappa],
                  ].map(([k, v]) => (
                    <div key={String(k)}>
                      <dt>{k}</dt>
                      <dd>{fmt(v, 4)}</dd>
                    </div>
                  ))}
                </dl>
              </section>
            </div>
            <DataTable
              title={`Metrik ${evalLabel} tahunan`}
              rows={(data?.metrics || []) as unknown as RecordRow[]}
              columns={[
                "year",
                "n_valid",
                "overall_accuracy",
                "macro_f1",
                "kappa",
                "mangrove_precision",
                "mangrove_recall",
              ]}
            />
            {model === "S2" && (
              <DataTable
                title="Perbandingan validation S1 matched dan S2"
                rows={data?.extras?.validation_comparison || []}
                columns={[
                  "year",
                  "model",
                  "n_valid",
                  "overall_accuracy",
                  "macro_f1",
                  "kappa",
                ]}
              />
            )}
            <section className="panel chart-panel">
              <h3>Eksperimen topografi S2</h3>
              <p>
                S2 digunakan sebagai model pemetaan eksploratif utama untuk
                2019–2025. Evaluasi S2 menggunakan validation; nilai test S1
                tidak boleh dianggap sebagai akurasi S2.
              </p>
              <p>
                IoU RF–GMW dan akurasi titik mengukur hal berbeda. Pemeriksaan
                internal menunjukkan potensi kebingungan spektral pada vegetasi
                daratan Bawean.
              </p>
            </section>
          </>
        )}
        {page === "Metodologi" && (
          <>
            <div className="page-title">
              <div>
                <div className="eyebrow">ALUR PENELITIAN</div>
                <h1>Metodologi</h1>
              </div>
            </div>
            <div className="method-grid">
              {[
                [
                  "01",
                  "AOI dan referensi",
                  "AOI pesisir daratan Gresik dan Bawean, geoBoundaries dan Global Mangrove Watch.",
                ],
                [
                  "02",
                  "Preprocessing",
                  "Sentinel-2 SR, Mei–Oktober, Cloud Score+, SCL, median musiman, minimal 3 observasi.",
                ],
                [
                  "03",
                  "Indeks vegetasi",
                  "NDVI dan EVI; fitur spektral B2, B3, B4, B8, B11, B12.",
                ],
                [
                  "04",
                  "Sampling dan Random Forest",
                  "Split blok spasial, 100 pohon, seed 42, model per tahun. S2 menambah elevasi SRTM dan slope.",
                ],
                [
                  "05",
                  "Analisis perubahan",
                  "Grid UTM 49S, piksel 20 m, area valid bersama dan change detection.",
                ],
                [
                  "06",
                  "Keterbatasan",
                  "NoData bukan kehilangan; indeks bukan kesehatan langsung; label GMW bukan ground truth independen.",
                ],
              ].map(([n, t, d]) => (
                <section className="panel method" key={n}>
                  <span>{n}</span>
                  <h3>{t}</h3>
                  <p>{d}</p>
                </section>
              ))}
            </div>
          </>
        )}
        {page === "Data" && (
          <>
            <div className="page-title">
              <div>
                <div className="eyebrow">DATA PENELITIAN</div>
                <h1>Unduh data</h1>
                <p>
                  Statistik hasil analisis dan metadata. Raster ilmiah asli
                  tetap berada di folder projek.
                </p>
              </div>
            </div>
            <section className="panel downloads">
              {[
                ...(data?.downloads || []),
                ...(data
                  ? [data.aoi, ...(data.admin ? [data.admin] : [])]
                  : []),
              ].map((f) => (
                <a key={f} href={base + f} download>
                  <Icon name="download" />
                  {f}
                  <span>Unduh</span>
                </a>
              ))}
              {!data && <p>Data belum tersedia.</p>}
            </section>
          </>
        )}
        {page === "Tentang" && (
          <>
            <div className="page-title">
              <div>
                <div className="eyebrow">
                  PENGINDERAAN JARAK JAUH · KELOMPOK 4
                </div>
                <h1>Tentang penelitian</h1>
              </div>
            </div>
            <section className="panel chart-panel">
              <h3>
                Analisis Spasial-Temporal Perubahan Luas dan Kondisi Vegetasi
                Mangrove di Pesisir Kabupaten Gresik Tahun 2019–2025
              </h3>
              <p>
                Sentinel-2, NDVI, EVI, dan Random Forest berbasis Google Earth
                Engine. Visualisasi WebGIS menampilkan S2 sebagai hasil
                eksploratif utama dan S1 sebagai baseline pembanding, bukan peta
                definitif.
              </p>
              <p>
                Foto banner:{" "}
                <a href={photoSource} target="_blank" rel="noreferrer">
                  Mangrove Ujungpangkah Gresik
                </a>
                , Pemerintah Jawa Timur (2023), Wikimedia Commons; ditampilkan
                dengan pemotongan CSS.
              </p>
              <p>
                Peta dasar Esri World Imagery atau OpenStreetMap merupakan
                konteks visual, bukan citra Sentinel-2 tahunan penelitian.
              </p>
            </section>
          </>
        )}
      </main>
      <footer>
        <span>
          Mangrove Gresik · Kelompok 4 · Informatika · UPN Veteran Yogyakarta
        </span>
        <span>
          Sentinel-2 / GMW / Random Forest {model} ·{" "}
          {data?.run_id || "data belum tersedia"}
        </span>
      </footer>
    </>
  );
}
const headings: Record<string, string> = {
  year: "Tahun",
  region: "Wilayah",
  mangrove_ha: "Mangrove (ha)",
  coverage_pct: "Cakupan (%)",
  ndvi_mean: "NDVI",
  evi_mean: "EVI",
  common_valid_ha: "Area tetap (ha)",
  common_mangrove_ha: "Mangrove tetap cakupan (ha)",
  common_ndvi_mean: "NDVI",
  common_evi_mean: "EVI",
  start_year: "Awal",
  end_year: "Akhir",
  comparable_ha: "Area valid (ha)",
  gain_ha: "Gain (ha)",
  loss_ha: "Loss (ha)",
  net_ha: "Net (ha)",
  overlap_ha: "Overlap (ha)",
  rf_only_ha: "RF only (ha)",
  gmw_only_ha: "GMW only (ha)",
  jaccard_iou: "IoU",
  n_valid: "Sampel",
  overall_accuracy: "OA",
  macro_f1: "Macro F1",
  kappa: "Kappa",
  mangrove_precision: "Precision",
  mangrove_recall: "Recall",
};
function DataTable({
  title,
  rows,
  columns,
}: {
  title: string;
  rows: RecordRow[];
  columns: string[];
}) {
  return (
    <section className="panel table-panel">
      <h3>{title}</h3>
      {rows.length ? (
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                {columns.map((k) => (
                  <th key={k}>{headings[k] || k}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r, i) => (
                <tr key={i}>
                  {columns.map((k) => (
                    <td key={k}>
                      {typeof r[k] === "number"
                        ? fmt(
                            r[k],
                            [
                              "year",
                              "start_year",
                              "end_year",
                              "n_valid",
                            ].includes(k)
                              ? 0
                              : /ndvi|evi|iou|accuracy|f1|kappa|precision|recall/.test(
                                    k,
                                  )
                                ? 4
                                : 2,
                          )
                        : String(r[k] ?? "—")}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="empty">Data belum tersedia.</p>
      )}
    </section>
  );
}
