export type Version = {
  section_id: string;
  package_id: string;
  version_label: string;
  source_url: string;
  rank: number;
  score: number;
};

export type Source = {
  n: number;
  bill: string;
  number: string;
  heading: string;
  citation: string;
  text: string;
  text_version: string;
  versions: Version[];
};

export type Verdict = "supported" | "unsupported" | "uncited";

export type Sentence = { text: string; citations: number[]; verdict: Verdict };

export type AnswerEvent =
  | { type: "sources"; sources: Source[] }
  | { type: "token"; text: string }
  | { type: "done"; answer: string; cited: number[]; invalid: number[] }
  | {
      type: "support";
      sentences: Sentence[];
      supported: number;
      total: number;
    }
  | { type: "error"; stage: "llm" | "checker" | "server"; message: string };

export type ModelStatus = "ok" | "stub" | "not pulled" | "unreachable";

export type Health = {
  search: {
    status: "ok";
    sections: number;
    methods: string[];
    default_method: string;
    default_k: number;
  };
  llm: { status: ModelStatus; model: string };
  checker: { status: ModelStatus; model: string };
};

export type HealthState =
  | { status: "loading" }
  | { status: "ok"; report: Health }
  | { status: "unreachable" };

export type Ask = { question: string; k?: number; method?: string };

export async function* askQuestion(
  ask: Ask,
  signal?: AbortSignal,
): AsyncGenerator<AnswerEvent> {
  const response = await fetch("/api/answer", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(ask),
    signal,
  });

  if (!response.ok) {
    const { error } = (await response.json().catch(() => ({}))) as {
      error?: string;
    };
    throw new Error(error ?? `The server answered ${response.status}.`);
  }
  if (!response.body) return;

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) return;
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";
    for (const line of lines) {
      if (line.trim()) yield JSON.parse(line);
    }
  }
}

export async function getHealth(signal?: AbortSignal): Promise<Health> {
  const response = await fetch("/api/health", { signal });
  if (!response.ok) throw new Error(`The server answered ${response.status}.`);
  return (await response.json()) as Health;
}
