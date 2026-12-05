// 화면 데이터 모양(docs/ui_design/jdt-ui-handoff.md 2장). scripts/ui/build_ui_data.py의 출력과 같다.

export type Status = 'MET' | 'NOT_MET' | 'INDETERMINATE' | 'NO_INFORMATION' | 'NOT_COLLECTED';
export type AnchorSource = 'tourapi' | 'foodservice' | 'parking';
export type SourceCode = AnchorSource | 'accessibility' | 'pettour';
export type CategoryGroup = 'tour' | 'food' | 'parking';
export type CrsStatus = 'declared_wgs84' | 'assumed_wgs84_unverified';

export interface Category {
  concept: string;
  label: string;
  group: CategoryGroup;
}

export interface Area {
  code: string;
  level: string;
  group_code: string | null;
  label: string | null;
  group_label: string | null;
}

export interface Location {
  lat: string;
  lng: string;
  crs: CrsStatus;
}

export interface PetSummary {
  status: Status;
  qualifier: string;
  reason: string;
}

export interface AccSummary {
  summary: Status;
  reason: string;
  text_items: string[];
  met_items: string[];
  not_met_items: string[];
  no_information_count: number;
  not_collected_count: number;
}

export interface ParkingSummary {
  status: Status;
  reason: string;
  candidate_count: number;
}

export interface HoursSummary {
  status: Status;
  reason: string;
}

export interface PlaceSummary {
  place_id: string;
  name: string;
  name_key: string;
  anchor_source: AnchorSource;
  category: Category;
  area: Area;
  address: { text: string; type: string };
  location: Location | null;
  sources: SourceCode[];
  cond: {
    PET_ACCOMPANY?: PetSummary;
    ACCESSIBILITY?: AccSummary;
    PUBLIC_PARKING_WITHIN_300M?: ParkingSummary;
    OPERATING_HOURS: HoursSummary;
  };
  image_thumb: string | null;
  identity_candidate_count: number;
  parking_of_count?: number;
}

export interface Observation {
  observation_id: string;
  source_record_key: string;
  source_field: string;
  raw_value: string;
  status: Status;
  reason: string;
  qualifier?: string;
}

/** 기본값이 빠진 모양: qualifier ""·conflict "NONE"·observations []. */
export interface ConditionView {
  condition: string;
  status: Status;
  reason: string;
  resolution_rule: string;
  derived: 'observed' | 'default';
  qualifier?: string;
  conflict?: string;
  observations?: Observation[];
}

export interface SourceRecordView {
  source_record_key: string;
  source: SourceCode;
  dataset_id: string;
  dataset_title: string;
  provider: string;
  license: string;
  license_status: 'stated' | 'unconfirmed';
  retrieved_at: string;
  source_id: string;
  source_natural_id: string;
  clean_file: string;
  clean_row_id: string;
  clean_row_sha1: string;
  row_hash_verified: boolean;
  lifecycle: string;
  name: string;
  link_basis: 'ANCHOR' | 'SHARED_CONTENT_ID';
  decision_source: string;
  link_status: string;
  evidence: string;
}

export interface NearbyParking {
  relation_id: string;
  parking_place_id: string;
  parking_name: string | null;
  parking_category: string | null;
  parking_address: string | null;
  rank: number;
  distance_m: string;
  crs_status: string;
  evidence: string;
}

export interface ParkingOf {
  relation_id: string;
  place_id: string;
  place_name: string | null;
  place_category: string | null;
  rank: number;
  distance_m: string;
  crs_status: string;
}

export interface IdentityCandidate {
  candidate_id: string;
  evaluation_id: string;
  this_record: string;
  other_record: string;
  other_place_id: string;
  other_name: string | null;
  other_source: SourceCode;
  relation_kind: string;
  basis: string;
  confidence_grade: string;
  ambiguous: 'Y' | 'N';
  identity_decision: string;
  decision_source: string;
  review_state: string;
  distance_m: string;
  name_similarity: string;
  address_similarity: string;
  legacy_status: string;
  legacy_candidate_status: string;
  legacy_method: string;
  legacy_note: string;
}

export interface MatchEvaluation {
  evaluation_id: string;
  subject_record: string;
  target_source: string;
  state: 'EVALUATED' | 'NOT_EVALUATED';
  outcome: string;
  candidate_count_recorded: string;
  method: string;
  note: string;
  legacy_mapping_status: string;
  legacy_recorded_on: string;
}

export interface ImageView {
  url: string;
  license_code: string;
  license_label: string;
  source_label: string;
}

export interface PlaceDetail extends PlaceSummary {
  iri: string;
  place_status: 'ACTIVE' | 'MERGED' | 'SPLIT' | 'RETIRED';
  source_record_count: number;
  source_records: SourceRecordView[];
  conditions: ConditionView[];
  nearby_parking: NearbyParking[];
  parking_of: ParkingOf[];
  identity: IdentityCandidate[];
  evaluations: MatchEvaluation[];
  image: ImageView | null;
  image_status: { status: string; original_url: string | null; license_code: string | null } | null;
  updated_at: { value: string; semantics: string; field: string } | null;
  verification: { crs_status: string; addr_type: string; addr_validation: string; area_level: string; k1_match_status: string };
  parking_attrs: Record<string, string> | null;
  food_attrs: { business_type: string; license_date: string; license_date_semantics: string; hygiene_grade: string } | null;
  pet_detail: Record<string, string> | null;
  sample: { selected: boolean; reason: string } | null;
  formats: { xml: boolean; jsonld: boolean };
}

export interface FeatureEntry {
  id: string;
  route: string;
  label: string;
  status: 'live' | 'needs-data' | 'planned';
  stage: string | null;
  needs: string[];
  source?: string;
  purpose?: string;
  questions?: string[];
  rule?: string;
  model?: {
    classes: Record<string, string>;
    properties: Record<string, [string, string, string]>;
    rules: string[];
  };
}

export interface AccItemMeta {
  field: string;
  label: string;
  verification: string;
}

export interface Meta {
  schema: string;
  schema_version: string;
  dataset: 'full' | 'sample';
  contract_version: string;
  contract_manifest_sha256: string;
  scope: { places: number; tourapi: number; foodservice: number; parking: number; source_records: number; with_location: number };
  full_scope: { places: number; tourapi: number; foodservice: number; parking: number };
  condition_denominators: Record<string, number>;
  status_counts: Record<string, Record<Status, number>>;
  retrieved_at: Record<string, string>;
  sources: Record<string, { dataset_id: string; clean: string }>;
  categories: { concept: string; label: string; parent: string; group: CategoryGroup; count: number }[];
  areas: { code8: string; label: string; count: number }[];
  area_unknown_count: number;
  acc_groups: { id: string; label: string; items: AccItemMeta[] }[];
  features: FeatureEntry[];
  sample_place_ids: string[];
  relation_constants: Record<string, string>;
  relation_evidence_by_rank: Record<string, string>;
  images: { shown: number; status_counts: Record<string, number> };
  reason_codes: Record<string, string>;
  resolution_rules: Record<string, string>;
  inputs: { path: string; sha256?: string; sha256_lf?: string; role: string }[];
  output_digest: string;
  output_files: number;
  places_index_bytes: { raw: number; gzip: number };
  notes: string[];
}

export interface BuildInfo {
  generated_at: string;
  command: string;
  git: { head: string; branch: string };
}

export interface PlacesIndex {
  schema: string;
  dataset: string;
  count: number;
  places: PlaceSummary[];
}

export interface DatasetRow {
  dataset_id: string;
  title: string;
  provider: string;
  portal_url: string;
  api_or_file: string;
  license: string;
  retrieved_at: string;
  row_count: string;
  key_columns: string;
  linking_keys: string;
  notes: string;
  gunsan_count: number | null;
  gunsan_count_basis: string;
  license_status: 'stated' | 'unconfirmed';
  portal_href: string | null;
  portal_status: 'stated' | 'unconfirmed';
  place_registered: boolean;
}

export interface SourceLinkRow {
  place_id: string;
  place_name: string | null;
  source_record_key: string;
  source: SourceCode;
  record_name: string;
  link_basis: string;
  decision_source: string;
  link_status: string;
  evidence: string;
}

export interface CandidateRow extends Record<string, string | null> {
  candidate_id: string;
  left_record: string;
  right_record: string;
  left_place_id: string;
  right_place_id: string;
  left_name: string | null;
  right_name: string | null;
}

export interface EvaluationRow extends Record<string, string | null> {
  evaluation_id: string;
  subject_record: string;
  subject_place_id: string;
  subject_name: string | null;
}

export interface NearbyRow {
  relation_id: string;
  subject_place_id: string;
  subject_name: string | null;
  object_place_id: string;
  object_name: string | null;
  rank: number;
  distance_m: string;
  crs_status: string;
}

export interface CoverageRow {
  condition: string;
  group: string;
  item: string | null;
  applies_to: string;
  applicable_places: number;
  applicable_by_source: Record<string, number>;
  excluded_places: number;
  excluded_reason: string;
  counts: Record<Status, number>;
}

export interface Coverage {
  dataset: string;
  conditions: CoverageRow[];
  place_level: Record<string, { applicable_places: number; excluded_places: number; counts: Record<Status, number> }>;
  pet_met_qualifiers: Record<string, number>;
  source: string;
}

export interface ColumnRow {
  dataset_id: string;
  column_order: string;
  column_name: string;
  korean_name: string;
  logical_type: string;
  null_rate: string;
  unique_count: string;
  linking_key: string;
  source_column: string;
  transformation: string;
  description: string;
  verification_status: string;
  stage: string;
  file_path: string;
}

export interface CheckLog {
  id: string;
  title: string;
  path: string;
  sha256: string;
  command: string;
  rows: { check_id: string; item: string; result: string; detail: string }[];
}

export interface KMetric {
  dataset: string;
  key: string;
  metric: string;
  numerator: string;
  denominator: string;
  rate_pct: string;
  note: string;
}

export interface Quality {
  logs: CheckLog[];
  k_metric_pairs: { dataset: string; key: string; holding: KMetric | null; validation: KMetric | null; validation_label: string }[];
  k_metrics: KMetric[];
  k_metrics_path: string;
}

export interface Snippet {
  start: number;
  end: number;
  text: string;
}

export interface FieldMapRow {
  info: string;
  xml: string;
  jsonld: string;
  compare: string;
  xml_lines: [number, number][];
  jsonld_lines: [number, number][];
  value_check: '같은 값' | '값 다름' | null;
}

export interface FormatDoc {
  place_id: string;
  name: string;
  xml: Snippet[];
  jsonld: Snippet[];
  field_map: FieldMapRow[];
  meta: {
    xml_file: string;
    xml_sha256: string;
    xml_contract_version: string;
    xml_manifest_sha256: string;
    xml_namespace: string;
    xsd: string;
    dtd: string;
    jsonld_file: string;
    jsonld_sha256: string;
    jsonld_context: string;
    jsonld_context_protected?: boolean;
    jsonld_context_file: string;
    validation: {
      generated: { dtd: string | null; xsd: string | null; error?: string };
      logs: { check_id: string; result: string; item: string; detail: string; log: string }[];
    };
  };
}

export interface FormatsIndex {
  places: { place_id: string; name: string; reason: string }[];
}

export interface HomeData {
  hero: PlaceDetail;
  links_place: PlaceDetail;
  frame: PlaceSummary[];
  status_examples: {
    status: Status;
    place_id: string | null;
    name?: string;
    condition?: string;
    reason?: string;
    qualifier?: string;
    raw_values?: string[];
    count?: number;
  }[];
}
