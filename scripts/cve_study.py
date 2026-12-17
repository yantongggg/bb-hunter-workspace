"""Offline review of public KB notes. No network, model credentials or project data."""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

KB = Path(__file__).resolve().parents[1] / "knowledge"
FIELDS = {
    "affected_component": "卡片列出的组件",
    "fix_summary": "卡片记录的更新依据",
    "security_principle": "卡片归纳的设计原则",
    "prevention": "编辑建议的维护动作",
    "regression_tests": "拟议的验收标准（尚无执行结论）",
}
LEVELS = ("初学", "第 3 天", "第 7 天", "第 14 天", "第 30 天", "月度")
INTERVALS = (2, 4, 7, 16, 30, 30)
NEW_LIMIT, REVIEW_LIMIT, BATCH = 5, 30, 5
LETTERS = "ABC"
ID = re.compile(r"CVE-[0-9]{4}-[0-9]{4,}")
UNCONFIRMED = "卡片没有确认具体修复内容。"


def digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def read_json(path):
    if path.is_symlink():
        raise ValueError(f"Unexpected symlink: {path.name}")
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, text):
    if path.is_symlink():
        raise ValueError(f"Unexpected symlink: {path.name}")
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        tmp = path.with_suffix(path.suffix + ".tmp")
        with tmp.open("x", encoding="utf-8") as out:
            out.write(text)
        tmp.replace(path)


def revision(row):
    # Rechecking an unchanged record must not restart its schedule.
    return digest({k: v for k, v in row.items() if k != "checked_on"})


def outcome(day, level, correct):
    stage = min(level + 1, len(LEVELS) - 1) if correct else 0
    delay = INTERVALS[level] if correct else 1
    return stage, (day + timedelta(days=delay)).isoformat()


def replay(history, today):
    latest = {}
    previous = date.min
    for event in history:
        code, day = event["id"], date.fromisoformat(event["day"])
        old = latest.get(code)
        if not ID.fullmatch(code) or not previous <= day <= today or (old and old["day"] == event["day"]):
            raise ValueError("Invalid, duplicate or out-of-order study event")
        previous = day
        same = old and old["revision"] == event["revision"]
        if same and event["day"] < old["due"]:
            raise ValueError("Early review")
        level = old["next_level"] if same else 0
        if event["kind"] != ("review" if same else "new"):
            raise ValueError("Invalid session type")
        answer, key = event["answer"], event["key"]
        if not all(re.fullmatch(r"[ABC]{5}", value) for value in (answer, key)):
            raise ValueError("Invalid answers")
        misses = [field for field, a, b in zip(FIELDS, answer, key) if a != b]
        stage, due = outcome(day, level, not misses)
        if (set(event["misses"]) != set(misses) or event["score"] != len(FIELDS) - len(misses)
                or event["next_level"] != stage or event["due"] != due):
            raise ValueError("Inconsistent score or schedule")
        latest[code] = event
    return latest


class Study:
    def __init__(self, kb, day):
        self.day = day
        self.today = day.isoformat()
        self.folder = kb / "study"
        if self.folder.is_symlink():
            raise ValueError("Unsafe study folder")
        self.folder.mkdir(exist_ok=True)
        self.log = self.folder / "history.jsonl"
        if self.log.is_symlink():
            raise ValueError("Unsafe history path")
        self.raw_history = self.log.read_text(encoding="utf-8") if self.log.exists() else ""
        self.history = [json.loads(line) for line in self.raw_history.splitlines()]
        self.last = replay(self.history, day)
        self.cards, self.pending = {}, []
        rows = read_json(kb / "learning.json")
        seen = set()
        for row in rows:
            c = row["cve_id"]
            if c in seen or not ID.fullmatch(c):
                raise ValueError("Invalid or duplicate card")
            seen.add(c)
            if row["learning_status"] == "pending":
                self.pending.append(c)
            elif row["learning_status"] == "registry_checked":
                self.cards[c] = row
            else:
                raise ValueError("Unknown learning status")
        self.versions = {c: revision(r) for c, r in self.cards.items()}
        self.pools = {f: sorted({self.value(c, f) for c in self.cards}) for f in FIELDS}
        self.new, self.due, self.future = [], [], []
        self.completed = [e for e in self.history if e["day"] == self.today]
        counts = Counter(e["kind"] for e in self.completed)
        for c in self.cards:
            prev = self.last.get(c)
            if not prev or prev["revision"] != self.versions[c]:
                self.new.append(c)
            elif prev["due"] <= self.today:
                self.due.append(c)
            else:
                self.future.append(c)
        self.new.sort(key=lambda c: (self.cards[c]["checked_on"], c))
        self.due.sort(key=lambda c: (self.last[c]["due"], not self.last[c]["misses"], c))
        self.future.sort(key=lambda c: (self.last[c]["due"], c))
        available = [c for c in self.new if c not in self.last or self.last[c]["day"] != self.today]
        self.queue = (self.due[:max(0, REVIEW_LIMIT - counts["review"])]
                      + available[:max(0, NEW_LIMIT - counts["new"])])
        self.batch = self.queue[:BATCH]

    def value(self, c, field):
        value = self.cards[c][field]
        if field == "fix_summary" and value is None:
            return UNCONFIRMED
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Missing {field} on {c}")
        return value

    def queue_info(self):
        return dict(day=self.today, pending=self.pending, new=len(self.new), due=len(self.due),
                    scheduled=len(self.future), completed=len(self.completed), remaining_today=self.queue,
                    batch=self.batch, next_date=self.last[self.future[0]]["due"] if self.future else None)

    def questions(self):
        questions = {}
        for c in self.batch:
            items = []
            for f in FIELDS:
                right = self.value(c, f)
                seed = [self.today, c, f, self.versions[c]]
                alternatives = [x for x in self.pools[f] if x != right]
                if len(alternatives) < 2:
                    raise ValueError(f"Insufficient distinct choices for {f}")
                distractors = sorted(alternatives, key=lambda x: digest([seed, "sample", x]))[:2]
                choices = sorted([right, *distractors], key=lambda x: digest([seed, "shuffle", x]))
                items.append({"question": FIELDS[f], "choices": dict(zip(LETTERS, choices))})
            questions[c] = items
        return {"ticket": digest([self.today, len(self.history), self.versions, questions]), "questions": questions}

    def grade(self, submission):
        quiz = self.questions()
        if not self.batch or submission.get("ticket") != quiz["ticket"]:
            raise ValueError("No open batch or stale ticket. Request a new quiz.")
        answers = submission["answers"]
        if not isinstance(answers, dict) or set(answers) != set(self.batch):
            raise ValueError("Answer exactly the current batch")
        events = []
        for c, items in quiz["questions"].items():
            answer = answers[c]
            if not isinstance(answer, str) or not re.fullmatch(r"[ABC]{5}", answer):
                raise ValueError(f"Expected five letters A/B/C for {c}")
            key, misses = "", {}
            for field, item, selected in zip(FIELDS, items, answer):
                choices = item["choices"]
                right = self.value(c, field)
                key += next(k for k, v in choices.items() if v == right)
                if choices[selected] != right:
                    misses[field] = {"selected": choices[selected], "correction": right}
            review = c in self.due
            level = self.last[c]["next_level"] if review else 0
            stage, due = outcome(self.day, level, not misses)
            events.append(dict(day=self.today, id=c, kind="review" if review else "new",
                               revision=self.versions[c], answer=answer, key=key, score=len(FIELDS)-len(misses),
                               misses=misses, next_level=stage, due=due))
        replay(self.history + events, self.day)
        data = "".join(json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n"
                       for e in self.history + events)
        if self.log.is_symlink() or (self.log.read_text(encoding="utf-8") if self.log.exists() else "") != self.raw_history:
            raise ValueError("History changed since quiz")
        if not data.startswith(self.raw_history):
            raise ValueError("History changed since quiz")
        save(self.log, data)
        return events

    def pages(self):
        def link(c):
            return f"[{c}](../LEARNING.md#{c.lower()})"

        def cell(s):
            return re.sub(r"([\\|\[\]\x60*_<>])", r"\\\1", " ".join(s.split()))

        mistakes = ["# Mistake Memory · 错题记录", "", "[返回学习队列](README.md)", "",
                    "更正来自答题时的学习卡。卡片改版后请重新核对。答对后保留原错误和复习日期。", ""]
        wrong = [e for e in self.history if e["misses"]]
        if not wrong:
            mistakes.extend(["尚无错题。", ""])
        active = set()
        resolved = {}
        first_pass = {}
        for event in reversed(self.history):
            pair = (event["id"], event["revision"])
            if not event["misses"]:
                first_pass[pair] = event["day"]
            elif pair in first_pass:
                resolved[(event["id"], event["day"])] = first_pass[pair]
        for e in reversed(wrong):
            c = e["id"]
            last = self.last[c]
            if (c, e["day"]) in resolved:
                status = f"复习通过 · {resolved[c, e['day']]}"
            elif self.versions.get(c) != e["revision"]:
                status = "原卡已变更或暂停"
            else:
                active.add(c)
                status = f"待复习 · {last['due']}"
            mistakes.extend([f"## {e['day']} · {c}", "", f"{link(c)} · {status}", "",
                             "| 题目 | 当时选择 | 卡片依据 |", "|---|---|---|"])
            for field, miss in e["misses"].items():
                mistakes.append(f"| {FIELDS[field]} | {cell(miss['selected'])} | {cell(miss['correction'])} |")
            mistakes.append("")

        done = len(self.completed)
        score = sum(e["score"] for e in self.completed)
        results = f"{score} / {done * len(FIELDS)}" if done else "未答题"
        upcoming = self.last[self.future[0]]["due"] if self.future else "暂无"
        board = ["# Learning Queue · 每日复习", "",
                 "[中文学习手册](../LEARNING.md) · [错题记录](MISTAKES.md) · [规则](../README.md#daily-study)", "",
                 f"吉隆坡时间 **{self.today}** 的学习快照。当天已答 **{done}** 张，答对题数 **{results}**。", "",
                 "| 初学或改版 | 到期未答 | 已安排复习 | 待核对 | 有错待复习 |",
                 "|---:|---:|---:|---:|---:|",
                 f"| {len(self.new)} | {len(self.due)} | {len(self.future)} | {len(self.pending)} | {len(active)} |", "",
                 f"下一批复习到期日为 {upcoming}。错题计数与复习队列重叠。成绩仅衡量学习卡内容的识别。", "",
                 "## 当天答题", ""]
        if done:
            board.extend(["| 学习卡 | 类型 | 得分 | 下次复习 |", "|---|---|---:|---|"])
            for e in self.completed:
                kind = "复习" if e["kind"] == "review" else "初学或改版"
                board.append(f"| {link(e['id'])} | {kind} | {e['score']} / 5 | {e['due']} |")
        else:
            board.append("尚未答题。")
        board.extend(["", "## 今日剩余", "", "、".join(map(link, self.queue)) or "今日没有剩余题目。",
                      "", "## 等待登记核对", "", "、".join(map(link, self.pending)) or "无。", "",
                      "## 完整队列", "", "| 学习卡 | 进度 | 到期日 |", "|---|---|---|"])
        for c in self.due + self.future + self.new:
            if c in self.new:
                status, due = ("改版重学" if c in self.last else "初学"), "按队列安排"
            else:
                e = self.last[c]
                status = "错题复习" if e["misses"] else LEVELS[e["next_level"]]
                due = e["due"]
            board.append(f"| {link(c)} | {status} | {due} |")
        return {"README.md": "\n".join(board) + "\n", "MISTAKES.md": "\n".join(mistakes)}

    def refresh(self, check=False):
        for name, content in self.pages().items():
            path = self.folder / name
            if check:
                if path.is_symlink() or not path.exists() or path.read_text(encoding="utf-8") != content:
                    raise ValueError(f"Outdated study page: {name}")
            else:
                save(path, content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["queue", "read", "quiz", "grade", "refresh", "check"])
    command = parser.parse_args().command
    day = datetime.now(ZoneInfo("Asia/Kuala_Lumpur")).date()
    session = Study(KB, day)
    if command == "read":
        result = {c: session.cards[c] for c in session.batch if c in session.new}
    elif command == "quiz":
        result = session.questions()
    elif command == "grade":
        events = session.grade(json.load(sys.stdin))
        session = Study(KB, day)
        session.refresh()
        result = {"scores": events, "queue": session.queue_info()}
    else:
        if command in ("check", "refresh"):
            session.refresh(check=command == "check")
        result = session.queue_info()
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
