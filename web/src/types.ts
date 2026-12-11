export type Bounds = [[number, number], [number, number]];
export type Kind =
  | "classification"
  | "full"
  | "ndvi"
  | "evi"
  | "change"
  | "overlap"
  | "count";
export type Region = "all" | "mainland" | "bawean";
export interface Layer {
  id: string;
  year: number | null;
  kind: Kind;
  url: string;
  bounds: Bounds;
  region?: Region;
}
export interface Annual {
  year: number;
  valid_ha: number;
  mangrove_ha: number;
  coverage_pct: number;
  ndvi_mean: number | null;
  evi_mean: number | null;
}
export interface Change {
  start_year: number;
  end_year: number;
  comparable_ha: number;
  gain_ha: number;
  loss_ha: number;
  stable_mangrove_ha: number;
  stable_non_ha: number;
  net_ha: number;
  stable_ndvi_delta: number | null;
  stable_evi_delta: number | null;
}
export interface Metric {
  year: number;
  n_requested: number;
  n_valid: number;
  overall_accuracy: number;
  macro_f1: number;
  mangrove_precision: number;
  mangrove_recall: number;
  mangrove_f1: number;
  kappa: number | null;
  confusion_matrix: number[][];
}
export type RecordRow = Record<string, number | string | null>;
export interface Manifest {
  schema_version: 1;
  status: "results";
  run_id: string;
  model?: string;
  aoi: string;
  admin?: string | null;
  annual: Annual[];
  change: Change;
  metrics: Metric[];
  layers: Layer[];
  extras?: Record<string, RecordRow[]>;
  downloads?: string[];
}
