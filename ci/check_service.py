"""배포 전에 조건 수정과 확정 판단의 업무 약속을 검사한다. DB·모델은 호출하지 않는다."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.domain.policies import confirmation_decision, merge_correction


class SchedulingPolicyChecks(unittest.TestCase):
    def setUp(self):
        self.request = {
            "request_id": "ci-request", "revision": 2,
            "meeting_date": "2026-12-01", "participants": ["김민준", "이서연"],
            "window_start": "09:30", "window_end": "11:00", "duration_minutes": 30,
            "preference": {"prefer_early": True, "allow_later_for_less_setup": False},
        }
        self.proposal = {
            "start": "2026-12-01T10:00:00+09:00", "end": "2026-12-01T10:30:00+09:00",
            "room_id": "ROOM-A", "room": "A회의실", "equipment": "화상 장비", "setup_minutes": 15,
        }
        self.pending = {"revision": 2, "content": deepcopy(self.proposal)}
        self.latest = {
            "status": "verified",
            "proposal": deepcopy(self.proposal),
            "source_changed": False,
            "validation_issues": [],
        }

    def test_correction_preserves_unmentioned_conditions_and_original(self):
        before = deepcopy(self.request)
        revised = merge_correction(self.request, {
            "window_end": "10:30", "preference": {"allow_later_for_less_setup": True},
            "request_id": "replace-attempt", "revision": 99,
        })
        self.assertEqual(revised["window_end"], "10:30")
        self.assertEqual(revised["participants"], before["participants"])
        self.assertEqual(revised["meeting_date"], before["meeting_date"])
        self.assertEqual(revised["request_id"], before["request_id"])
        self.assertEqual(revised["revision"], 3)
        self.assertEqual(revised["preference"], {"prefer_early": True, "allow_later_for_less_setup": True})
        self.assertEqual(self.request, before)

    def test_stale_proposal_is_rejected(self):
        self.pending["revision"] = 1
        self.assertEqual(confirmation_decision(self.pending, self.request, self.latest)["action"], "reject")

    def test_changed_source_requires_recheck(self):
        self.latest["source_changed"] = True
        self.assertEqual(confirmation_decision(self.pending, self.request, self.latest)["action"], "recheck")

    def test_changed_proposal_requires_recheck(self):
        self.latest["proposal"]["room_id"] = "ROOM-B"
        self.assertEqual(confirmation_decision(self.pending, self.request, self.latest)["action"], "recheck")

    def test_current_verified_proposal_can_be_saved(self):
        self.assertEqual(confirmation_decision(self.pending, self.request, self.latest)["action"], "save")


if __name__ == "__main__":
    unittest.main(verbosity=2)
