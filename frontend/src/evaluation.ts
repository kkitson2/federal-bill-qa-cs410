export type MethodScores = { method: string; scores: Record<string, number> };

export type PairedTest = {
  a: string;
  b: string;
  diff: number;
  wins: number;
  losses: number;
  ties: number;
  signP: number;
  wilcoxonP: number;
};

export type Comparison = {
  measures: string[];
  methods: MethodScores[];
  tests: PairedTest[];
  questions: { id: string; scores: Record<string, number> }[];
};

type Table = { header: string[]; rows: string[][] };

function tables(md: string): Table[] {
  const result: Table[] = [];
  let current: Table | null = null;
  for (const line of md.split("\n")) {
    if (!line.startsWith("|")) {
      current = null;
      continue;
    }
    const cells = line.trim().slice(1, -1).split("|").map((cell) => cell.trim());
    if (cells.every((cell) => /^:?-+:?$/.test(cell))) continue;
    if (current) {
      current.rows.push(cells);
    } else {
      current = { header: cells, rows: [] };
      result.push(current);
    }
  }
  return result;
}

function table(all: Table[], first: string): Table {
  const found = all.find((t) => t.header[0] === first);
  if (!found) throw new Error(`comparison.md has no table starting with "${first}"`);
  return found;
}

function byColumn(header: string[], row: string[]): Record<string, number> {
  return Object.fromEntries(header.slice(1).map((name, i) => [name, Number(row[i + 1])]));
}

export function parseComparison(md: string): Comparison {
  const all = tables(md);
  const summary = table(all, "Method");
  const paired = table(all, "A vs B");
  const perQuestion = table(all, "Question");

  return {
    measures: summary.header.slice(1),
    methods: summary.rows.map((row) => ({ method: row[0], scores: byColumn(summary.header, row) })),
    tests: paired.rows
      .filter((row) => row[1] === "nDCG@10")
      .map(([pair, , diff, record, signP, wilcoxonP]) => {
        const [a, b] = pair.split(" vs ");
        const [wins, losses, ties] = record.split("/").map(Number);
        return { a, b, diff: Number(diff), wins, losses, ties, signP: Number(signP), wilcoxonP: Number(wilcoxonP) };
      }),
    questions: perQuestion.rows.map((row) => ({ id: row[0], scores: byColumn(perQuestion.header, row) })),
  };
}

export function parseCsv(text: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let quoted = false;

  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') {
        field += '"';
        i++;
      } else if (c === '"') {
        quoted = false;
      } else {
        field += c;
      }
    } else if (c === '"') {
      quoted = true;
    } else if (c === ",") {
      row.push(field);
      field = "";
    } else if (c === "\n") {
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
    } else if (c !== "\r") {
      field += c;
    }
  }
  if (field || row.length) {
    row.push(field);
    rows.push(row);
  }
  return rows;
}

export function parseQuestions(csv: string): Record<string, string> {
  const [header, ...rows] = parseCsv(csv);
  const id = header.indexOf("question_id");
  const question = header.indexOf("question");
  const result: Record<string, string> = {};
  for (const row of rows) result[row[id]] ??= row[question];
  return result;
}

export const GRADES = ["Correct overall", "Partly correct", "Incorrect / off-target"] as const;
export type Grade = (typeof GRADES)[number];
export type Review = { grade: Grade; reason: string };

export function parseReview(csv: string): Record<string, Review> {
  const [header, ...rows] = parseCsv(csv);
  const [id, grade, reason] = ["question_id", "grade", "reason"].map((name) => {
    const i = header.indexOf(name);
    if (i === -1) throw new Error(`answer_review.csv has no ${name} column`);
    return i;
  });
  const result: Record<string, Review> = {};
  for (const row of rows) {
    if (!(GRADES as readonly string[]).includes(row[grade]))
      throw new Error(`${row[id]}: unknown grade "${row[grade]}"`);
    result[row[id]] = { grade: row[grade] as Grade, reason: row[reason] };
  }
  return result;
}