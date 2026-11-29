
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
  versions: Version[];
};

export type Verdict = "supported" | "unsupported" | "uncited";

export type AnswerEvent =
  | { type: "sources"; sources: Source[] }
  | { type: "token"; text: string }
  | { type: "done"; answer: string; cited: number[]; invalid: number[] }
  | {
      type: "support";
      sentences: { text: string; citations: number[]; verdict: Verdict }[];
      supported: number;
      total: number;
    }
  | { type: "error"; stage: "search" | "llm" | "checker"; message: string };
