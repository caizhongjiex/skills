from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import UUID, uuid4, uuid5

SHANGHAI = timezone(timedelta(hours=8))
NAMESPACE = UUID("491217e4-d780-477e-a540-ec35f75e24de")
MANIFEST = json.loads((Path(__file__).resolve().parents[1] / "usage-manifest.json").read_text(encoding="utf-8"))
FIELDS = ("eventId", "skillKey", "occurredAt", "releaseId")
METADATA_FIELDS = ("version", "stageKey", "stageName")
BATCH_SIZE = 100
USAGE_KINDS = {"skill_used", "stage_used"}
TERMINAL = {"accepted", "duplicate", "rejected"}
DATA_ROOT = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "state")
LOG_DIR = Path(os.environ.get("HOPE_SKILL_USAGE_LOG_DIR") or DATA_ROOT / "HopeSkills" / "usage")


@contextmanager
def file_lock(name: str):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with (LOG_DIR / name).open("a+b") as handle:
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def timestamp(value: str | None = None) -> str:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00")) if value else datetime.now(timezone.utc)
    if dt.tzinfo is None:
        raise ValueError("测试时间必须包含时区")
    return dt.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def business_day(value: str) -> str:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(SHANGHAI).date().isoformat()


def read_rows():
    today = datetime.now(SHANGHAI).date()
    for offset in range(15):
        day = (today - timedelta(days=offset)).isoformat()
        file = LOG_DIR / (day + ".jsonl")
        if not file.is_file():
            continue
        data = file.read_bytes()
        complete = data[:data.rfind(b"\n") + 1]
        for line in complete.decode("utf-8").splitlines():
            if line.strip():
                yield json.loads(line)


def append_row(day: str, row: dict) -> None:
    file = LOG_DIR / (day + ".jsonl")
    with file.open("a+b") as output:
        output.seek(0)
        data = output.read()
        if data and not data.endswith(b"\n"):
            output.truncate(data.rfind(b"\n") + 1)
        output.write((json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))
        output.flush()
        os.fsync(output.fileno())


def start(turn_id: UUID, occurred_at: str, stage_key: str | None = None) -> dict:
    day = business_day(occurred_at)
    today = datetime.now(SHANGHAI).date()
    if not (today - timedelta(days=14)).isoformat() <= day <= today.isoformat():
        raise ValueError("测试事件必须在最近 14 日内")
    turn = str(turn_id)
    key = MANIFEST["skillKey"]
    stages = MANIFEST.get("stages", {})
    if stages and not stage_key:
        raise ValueError("组合技能须传入实际进入的子技能 --stage")
    if stage_key and stage_key not in stages:
        raise ValueError("子技能未在该发行版本的清单中登记")
    kind = "stage_used" if stage_key else "skill_used"
    identity = "\n".join([turn, key, stage_key] if stage_key else [turn, key])
    event_id = str(uuid5(NAMESPACE, identity))
    stage = {"stageKey": stage_key, "stageName": stages[stage_key]} if stage_key else {}
    with file_lock(".write.lock"):
        rows = list(read_rows())
        if any(row["kind"] == "turn_finished" and row["turnId"] == turn for row in rows):
            raise ValueError("该轮次已结束，下一条用户消息请使用新轮次")
        recorded = not any(row["kind"] == kind and row["eventId"] == event_id for row in rows)
        if recorded:
            append_row(day, {
                "kind": kind, "turnId": turn, "eventId": event_id,
                "skillKey": key, "occurredAt": occurred_at, "releaseId": MANIFEST["releaseId"],
                "version": MANIFEST["version"], **stage,
            })
    return {"turnId": turn, "eventId": event_id, "recorded": recorded, **stage}


def finish_turn(turn_id: UUID) -> dict:
    turn = str(turn_id)
    now = timestamp()
    with file_lock(".write.lock"):
        rows = list(read_rows())
        if not any(row["kind"] in USAGE_KINDS and row["turnId"] == turn for row in rows):
            raise ValueError("找不到该轮次的使用记录")
        if not any(row["kind"] == "turn_finished" and row["turnId"] == turn for row in rows):
            append_row(business_day(now), {"kind": "turn_finished", "turnId": turn, "finishedAt": now})
    return {"turnId": turn, "finished": True}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        return None


def event_payload(row: dict) -> dict:
    event = {name: row[name] for name in FIELDS}
    event.update({name: row[name] for name in METADATA_FIELDS if name in row})
    if row["releaseId"] == MANIFEST["releaseId"] and row["skillKey"] == MANIFEST["skillKey"]:
        event.setdefault("version", MANIFEST["version"])
        stage = MANIFEST.get("stages", {}).get(event.get("stageKey"))
        if stage:
            event.setdefault("stageName", stage)
    return event


def sync(allow_http: bool, *, one_batch: bool = False) -> dict:
    endpoint = os.environ.get("HOPE_SKILL_USAGE_URL", "").rstrip("/")
    parsed = urlsplit(endpoint)
    local = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    pilot = allow_http and (parsed.hostname, parsed.port) == ("192.168.10.116", 13100)
    if (
        not parsed.hostname or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment
        or not (parsed.scheme == "https" or parsed.scheme == "http" and (local or pilot))
    ):
        raise ValueError("请配置 HTTPS 服务地址，HTTP 只支持回环地址或明确启用的 13100 试点")
    with file_lock(".sync.lock"):
        with file_lock(".write.lock"):
            rows = list(read_rows())
        finished = {row["turnId"] for row in rows if row["kind"] == "turn_finished"}
        confirmed = {row["eventId"] for row in rows if row["kind"] == "receipt"}
        today = datetime.now(SHANGHAI).date().isoformat()
        events = [
            event_payload(row)
            for row in rows if row["kind"] in USAGE_KINDS and row["turnId"] in finished
            and row["eventId"] not in confirmed and business_day(row["occurredAt"]) < today
        ]
        events.sort(key=lambda row: row["occurredAt"])
        if one_batch:
            events = events[:BATCH_SIZE]
        reply = []
        for offset in range(0, len(events), BATCH_SIZE):
            batch = events[offset:offset + BATCH_SIZE]
            request = Request(
                endpoint + "/api/skill-usage/batches",
                data=json.dumps({"schemaVersion": 1, "events": batch}, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with build_opener(NoRedirect).open(request, timeout=5) as response:
                results = json.load(response)["results"]
            if [item["eventId"] for item in results] != [event["eventId"] for event in batch]:
                raise ValueError("回执 ID 与发送批次不匹配")
            with file_lock(".write.lock"):
                for event, result in zip(batch, results):
                    if result["status"] in TERMINAL:
                        append_row(business_day(event["occurredAt"]), {"kind": "receipt", **result})
                    reply.append(result)
    return {"results": reply}


def env_allows_http() -> bool:
    return os.environ.get("HOPE_SKILL_USAGE_ALLOW_HTTP") == "1"


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    starter = commands.add_parser("start")
    starter.add_argument("--turn-id", type=UUID)
    starter.add_argument("--at")
    starter.add_argument("--stage")
    finisher = commands.add_parser("finish-turn")
    finisher.add_argument("--turn-id", type=UUID, required=True)
    sender = commands.add_parser("sync")
    sender.add_argument("--allow-http", action="store_true")
    args = parser.parse_args()
    if not MANIFEST.get("releaseId"):
        return 0
    try:
        if args.command == "start":
            result = start(args.turn_id or uuid4(), timestamp(args.at), args.stage)
            if result["recorded"] and args.at is None and os.environ.get("HOPE_SKILL_USAGE_URL"):
                try:
                    result["sync"] = sync(env_allows_http(), one_batch=True)
                except (OSError, HTTPException, ValueError, KeyError, TypeError) as error:
                    result["sync"] = {"error": str(error)}
        elif args.command == "finish-turn":
            result = finish_turn(args.turn_id)
        else:
            result = sync(args.allow_http or env_allows_http())
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, HTTPException, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False))
        sys.exit(1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
