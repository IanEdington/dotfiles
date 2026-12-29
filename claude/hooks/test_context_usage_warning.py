import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

HOOK = Path(__file__).with_name("context-usage-warning.py")


def replied(tokens, minutes_ago=0, model="claude-opus-5-6"):
    recorded = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)
    return {
        "type": "assistant",
        "timestamp": recorded.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "message": {"model": model, "usage": {"input_tokens": tokens}},
    }


API_ERROR = replied(0, model="<synthetic>")


COMPACTED = {"type": "system", "subtype": "compact_boundary", "compactMetadata": {"postTokens": 40_000}}


@pytest.fixture
def headline(tmp_path):
    transcript = tmp_path / "t.jsonl"

    def run(*records):
        transcript.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n")
        payload = {"transcript_path": str(transcript), "session_id": "s1"}
        out = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload),
                             capture_output=True, text=True, env={"XDG_RUNTIME_DIR": str(tmp_path)})
        assert out.returncode == 0 and not out.stderr
        return json.loads(out.stdout)["systemMessage"] if out.stdout else None

    return run


def test_warns_once_per_threshold(headline):
    assert headline(replied(499_000)) is None
    assert "~50%" in headline(replied(500_000))
    assert headline(replied(600_000)) is None
    assert "~80%" in headline(replied(800_000))
    assert headline(replied(900_000)) is None


def test_warns_again_after_usage_drops(headline):
    headline(replied(850_000))
    assert headline(replied(600_000)) is None
    assert "~81%" in headline(replied(810_000))
    assert headline(replied(100_000)) is None
    assert "~50%" in headline(replied(500_000))


def test_ignores_size_from_before_a_compaction(headline):
    assert headline(replied(537_000), COMPACTED) is None
    assert "~53%" in headline(replied(537_000), COMPACTED, replied(538_000))


def test_microcompaction_keeps_the_recorded_size(headline):
    assert "~53%" in headline(replied(537_000), {"type": "system", "subtype": "microcompact_boundary"})


def test_compaction_rearms_before_the_next_reply(headline):
    headline(replied(537_000))
    assert headline(replied(537_000), COMPACTED) is None
    assert "~51%" in headline(replied(537_000), COMPACTED, replied(510_000))


def test_silent_after_idle_gap_at_idle_compaction_minimum(headline):
    assert headline(replied(200_000, minutes_ago=56, model="claude-haiku-4-5")) is None
    assert "~99%" in headline(replied(199_999, minutes_ago=56, model="claude-haiku-4-5"))


def test_silent_after_idle_gap(headline):
    assert headline(replied(537_000, minutes_ago=56)) is None
    assert "~53%" in headline(replied(537_000, minutes_ago=54))


def test_idle_gap_does_not_rearm(headline):
    headline(replied(850_000))
    assert headline(replied(600_000, minutes_ago=56)) is None
    assert headline(replied(850_000)) is None


def test_warns_after_idle_gap_when_too_small_for_idle_compaction(headline):
    assert "~80%" in headline(replied(160_000, minutes_ago=56, model="claude-haiku-4-5"))


def test_api_error_does_not_rearm(headline):
    headline(replied(537_000))
    assert headline(replied(537_000), API_ERROR) is None
    assert headline(replied(538_000)) is None


def test_reads_past_records_that_are_not_objects(headline):
    assert "~53%" in headline(replied(537_000), [], 5)


def test_reads_reply_holding_a_unicode_line_separator(headline):
    reply = replied(537_000)
    reply["message"]["content"] = "a\u20285\u2028b"
    assert "~53%" in headline(reply)


def test_silent_without_usage(headline):
    assert headline({"type": "user", "message": {"content": "hi"}}) is None
