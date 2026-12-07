#!/usr/bin/env python3
"""Run each scenario for real and record what Router.handle executed, line by line.

    python3 record.py        # writes traces.json; `explorable.py build index.html traces=traces.json` puts it in the page

Every step in the page is a line Python actually ran, with the state of the three parts after it.
"""
import json, os, re, subprocess, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scenarios
from event_router import router as router_mod

ROUTER = router_mod.__file__
SRC = open(ROUTER).read().splitlines()
FIRST = next(i for i, l in enumerate(SRC, 1) if "def handle" in l)
LAST = len(SRC)


def record(fn):
    parts, steps, pending = {}, [], []

    def snap():
        s, q, b = parts["s"], parts["q"], parts["b"]
        return {
            "rows": list(s.rows), "db_down": s.down,
            "messages": [m["id"] for m in q.messages], "queue_down": q.down,
            "deliveries": [{"attempt": d.attempt, "acked": d.acked} for d in b.deliveries],
        }

    def flush(outcome=None):
        if pending:
            line = pending.pop()
            steps.append({"line": line, "delivery": len(parts["b"].deliveries), "state": snap(), **({"raised": outcome} if outcome else {})})

    def tracer(frame, event, arg):
        if frame.f_code.co_filename != ROUTER or frame.f_code.co_name != "handle":
            return None
        if event == "line":
            flush(); pending.append(frame.f_lineno)
        elif event == "exception":
            flush("%s unavailable" % arg[1]); 
        elif event == "return":
            flush()
        return tracer

    def watch(s, q, b):
        parts.update(s=s, q=q, b=b)

    sys.settrace(tracer)
    try:
        store, queue, broker, results = fn(watch)
    finally:
        sys.settrace(None)
    return {"steps": steps, "results": results, "final": snap()}


def main():
    out = {
        "recorded_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "file": "event_router/router.py",
        "first_line": FIRST,
        "source": SRC[FIRST - 1:LAST],
        "event": scenarios.EVENT,
        "scenarios": {name: record(fn) for name, fn in scenarios.ALL.items()},
    }
    json.dump(out, open(os.path.join(HERE, "traces.json"), "w"), indent=1)
    for name, sc in out["scenarios"].items():
        print(name, sc["results"], [(s["delivery"], s["line"], s.get("raised", "")) for s in sc["steps"]])


if __name__ == "__main__":
    main()
