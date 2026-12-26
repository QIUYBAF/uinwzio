"""Deterministic local-only unit tests. No screenshots or web receipts."""
from argparse import Namespace
from datetime import datetime
from unittest import TestCase, main
from preflight import CN, check_schedule, parse_time, verify_manifest, local

class Preflight(TestCase):
    now = datetime(2031, 4, 8, 15, 10,tzinfo=CN)
    def check(self, **extras):
        sample = dict(at="2031-04-09T15:40+08:00", busy=[], mode="unknown",
                      shown_at=None, snapshot=None)
        return check_schedule(Namespace(**{**sample, **extras}), self.now)

    def test_missing(self):
        with self.assertRaisesRegex(ValueError, "缺少目标时间"):
            self.check(at=None)

    def test_expiry(self):
        for t in ("2031-04-08T15:09+08:00", "2031-04-08T15:10+08:00"):
            with self.assertRaisesRegex(ValueError, "已过"):
                self.check(at=t)

    def test_exact_lower_boundary(self):
        self.assertIn("待人工核验", self.check(at="2031-04-08T15:15+08:00"))

    def test_one_second_too_close(self):
        self.now = self.now.replace(second=1)
        with self.assertRaisesRegex(ValueError, "不足 5 分钟"):
            self.check(at="2031-04-08T15:15+08:00")

    def test_exact_upper_boundary(self):
        self.assertIn("待人工核验", self.check(at="2031-04-23T15:10+08:00"))

    def test_one_second_too_far(self):
        self.now = self.now.replace(second=59)
        with self.assertRaisesRegex(ValueError, "超过 15 天"):
            self.check(at="2031-04-23T15:11+08:00")

    def test_timezone(self):
        for t in ("2031-04-09T15:40", "2031-04-09T16:40+09:00", "2031-04-09T07:40Z",
                  "2031-13-09T15:40+08:00", "2031-04-09T25:00+08:00"):
            with self.assertRaises(ValueError):
                parse_time(t)

    def test_collision(self):
        with self.assertRaisesRegex(ValueError, "重合"):
            self.check(busy=["2031-04-09T08:00+08:00", "2031-04-09T15:40+08:00"])

    def test_immediate(self):
        with self.assertRaisesRegex(ValueError, "立即"):
            self.check(mode="immediate")

    def test_wrong_day(self):
        with self.assertRaisesRegex(ValueError, "不一致"):
            self.check(mode="scheduled", shown_at="2031-04-10T15:40+08:00")

    def test_human_check(self):
        self.assertIn("待人工核验", self.check())
        self.assertIn("待人工核验", self.check(mode="scheduled",shown_at="2031-04-09T15:40+08:00"))
        self.assertIn("人工核验", self.check(mode="scheduled",shown_at="2031-04-09T15:40+08:00",snapshot=True))

    def test_manifest(self):
        inputs = {"video":{"sha256":"11"*32}, "cover":{"sha256":"12"*32}}
        prev = {"files":inputs}
        verify_manifest(prev, inputs)
        with self.assertRaises(ValueError):
            verify_manifest(prev, {**inputs,"cover":{"sha256":"13"*32}})
        with self.assertRaises(ValueError):
            verify_manifest(prev, {**inputs,"alt_cover":{"sha256":"13"*32}})

    def test_reject_network(self):
        for s in ("url" + "://" + "sample", "//server/share", r"\\server\share"):
            with self.assertRaises(ValueError):
                local(s)

if __name__ == "__main__":
    main()
