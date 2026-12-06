"""Run the labelled questions through the app's real answer pipeline, sequentially.

    uv run --no-editable --group search python -m answer.eval
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from answer import llm
from answer.citations import parse_citations
from answer.evidence import select_evidence
from answer.pipeline import answer_events
from answer.sources import find_sources
from search import Searcher
from search.__main__ import read_questions


def fraction(n: int, d: int) -> float | None:
    return n / d if d else None


def measure(record: dict) -> dict:
    parsed = parse_citations(record.get("answer", ""), len(record.get("sources", [])))
    sentences = parsed.sentences
    citations = [n for s in sentences for n in s.citations]
    supported = sum(s["verdict"] == "supported" for s in record.get("sentences", []))
    counts = {"sentences": len(sentences), "cited_sentences": sum(bool(s.citations) for s in sentences),
              "citations": len(citations), "valid_citations": sum(1 <= n <= len(record["sources"]) for n in citations),
              "supported_sentences": supported}
    return {"question_id": record["question_id"], "question": record["question"],
            "status": record["status"], "seconds": record["seconds"], **counts,
            "citation_coverage": fraction(counts["cited_sentences"], counts["sentences"]),
            "valid_citation_rate": fraction(counts["valid_citations"], counts["citations"]),
            "sentence_support": fraction(supported, counts["sentences"]) if record["status"] == "ok" else None,
            "error": record.get("error", "")}


def run_question(qid: str, question: str, searcher: Searcher) -> dict:
    start = time.monotonic()
    record = {"question_id": qid, "question": question, "status": "ok", "sources": [],
              "evidence": {}, "answer": "", "sentences": []}
    completed = checked = False
    try:
        sources = find_sources(searcher, question, 5, "hybrid")
        selected = select_evidence(question, sources)
        record.update(sources=[s.to_dict() for s in sources], evidence=selected)
        for event in answer_events(question, sources, evidence=selected):
            if event["type"] == "done":
                record["answer"] = event["answer"]
                record["invalid"] = event["invalid"]
                completed = True
            elif event["type"] == "support":
                record["sentences"] = event["sentences"]
                checked = True
            elif event["type"] == "error":
                record.update(status="error", error=f"{event['stage']}: {event['message']}")
        if record["status"] == "ok" and not (completed and checked):
            record.update(status="error", error="Answer or verification did not finish")
    except Exception as error:
        record.update(status="error", error=f"{type(error).__name__}: {error}")
    record["seconds"] = round(time.monotonic() - start, 3)
    return record


def write_summary(records: list[dict], output: Path, metadata: dict) -> dict:
    rows = [measure(r) for r in records]
    total = lambda key: sum(r[key] for r in rows)
    # Micro-averages. Failed checks remain failures, never fabricated support scores.
    checked = [r for r in rows if r["status"] == "ok"]
    aggregate = {"questions": len(rows), "completed": len(checked), "errors": len(rows)-len(checked),
                 "citation_coverage": fraction(total("cited_sentences"), total("sentences")),
                 "valid_citation_rate": fraction(total("valid_citations"), total("citations")),
                 "sentence_support": fraction(sum(r["supported_sentences"] for r in checked), sum(r["sentences"] for r in checked))}
    report = {**metadata, "aggregate": aggregate, "questions": rows}
    (output / "answer_eval.json").write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n")
    with (output / "answer_eval.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    pct = lambda v: "n/a" if v is None else f"{v:.1%}"
    lines = ["# Answer evaluation", "", f"{len(rows)} questions; hybrid search; five sources; {metadata['answer_model']} + {metadata['checker_model']}.",
             "", f"Completed: {len(checked)}. Errors: {len(rows)-len(checked)}.", "",
             "Automated measures, not human accuracy or citation precision/recall:",
             "- Citation coverage: sentences with a citation / all parsed sentences.",
             "- Valid citation rate: in-range citation references / all references (counted per sentence).",
             "- Sentence support: checker-supported sentences / all sentences in completed answers.",
             "- Empty denominators are n/a. Uncited sentences stay in the support denominator.", "",
             f"Overall: coverage {pct(aggregate['citation_coverage'])}; valid citations {pct(aggregate['valid_citation_rate'])}; sentence support {pct(aggregate['sentence_support'])}.", "",
             "| Question | Status | Coverage | Valid citations | Support | Seconds |",
             "|---|---|---|---|---|---|"]
    lines += [f"| {x['question_id']} | {x['status']} | {pct(x['citation_coverage'])} | {pct(x['valid_citation_rate'])} | {pct(x['sentence_support'])} | {x['seconds']:.1f} |" for x in rows]
    lines += ["", "Exact answers, selected evidence, full sources, and verdicts are in `answer_details.jsonl`.",
              "The 30 questions are a small development set, not a held-out benchmark. Model checks do not establish legal correctness or completeness."]
    (output / "answer_eval.md").write_text("\n".join(lines)+"\n")
    return report


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, default=Path("eval/labels.csv"))
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    for model in (llm.answer_model(), llm.check_model()):
        if llm.model_status(model) != "ok":
            raise SystemExit(f"Ollama model is not ready: {model}")
    questions = read_questions(args.labels)
    if not questions:
        raise SystemExit("No questions found")
    searcher = Searcher.from_database()
    searcher.warm_up()
    metadata = {"generated_at": datetime.now(timezone.utc).isoformat(), "method": "hybrid", "k": 5,
                "answer_model": llm.answer_model(), "checker_model": llm.check_model(), "num_ctx": llm.num_ctx(),
                "sections": len(searcher.sections), "labels_sha256": hashlib.sha256(args.labels.read_bytes()).hexdigest()}
    args.out.mkdir(parents=True, exist_ok=True)
    records = []
    with (args.out / "answer_details.jsonl").open("w") as handle:
        for qid, question in questions:
            record = run_question(qid, question, searcher)
            records.append(record)
            handle.write(json.dumps(record, ensure_ascii=False)+"\n"); handle.flush()
            print(f"{qid}: {record['status']} ({record['seconds']:.1f}s)", flush=True)
    report = write_summary(records, args.out, metadata)
    print(json.dumps(report["aggregate"]), flush=True)
    if report["aggregate"]["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
