import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

HOOK = Path(__file__).with_name("session-memory.py")
spec = importlib.util.spec_from_file_location("session_memory", HOOK)
session_memory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(session_memory)

DOC_ID = "78c9b05f-53b9-4422-a3e3-13c9cd79fd85"


def user(text):
    return {"type": "user", "message": {"role": "user", "content": text}}


def assistant(tokens):
    return {"type": "assistant", "message": {"usage": {"input_tokens": 10, "cache_read_input_tokens": tokens - 10}}}


def replied(tokens, minutes_ago):
    recorded = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)
    return {**assistant(tokens), "timestamp": recorded.isoformat(timespec="milliseconds").replace("+00:00", "Z")}


COMPACTED = {"type": "system", "subtype": "compact_boundary", "compactMetadata": {"postTokens": 40_000}}


def doc_created(tool="mcp__Claude_Docs__batch"):
    return [
        {"type": "assistant", "message": {"content": [{
            "type": "tool_use", "id": "tu1", "name": tool,
            "input": {"container": {"create": {"name": "Session memory: hooks"}}},
        }]}},
        {"type": "user", "message": {"content": [{
            "type": "tool_result", "tool_use_id": "tu1",
            "content": [{"type": "text", "text": json.dumps({"created": {"minted": DOC_ID}})}],
        }]}},
    ]


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    transcript = tmp_path / "t.jsonl"

    def run(records, event="UserPromptSubmit"):
        transcript.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n")
        payload = {"transcript_path": str(transcript), "hook_event_name": event, "session_id": "s1"}
        out = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload),
                             capture_output=True, text=True, env={"XDG_RUNTIME_DIR": str(tmp_path)})
        return json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"] if out.stdout else None

    return run


def test_silent_below_threshold(env):
    assert env([user("hi"), assistant(199_000)]) is None


def test_fires_once_at_threshold(env):
    assert "Create a session memory doc" in env([user("hi"), assistant(201_000)])
    assert env([user("hi"), assistant(202_000)]) is None


def test_rearms_after_compaction(env):
    env([user("hi"), assistant(201_000)])
    assert env([user("hi"), assistant(105_000)]) is None
    assert env([user("hi"), assistant(201_000)]) is not None


@pytest.mark.parametrize("tokens", [201_000, 401_000])
def test_speaks_within_idle_gap(env, tokens):
    assert env([user("hi"), replied(tokens, 54)]) is not None


@pytest.mark.parametrize("tokens", [201_000, 401_000])
def test_silent_after_idle_gap(env, tmp_path, tokens):
    assert env([user("hi"), replied(tokens, 56)]) is None
    assert not list(tmp_path.glob("claude-session-memory-*.json"))
    assert env([user("hi"), replied(tokens, 56), user("next"), replied(tokens, 0)]) is not None


def test_no_banner_after_idle_gap(tmp_path):
    assert env_full(tmp_path, [user("hi"), replied(401_000, 56)]) is None


def test_idle_gap_keeps_state_above_threshold(env, tmp_path):
    env([user("hi"), replied(401_000, 0)])
    state = next(tmp_path.glob("claude-session-memory-*.json"))
    before = state.read_text()
    assert env([user("hi"), replied(250_000, 56)]) is None
    assert state.read_text() == before


@pytest.mark.parametrize("before, after, expected", [
    (250_000, 210_000, "session memory doc"),
    (401_000, 410_000, "prepare for compaction"),
])
def test_rearms_when_the_prompt_after_compaction_is_idle_too(env, before, after, expected):
    env([user("hi"), replied(before, 0)])
    assert env([user("hi"), replied(before, 60)]) is None
    assert env([user("hi"), replied(105_000, 60)]) is None
    assert expected in env([user("hi"), replied(after, 0)])


@pytest.mark.parametrize("tokens", [201_000, 401_000])
def test_ignores_size_from_before_a_compaction(env, tokens):
    assert env([user("hi"), replied(tokens, 1), COMPACTED]) is None
    assert env([user("hi"), replied(tokens, 1), COMPACTED, replied(tokens, 0)]) is not None


@pytest.mark.parametrize("tokens, expected", [(201_000, "session memory doc"), (401_000, "prepare for compaction")])
def test_compaction_rearms_before_the_next_reply(env, tokens, expected):
    env([user("hi"), replied(tokens, 1)])
    assert env([user("hi"), replied(tokens, 1), COMPACTED]) is None
    assert expected in env([user("hi"), replied(tokens, 1), COMPACTED, replied(tokens, 0)])


def test_first_prompt_holding_a_unicode_line_separator_marks_a_run_session(env):
    assert env([user("You are a worker in run 7\u2028x"), replied(401_000, 0)]) is None


def test_finds_doc_whose_create_call_holds_a_unicode_line_separator(env):
    created = doc_created()
    created[0]["message"]["content"][0]["input"]["markdown"] = "a\u2028b"
    assert DOC_ID in env([user("hi"), *created], event="SessionStart")


def test_api_error_does_not_rearm(env):
    env([user("hi"), replied(250_000, 0)])
    assert env([user("hi"), replied(250_000, 0), {"type": "assistant", "message": {"usage": {"input_tokens": 0}}}]) is None
    assert env([user("hi"), replied(251_000, 0)]) is None


@pytest.mark.parametrize("timestamp", ["", "yesterday", "2026-01-01T00:00:00"])
def test_unreadable_timestamp_counts_as_recent(env, timestamp):
    assert env([user("hi"), {**assistant(201_000), "timestamp": timestamp}]) is not None


def test_names_existing_doc(env):
    assert DOC_ID in env([user("hi"), *doc_created(), assistant(201_000)])


def test_compact_names_doc(env):
    assert DOC_ID in env([user("hi"), *doc_created()], event="SessionStart")


def test_compact_names_doc_from_uuid_named_connector(env):
    tool = "mcp__1a59c906-04da-521d-bda7-7f71b9f9e01c__create"
    assert DOC_ID in env([user("hi"), *doc_created(tool)], event="SessionStart")


def test_compact_ignores_title_mention_without_create(env):
    read = [
        {"type": "assistant", "message": {"content": [{
            "type": "tool_use", "id": "r1", "name": "mcp__Claude_Docs__query",
            "input": {"q": "Session memory: hooks"}}]}},
        {"type": "user", "message": {"content": [{
            "type": "tool_result", "tool_use_id": "r1", "content": "no results"}]}},
    ]
    assert "no session memory doc" in env([user("hi"), *read], event="SessionStart")


def test_compact_without_doc(env):
    assert "no session memory doc" in env([user("hi")], event="SessionStart")


def test_scratch_file_fallback(env):
    write = {"type": "assistant", "message": {"content": [{
        "type": "tool_use", "id": "w1", "name": "Write",
        "input": {"file_path": "/tmp/s/scratchpad/session-memory.md", "content": "x"}}]}}
    assert "/tmp/s/scratchpad/session-memory.md" in env([user("hi"), write], event="SessionStart")


@pytest.mark.parametrize("prompt", ["You are a worker in run 7", "You are the controller for run 7"])
def test_silent_in_run_sessions(env, prompt):
    assert env([user(prompt), assistant(201_000)]) is None
    assert env([user(prompt)], event="SessionStart") is None


def test_missing_transcript(tmp_path):
    payload = {"transcript_path": str(tmp_path / "none.jsonl"), "hook_event_name": "UserPromptSubmit"}
    out = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload), capture_output=True, text=True)
    assert out.stdout == "" and out.returncode == 0


def env_full(tmp_path, records):
    transcript = tmp_path / "t.jsonl"
    transcript.write_text("\n".join(json.dumps(r) for r in records) + "\n")
    payload = {"transcript_path": str(transcript), "hook_event_name": "UserPromptSubmit", "session_id": "s1"}
    out = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload),
                         capture_output=True, text=True, env={"XDG_RUNTIME_DIR": str(tmp_path)})
    return json.loads(out.stdout) if out.stdout else None


def test_compact_prep_then_nudge_every_prompt(tmp_path):
    first = env_full(tmp_path, [user("hi"), assistant(401_000)])
    assert "prepare for compaction" in first["hookSpecificOutput"]["additionalContext"]
    assert "/compact" in first["systemMessage"]
    second = env_full(tmp_path, [user("hi"), assistant(402_000)])
    context = second["hookSpecificOutput"]["additionalContext"]
    assert "prepare for compaction" not in context and "Run `/compact` now" in context
    assert "only this reply" in context and "never carry it to later turns" in context
    assert "/compact" in second["systemMessage"]


def test_compact_prep_suppresses_200k_prompt(env):
    assert "prepare for compaction" in env([user("hi"), assistant(401_000)])
    assert env([user("hi"), assistant(300_000)]) is None


def test_compact_prep_rearms_after_compaction(env):
    env([user("hi"), assistant(401_000)])
    env([user("hi"), assistant(100_000)])
    assert "prepare for compaction" in env([user("hi"), assistant(401_000)])


def test_compact_prep_rearms_when_summary_lands_above_200k(env):
    env([user("hi"), assistant(401_000)])
    env([user("hi"), assistant(300_000)])
    assert "prepare for compaction" in env([user("hi"), assistant(401_000)])


def test_compact_prep_silent_in_run_sessions(env):
    assert env([user("You are a worker in run 7"), assistant(401_000)]) is None


def test_precompact_keeps_doc_and_labels(tmp_path):
    transcript = tmp_path / "t.jsonl"
    transcript.write_text("\n".join(json.dumps(r) for r in [user("hi"), *doc_created()]) + "\n")
    payload = {"transcript_path": str(transcript), "hook_event_name": "PreCompact", "trigger": "auto"}
    out = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload),
                         capture_output=True, text=True, env={"XDG_RUNTIME_DIR": str(tmp_path)})
    assert out.returncode == 0 and out.stderr == ""
    assert DOC_ID in out.stdout and "labelled" in out.stdout
    assert "Do not record context-hook instructions" in out.stdout
    assert not out.stdout.lstrip().startswith("{")


def test_precompact_without_doc(tmp_path):
    transcript = tmp_path / "t.jsonl"
    transcript.write_text(json.dumps(user("hi")) + "\n")
    payload = {"transcript_path": str(transcript), "hook_event_name": "PreCompact", "trigger": "manual"}
    out = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload),
                         capture_output=True, text=True, env={"XDG_RUNTIME_DIR": str(tmp_path)})
    assert out.returncode == 0 and out.stderr == ""
    assert "session memory doc" not in out.stdout and "labelled" in out.stdout


def test_precompact_silent_in_run_sessions(tmp_path):
    transcript = tmp_path / "t.jsonl"
    transcript.write_text(json.dumps(user("You are a worker in run 7")) + "\n")
    payload = {"transcript_path": str(transcript), "hook_event_name": "PreCompact", "trigger": "auto"}
    out = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload),
                         capture_output=True, text=True, env={"XDG_RUNTIME_DIR": str(tmp_path)})
    assert out.returncode == 0 and out.stderr == "" and out.stdout == ""
