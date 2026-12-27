import unittest
from scripts.plan import prepare, terms


def make_plan():
    shots = [
        dict(term=t, title=t + "景", kind=["地标", "美食", "技艺", "器物"][i % 4],
             scene="示例", line="直线", source="用户提供:测试", fx="none",
             aim="right", axis=[.5, .5, 1, .5], zoom=1)
        for i, t in enumerate(terms)
    ]
    return dict(city="杭州", seal="杭州", date="2026-09-23", lat=30.27,
                lon=120.16, zone="Asia/Shanghai", shots=shots)


class CityTest(unittest.TestCase):
    def test_clock(self):
        shots = prepare(make_plan())["shots"]
        self.assertEqual([s["angle"] for s in shots], list(range(0, 360, 30)))
        self.assertEqual(shots[0]["period"], "23:00–01:00")
        self.assertEqual(shots[-1]["period"], "21:00–23:00")

    def test_local_light(self):
        east = prepare(make_plan())["shots"]
        west = prepare(dict(make_plan(), city="喀什", seal="喀什", lat=39.47, lon=75.99))["shots"]
        self.assertGreater(east[3]["light"]["elevation"], west[3]["light"]["elevation"])
        self.assertNotEqual(east[3]["light"]["cue"], west[3]["light"]["cue"])

    def test_bad_axis(self):
        bad = make_plan()
        bad["shots"][4]["axis"] = [.5] * 4
        with self.assertRaises(AssertionError):
            prepare(bad)

    def test_duplicate_motif(self):
        bad = make_plan()
        bad["shots"][0]["title"] = bad["shots"][1]["title"]
        with self.assertRaises(AssertionError):
            prepare(bad)
