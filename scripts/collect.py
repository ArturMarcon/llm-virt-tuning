#!/usr/bin/env python3
"""Collect LLM responses for prompts P1-P4 (Section 4.4 of the paper).

Each call is a fresh, single-turn request with no system prompt and no chat
history, sent to an OpenAI-compatible chat completions endpoint. If a model
answers with a clarifying question, one pre-written follow-up asking it to
proceed is sent. Every response gets a random hash so it can be graded blind.

Outputs:
  data/raw/<hash>.json    full record (model, API id, prompt, run, timestamps, messages)
  data/blind/<hash>.md    prompt id + response text only, used for grading

Usage:
  export OPENROUTER_API_KEY=...  GEMINI_API_KEY=...
  python3 scripts/collect.py                  # all models, prompts, runs
  python3 scripts/collect.py --models Gemini --prompts P2 --runs 1
"""
import argparse
import json
import os
import pathlib
import re
import secrets
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROMPT_IDS = ["P1", "P2", "P3", "P4"]
MAX_RETRIES = 5


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def strip_comments(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S).strip()


def build_prompt(pid):
    context = strip_comments(read("prompts/context.md"))
    if "TODO" in context:
        raise SystemExit("prompts/context.md still has TODO placeholders; fill in the software versions first.")
    return context + "\n\n" + read(f"prompts/{pid}.md").strip()


def chat(model_cfg, messages):
    key = os.environ.get(model_cfg["key_env"])
    if not key:
        raise SystemExit(f"Missing API key in ${model_cfg['key_env']}")
    body = json.dumps({"model": model_cfg["api_id"], "messages": messages}).encode()
    req = urllib.request.Request(
        model_cfg["base_url"].rstrip("/") + "/chat/completions",
        data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    retries = 0
    while True:
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                data = json.load(r)
            choice = data["choices"][0]
            return choice["message"]["content"], choice.get("finish_reason"), retries
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, KeyError) as e:
            retries += 1
            if retries > MAX_RETRIES:
                raise RuntimeError(f"giving up after {MAX_RETRIES} retries: {e}")
            wait = 10 * retries
            print(f"    transient error ({e}); retry {retries} in {wait}s")
            time.sleep(wait)


def is_clarifying_question(text):
    """Heuristic: a short answer that ends in a question and has no config block."""
    t = text.strip()
    return len(t.split()) < 150 and t.endswith("?") and "```" not in t


def main():
    cfg = json.loads(read("models.json"))
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=list(cfg["models"]))
    ap.add_argument("--prompts", nargs="*", default=PROMPT_IDS)
    ap.add_argument("--runs", type=int, default=cfg["runs_per_prompt"])
    args = ap.parse_args()

    raw_dir, blind_dir = ROOT / "data/raw", ROOT / "data/blind"
    raw_dir.mkdir(parents=True, exist_ok=True)
    blind_dir.mkdir(parents=True, exist_ok=True)
    followup = read("prompts/followup.md").strip()

    for name in args.models:
        mcfg = cfg["models"][name]
        for pid in args.prompts:
            prompt = build_prompt(pid)
            for run in range(1, args.runs + 1):
                print(f"{name} {pid} run {run}")
                messages = [{"role": "user", "content": prompt}]
                started = datetime.now(timezone.utc).isoformat()
                text, finish, retries = chat(mcfg, messages)
                followup_used = False
                if is_clarifying_question(text):
                    followup_used = True
                    messages += [{"role": "assistant", "content": text},
                                 {"role": "user", "content": followup}]
                    text, finish, r2 = chat(mcfg, messages)
                    retries += r2
                messages.append({"role": "assistant", "content": text})
                h = secrets.token_hex(4)
                record = {
                    "hash": h, "model": name, "api_id": mcfg["api_id"],
                    "prompt": pid, "run": run, "started_utc": started,
                    "finished_utc": datetime.now(timezone.utc).isoformat(),
                    "finish_reason": finish, "retries": retries,
                    "followup_used": followup_used, "words": len(text.split()),
                    "messages": messages,
                }
                (raw_dir / f"{h}.json").write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
                (blind_dir / f"{h}.md").write_text(f"# Response {h} ({pid})\n\n{text}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
