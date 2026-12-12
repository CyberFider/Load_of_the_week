import os
import tempfile
import unittest

import analysis
import config
import storage
from app import app


def item(name="Предмет", day=0, start=9, hours=2, type_="lecture", complexity="mid"):
    return {"name": name, "day": day, "start": start, "hours": hours,
            "type": type_, "complexity": complexity}


class ModelTests(unittest.TestCase):
    def test_weighted_hours(self):
        self.assertEqual(analysis.weighted_hours(item(hours=2)), 2.0)
        self.assertEqual(analysis.weighted_hours(item(hours=2, type_="seminar", complexity="high")),
                         2 * 1.25 * 1.25)

    def test_calculate_by_day(self):
        totals = analysis.calculate_by_day([item(day=0), item(day=0, hours=1), item(day=2)])
        self.assertEqual(totals[0], 3.0)
        self.assertEqual(totals[2], 2.0)
        self.assertEqual(sum(totals), 5.0)

    def test_empty_schedule_totals(self):
        self.assertEqual(analysis.calculate_by_day([]), [0.0] * len(config.DAYS))

    def test_windows_found(self):
        wins = analysis.find_windows([item(start=10, hours=2)])
        self.assertIn((0, 8.0, 10.0), wins)
        self.assertIn((0, 12.0, 20.0), wins)

    def test_no_windows_when_day_full(self):
        day0 = [w for w in analysis.find_windows([item(start=8, hours=12)]) if w[0] == 0]
        self.assertEqual(day0, [])


    def test_small_gap_is_not_window(self):
        sched = [item(start=9, hours=1), item(start=10.5, hours=9.5)]
        day0 = [w for w in analysis.find_windows(sched) if w[0] == 0]
        self.assertEqual(day0, [])


    def test_windows_per_day(self):
        sched = [item(day=0, start=10, hours=2), item(day=2, start=10, hours=2)]
        wins = analysis.find_windows(sched)
        self.assertEqual(len([w for w in wins if w[0] == 0]), 2)
        self.assertEqual(len([w for w in wins if w[0] == 1]), 1)
        self.assertEqual(len([w for w in wins if w[0] == 2]), 2)


    def test_cv_equal_days_is_zero(self):
        self.assertEqual(analysis.coefficient_of_variation([4.0] * 6), 0.0)

    def test_cv_empty_is_zero(self):
        self.assertEqual(analysis.coefficient_of_variation([0.0] * 6), 0.0)

    def test_cv_ragged_is_higher(self):
        even = analysis.coefficient_of_variation([4.0] * 6)
        ragged = analysis.coefficient_of_variation([10.0, 0.0, 0.0, 0.0, 0.0, 2.0])
        self.assertGreater(ragged, even)

    def test_overlap_detection(self):
        sched = [item(day=0, start=9, hours=2)]
        self.assertTrue(analysis.has_overlap(sched, 0, 10, 1))
        self.assertFalse(analysis.has_overlap(sched, 0, 11, 1))
        self.assertFalse(analysis.has_overlap(sched, 1, 10, 1))

    def test_suggest_removes_overload(self):
        sched = [item(name="Семинар", day=0, start=9, hours=3,
                      type_="seminar", complexity="high"),
                 item(name="Лекция", day=0, start=13, hours=2),
                 item(day=1, start=9, hours=1)]
        profile = config.NORM_PROFILES["uni"]
        moves, candidate, before, after = analysis.suggest_moves(sched, profile)
        self.assertTrue(moves)
        self.assertGreater(before["overload_days"], after["overload_days"])
        totals = analysis.calculate_by_day(candidate)
        self.assertTrue(all(h <= profile["max_daily"] for h in totals))

    def test_suggest_no_overload_no_moves(self):
        sched = [item(day=0, start=9, hours=2)]
        moves, _, before, _ = analysis.suggest_moves(sched, config.NORM_PROFILES["uni"])
        self.assertEqual(moves, [])
        self.assertEqual(before["overload_days"], 0)


class WebTests(unittest.TestCase):
    def setUp(self):
        fd, path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        config.DATA_FILE = path
        storage.save_schedule([])
        self.client = app.test_client()

    def tearDown(self):
        os.remove(config.DATA_FILE)

    def test_index_ok(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Загрузка недели".encode(), response.data)

    def test_add_and_persist(self):
        self.client.post("/add", data={"name": "Алгебра", "day": "1", "start": "9",
                                       "hours": "2", "type": "lecture", "complexity": "mid"})
        saved = storage.load_schedule()
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["name"], "Алгебра")
        self.assertEqual(saved[0]["day"], 0)

    def test_add_empty_name_rejected(self):
        self.client.post("/add", data={"name": "", "day": "1", "start": "9", "hours": "2"})
        self.assertEqual(storage.load_schedule(), [])

    def test_add_bad_hours_rejected(self):
        self.client.post("/add", data={"name": "X", "day": "1", "start": "9", "hours": "0"})
        self.assertEqual(storage.load_schedule(), [])

    def test_add_overlap_rejected(self):
        data = {"name": "Первый", "day": "1", "start": "9", "hours": "2"}
        self.client.post("/add", data=data)
        data["name"] = "Второй"
        response = self.client.post("/add", data=data, follow_redirects=False)
        self.assertIn("err=", response.location)
        self.assertEqual(len(storage.load_schedule()), 1)

    def test_delete_and_clear(self):
        self.client.post("/add", data={"name": "X", "day": "1", "start": "9", "hours": "1"})
        self.client.post("/delete/0")
        self.assertEqual(storage.load_schedule(), [])
        self.client.post("/add", data={"name": "Y", "day": "1", "start": "9", "hours": "1"})
        self.client.post("/clear")
        self.assertEqual(storage.load_schedule(), [])

    def test_report_endpoint(self):
        self.client.post("/add", data={"name": "X", "day": "1", "start": "9", "hours": "2"})
        response = self.client.get("/report")
        self.assertEqual(response.status_code, 200)
        self.assertIn("АНАЛИЗ УЧЕБНОЙ НАГРУЗКИ".encode(), response.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
