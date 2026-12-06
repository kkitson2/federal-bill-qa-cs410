import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { parseComparison } from "./evaluation.ts";

test("Group 2 comparison still exposes all methods and 30 questions", () => {
  const report = parseComparison(readFileSync(new URL("../../results/comparison.md", import.meta.url), "utf8"));
  assert.equal(report.methods.length, 8);
  assert.equal(report.questions.length, 30);
  assert.ok(report.measures.includes("nDCG@10 (score.py)"));
  assert.ok(report.methods.every(m => Object.values(m.scores).every(Number.isFinite)));
});
