export type EvidenceEvent = {
  label: string;
  passed: boolean;
  output: string;
  seconds?: number;
  counts?: string;
  count?: number | null;
  offset_seconds?: number;
  span_id?: string;
};
export type Run = {
  id: string;
  study?: {
    repo: string;
    folder: string;
    base: string;
    digest: string;
    license: string;
    resolved: boolean;
    control: boolean;
    generation: number;
    calls: number;
    existing: number;
    introduced: number;
    extra: {
      passed: boolean;
      count: number | null;
      output: string;
      seconds: number;
    } | null;
    revision?: { patch: string; probes: number };
  };
  case_id: string;
  title: string;
  issue: string;
  kind: string;
  strategy: string;
  backend: string;
  model?: string;
  status: string;
  review: string;
  seconds: number;
  created_at: number;
  patch: string;
  candidate_source?: string;
  events: EvidenceEvent[];
  trace_id?: string;
  stage?: string;
  error?: string;
  repository?: string;
  source_file?: string;
  pull_request_url?: string;
  tokens?: {
    input_tokens?: number;
    output_tokens?: number;
    model_digest?: string;
  };
};
export type Case = { id: string; title: string; issue: string };
export type State = { runs: Run[]; cases: Case[]; token?: string };
export type Runtime = {
  ollama: boolean;
  docker: boolean;
  kubernetes: boolean;
  models: string[];
  repositories: string[];
  github_auth: string;
};
