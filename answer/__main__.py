"""Command line: serve the app's HTTP API.

    uv run --no-editable python -m answer serve                       # http://127.0.0.1:8420
    ANSWER_BACKEND=stub uv run --no-editable python -m answer serve   # sample answers, no model

Settings come from the environment, then .env (see answer/README.md). ANSWER_BACKEND=ollama needs
the answer pipeline; until it exists, use stub.
"""

from __future__ import annotations

import argparse
import errno
import logging
import os
from collections.abc import Callable
from pathlib import Path

from dotenv import load_dotenv

from answer import llm, stub
from answer.server import DEFAULT_PORT, AnswerStage, make_server
from search import Searcher


def backend(name: str) -> tuple[AnswerStage, Callable[[str], str]]:
    if name == "stub":
        return stub.answer_events, lambda model: "stub"
    if name == "ollama":
        try:
            from answer.pipeline import answer_events
        except ModuleNotFoundError as error:
            raise RuntimeError(f"ANSWER_BACKEND=ollama needs {error.name}, which is missing. "
                               "Use ANSWER_BACKEND=stub until it exists.") from error
        return answer_events, llm.model_status
    raise ValueError(f"ANSWER_BACKEND must be stub or ollama, not {name!r}")


def serve(args: argparse.Namespace) -> None:
    name = os.getenv("ANSWER_BACKEND", "ollama")
    stage, model_status = backend(name)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    searcher = Searcher.from_database()
    if not args.no_warm_up:
        searcher.warm_up()

    try:
        server = make_server(searcher, stage, model_status, args.host, args.port)
    except OSError as error:
        if error.errno != errno.EADDRINUSE:
            raise
        raise OSError(f"port {args.port} is in use. Is the server already running?") from error

    models = ", ".join(f"{m}: {model_status(m)}" for m in (llm.answer_model(), llm.check_model()))
    print(f"Serving {len(searcher.sections)} sections on http://{args.host}:{server.server_port} "
          f"with ANSWER_BACKEND={name} ({models}). Ctrl+C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main(argv: list[str] | None = None) -> None:
    load_dotenv(Path.cwd() / ".env", override=False)
    parser = argparse.ArgumentParser(prog="python -m answer", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("serve", help="Run the app's HTTP API")
    run.add_argument("--host", default="127.0.0.1")
    run.add_argument("--port", type=int, default=DEFAULT_PORT)
    run.add_argument("--no-warm-up", action="store_true",
                     help="Load the embedding model on the first query instead")

    args = parser.parse_args(argv)
    try:
        serve(args)
    except (ValueError, RuntimeError, OSError) as error:
        raise SystemExit(f"error: {error}") from None


if __name__ == "__main__":
    main()
