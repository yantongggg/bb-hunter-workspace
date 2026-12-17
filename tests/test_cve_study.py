import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from scripts.cve_study import FIELDS, Study, UNCONFIRMED


class DailyStudyTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.kb = Path(temp.name)
        self.today = date(2026, 12, 17)
        self.cards = [
            dict(cve_id=f"CVE-2099-{n:04d}", checked_on="2026-12-16",
                 learning_status="registry_checked",
                 **{field: f"example {field} {n}" for field in FIELDS})
            for n in range(5)
        ]
        self.cards.append(dict(cve_id="CVE-2099-9000", learning_status="pending"))
        self.save()

    def save(self):
        (self.kb / "learning.json").write_text(json.dumps(self.cards), encoding="utf-8")

    def session(self, offset=0):
        return Study(self.kb, self.today + timedelta(days=offset))

    def fixture_submission(self, session, fail=False):
        quiz = session.questions()
        answers = {}
        for c, questions in quiz["questions"].items():
            choices = []
            for field, question in zip(FIELDS, questions):
                choices.append(next(k for k, v in question["choices"].items()
                                    if v == session.value(c, field)))
            if fail and not answers:
                choices[0] = "B" if choices[0] == "A" else "A"
            answers[c] = "".join(choices)
        return dict(ticket=quiz["ticket"], answers=answers)

    def test_review_calendar_and_daily_cap(self):
        self.assertEqual(self.session().pending, ["CVE-2099-9000"])
        for day in (0, 2, 6, 13, 29, 59, 89):
            session = self.session(day)
            self.assertEqual(len(session.batch), 5)
            session.grade(self.fixture_submission(session))
            self.assertFalse(self.session(day).batch)
            self.assertFalse(self.session(day + 1).batch)
        self.assertEqual(len(self.session(90).history), 35)

    def test_mistake_retains_original_correction_after_recovery(self):
        s = self.session()
        failed = s.grade(self.fixture_submission(s, fail=True))[0]
        self.assertEqual(failed["score"], 4)
        self.assertIn("affected_component", failed["misses"])
        next_day = self.session(1)
        self.assertEqual(next_day.batch, [failed["id"]])
        self.assertIn("待复习", next_day.pages()["MISTAKES.md"])
        next_day.grade(self.fixture_submission(next_day))
        day_two = self.session(2)
        memory = day_two.pages()["MISTAKES.md"]
        self.assertIn("复习通过 · 2026-12-18", memory)
        self.assertIn(failed["misses"]["affected_component"]["correction"].replace("_", r"\_"), memory)
        self.assertNotIn(failed["id"], day_two.batch)
        self.assertIn(failed["id"], self.session(3).batch)

    def test_stale_invalid_and_repeat_submissions(self):
        s = self.session()
        answer = self.fixture_submission(s)
        with self.assertRaises(ValueError):
            s.grade(dict(answer, answers={}))
        with self.assertRaises(ValueError):
            self.session(1).grade(answer)
        self.assertFalse(s.log.exists())
        s.grade(answer)
        original = s.log.read_bytes()
        with self.assertRaises(ValueError):
            self.session().grade(answer)
        with self.assertRaises(ValueError):
            s.grade(answer)
        self.assertEqual(s.log.read_bytes(), original)

    def test_revision_and_missing_information(self):
        self.cards[0]["fix_summary"] = None
        self.save()
        s = self.session()
        self.assertEqual(s.value(s.batch[0], "fix_summary"), UNCONFIRMED)
        s.grade(self.fixture_submission(s))
        self.cards[0]["checked_on"] = "2026-12-17"
        self.save()
        self.assertFalse(self.session(1).batch)
        self.cards[0]["fix_summary"] = "new information"
        self.save()
        self.assertFalse(self.session().batch)
        self.assertEqual(self.session(1).batch, [self.cards[0]["cve_id"]])
        self.cards[0]["learning_status"] = "pending"
        self.save()
        self.assertNotIn(self.cards[0]["cve_id"], self.session(2).queue)

    def test_overdue_and_new_cards_each_have_capacity(self):
        self.cards.extend(dict(self.cards[0], cve_id=f"CVE-2099-{n}") for n in range(1000, 1045))
        self.save()
        for day in range(8):
            s = self.session(day)
            self.assertEqual(len(set(s.queue).intersection(s.new)), 5)
            while s.queue:
                s.grade(self.fixture_submission(s))
                s = self.session(day)
        backlog = self.session(80)
        self.assertEqual(len(backlog.queue), 35)
        self.assertEqual(backlog.queue[:30], backlog.due[:30])
        self.assertEqual(backlog.queue[30:], backlog.new[:5])

    def test_corrupt_history_and_stale_outputs(self):
        s = self.session()
        s.grade(self.fixture_submission(s))
        s = self.session()
        s.refresh()
        s.refresh(check=True)
        (s.folder / "README.md").write_text("stale")
        with self.assertRaises(ValueError):
            s.refresh(check=True)
        s.log.write_text(s.log.read_text().replace('"score":5', '"score":4', 1))
        with self.assertRaises(ValueError):
            self.session()
