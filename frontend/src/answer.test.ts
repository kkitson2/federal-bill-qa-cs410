import test from "node:test";
import assert from "node:assert/strict";
import { markerRuns } from "./answer.ts";

test("NOT-CHANGED tags are hidden and their text is shown plainly", () => {
  const runs = markerRuns("[NOT-CHANGED]Kept text [ADDED]new[/ADDED][/NOT-CHANGED]");
  assert.equal(runs.map((r) => r.text).join(""), "Kept text new");
  assert.deepEqual(runs.map((r) => r.added), [false, true]);
  assert.ok(runs.every((r) => !r.deleted && !r.table));
});
