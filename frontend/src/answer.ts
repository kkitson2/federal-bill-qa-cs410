import type { AnswerEvent, Sentence, Source, Verdict } from "./api.ts";
export type Segment = { text: string; verdict: Verdict | null };

export function segments(
  text: string,
  sentences: Sentence[] | null,
): Segment[] {
  if (!sentences) return [{ text, verdict: null }];

  const result: Segment[] = [];
  let from = 0;
  for (const sentence of sentences) {
    const at = text.indexOf(sentence.text, from);
    if (at === -1) continue;
    if (at > from) result.push({ text: text.slice(from, at), verdict: null });
    result.push({ text: sentence.text, verdict: sentence.verdict });
    from = at + sentence.text.length;
  }
  if (from < text.length)
    result.push({ text: text.slice(from), verdict: null });
  return result;
}

export function splitCitations(text: string): (string | number)[] {
  return text
    .split(/\[(\d+)\]/)
    .map((part, i) => (i % 2 === 1 ? Number(part) : part))
    .filter((part) => part !== "");
}

export type Status =
  | "searching"
  | "answering"
  | "checking"
  | "done"
  | "error"
  | "interrupted";

export type AnswerError = {
  stage: "request" | "llm" | "checker" | "server";
  message: string;
};

export type AnswerState = {
  status: Status;
  sources: Source[];
  text: string;
  cited: number[] | null;
  invalid: number[];
  support: { sentences: Sentence[]; supported: number; total: number } | null;
  error: AnswerError | null;
};

export type AnswerAction =
  | AnswerEvent
  | { type: "fail"; message: string }
  | { type: "end" };

export const initialAnswer: AnswerState = {
  status: "searching",
  sources: [],
  text: "",
  cited: null,
  invalid: [],
  support: null,
  error: null,
};

export function answerReducer(
  state: AnswerState,
  action: AnswerAction,
): AnswerState {
  switch (action.type) {
    case "sources":
      return { ...state, status: "answering", sources: action.sources };
    case "token":
      return { ...state, text: state.text + action.text };
    case "done":
      return {
        ...state,
        status: "checking",
        text: action.answer,
        cited: action.cited,
        invalid: action.invalid,
      };
    case "support": {
      const { sentences, supported, total } = action;
      return {
        ...state,
        status: "done",
        support: { sentences, supported, total },
      };
    }
    case "error":
      return {
        ...state,
        status: "error",
        error: { stage: action.stage, message: action.message },
      };
    case "fail":
      return {
        ...state,
        status: "error",
        error: { stage: "request", message: action.message },
      };
    case "end":
      return state.status === "done" || state.status === "error"
        ? state
        : { ...state, status: "interrupted" };
  }
}

export type Run = {
  text: string;
  added: boolean;
  deleted: boolean;
  table: boolean;
};

// NOT-CHANGED marks text a version left as it was: drop the tag, show the text plainly.
const MARKER = /\[(\/?)(ADDED|DELETED|TABLE|NOT-CHANGED)\]/g;

export function markerRuns(text: string): Run[] {
  const depth = { ADDED: 0, DELETED: 0, TABLE: 0, "NOT-CHANGED": 0 };
  const runs: Run[] = [];
  let from = 0;

  const flush = (end: number) => {
    if (end > from) {
      runs.push({
        text: text.slice(from, end),
        added: depth.ADDED > 0,
        deleted: depth.DELETED > 0,
        table: depth.TABLE > 0,
      });
    }
  };

  for (const match of text.matchAll(MARKER)) {
    flush(match.index);
    const kind = match[2] as keyof typeof depth;
    depth[kind] = match[1] ? Math.max(0, depth[kind] - 1) : depth[kind] + 1;
    from = match.index + match[0].length;
  }
  flush(text.length);
  return runs;
}

export function billCounts(sources: Source[]): { bill: string; count: number }[] {
  const counts = new Map<string, number>();
  for (const { bill } of sources) counts.set(bill, (counts.get(bill) ?? 0) + 1);
  return [...counts]
    .map(([bill, count]) => ({ bill, count }))
    .sort((a, b) => b.count - a.count);
}

const CITATION = /\s*\[(\d+)\]/g;

export function withoutCitations(text: string): string {
  return text.replace(CITATION, "");
}

export function citationsIn(text: string): number[] {
  return [...new Set([...text.matchAll(CITATION)].map((m) => Number(m[1])))];
}

export const STEPS = ["Search", "Read", "Write", "Check"] as const;

export function answerStep(state: AnswerState): number {
  const { status, error, text, cited, support } = state;
  if (support) return 4;
  if (cited !== null) return 3;
  if (text) return 2;
  if (status === "searching" || error?.stage === "request") return 0;
  return 1;
}