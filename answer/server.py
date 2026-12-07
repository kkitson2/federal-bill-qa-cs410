"""HTTP API for the app: sources and streamed, cited answers.
    uv run --no-editable python -m answer serve            # http://127.0.0.1:8420
    GET  /api/health                                -> {"search", "llm", "checker"}
    POST /api/search  {"question", "k", "method"}   -> {"question", "method", "k", "sources"}
    POST /api/answer  {"question", "k", "method"}   -> NDJSON events, one per line
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Iterator
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from answer import llm
from answer.sources import Source, find_sources
from search import DEFAULT_METHOD, METHODS, Searcher

DEFAULT_PORT = 8420
DEFAULT_K = 5
MAX_BODY = 64 * 1024
DISCONNECTED = (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)  # the client left
log = logging.getLogger("answer.server")

AnswerStage = Callable[[str, list[Source]], Iterator[dict]]


class BadRequest(ValueError):
    pass


def make_handler(searcher: Searcher, answer_stage: AnswerStage,
                 model_status: Callable[[str], str] = llm.model_status):
    class Handler(BaseHTTPRequestHandler):
        server_version = "BillAnswer/1.0"

        def _send(self, status: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _body(self) -> dict:
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                raise BadRequest("bad Content-Length") from None
            if length < 0:  # read(-1) would wait until the client closes the connection
                raise BadRequest("bad Content-Length")
            if length > MAX_BODY:
                raise BadRequest("request body too large")
            try:
                data = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                raise BadRequest("body must be JSON") from None
            if not isinstance(data, dict):
                raise BadRequest("body must be a JSON object")
            return data

        def _find(self, data: dict) -> tuple[str, int, str, list[Source]]:
            question = data.get("question")
            k = data.get("k", DEFAULT_K)
            method = data.get("method", DEFAULT_METHOD)
            return question, k, method, find_sources(searcher, question, k, method)

        def _health(self) -> None:
            self._send(HTTPStatus.OK, {
                "search": {"status": "ok", "sections": len(searcher.sections),
                            "methods": list(METHODS), "default_method": DEFAULT_METHOD, 'default_k': DEFAULT_K},
                "llm": {"status": model_status(llm.answer_model()), "model": llm.answer_model()},
                "checker": {"status": model_status(llm.check_model()), "model": llm.check_model()},
            })

        def _search(self) -> None:
            question, k, method, sources = self._find(self._body())
            self._send(HTTPStatus.OK, {"question": question, "method": method, "k": k,
                                       "sources": [s.to_dict() for s in sources]})
        def _event(self, event: dict) -> None:
            self.wfile.write((json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8"))
            self.wfile.flush()

        def _answer(self) -> None:
            question, _, _, sources = self._find(self._body())
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.end_headers()

            events = answer_stage(question, sources)
            try:
                self._event({"type": "sources", "sources": [s.to_dict() for s in sources]})
                for event in events:
                    self._event(event)
            except DISCONNECTED:
                log.info("client closed the answer stream")
            except Exception:  # headers are sent: report in the stream, not as a 500
                log.exception("answer stage failed")
                self._event({"type": "error", "stage": "server", "message": "internal error, see server log"})
            finally:
                events.close()


        def _route(self, routes: dict[str, Callable[[], None]]) -> None:
            path = urlparse(self.path).path.rstrip("/") or "/"
            try:
                try:
                    if path in routes:
                        routes[path]()
                    else:
                        self._send(HTTPStatus.NOT_FOUND, {"error": f"No route {self.command} {path}"})
                except DISCONNECTED:
                    raise
                except ValueError as error:
                    self._send(HTTPStatus.BAD_REQUEST, {"error": str(error)})
                except Exception:  # keep the server up; details go to the server log only
                    log.exception("request failed")
                    self._send(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "internal error, see server log"})
            except DISCONNECTED:  # also catches a failed 400/500 reply: they leave the inner try
                log.info("client closed the connection during %s %s", self.command, path)

        def do_GET(self) -> None:
            self._route({"/api/health": self._health})

        def do_POST(self) -> None:
            self._route({"/api/search": self._search, "/api/answer": self._answer})

        def log_message(self, fmt: str, *args) -> None:
            log.info("%s - %s", self.address_string(), fmt % args)

    return Handler


def make_server(searcher: Searcher, answer_stage: AnswerStage,
                model_status: Callable[[str], str] = llm.model_status,
                host: str = "127.0.0.1", port: int = DEFAULT_PORT) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), make_handler(searcher, answer_stage, model_status))
