import random
import unittest

from race_draw import Participants, SimulateRace


class RaceDrawTest(unittest.TestCase):
    def test_participants(self):
        objPeople = Participants()
        self.assertTrue(objPeople.Offer("!참여", " !참여 ", "a", "A"))
        self.assertFalse(objPeople.Offer("!참여", "!참여", "a", "A"))
        self.assertFalse(objPeople.Offer("!참여", "!참여", "b", "B", "streamer"))
        self.assertFalse(objPeople.Offer("!참여", "안녕", "c", "C"))
        self.assertFalse(objPeople.Offer("!참여", "!참여", "d", "D", setExclude={"d"}))

    def test_every_race_finishes(self):
        for nSeed in range(150):
            strEvent = (None, "tornado", "shock")[nSeed % 3]
            dictRace = SimulateRace({str(i): f"n{i}" for i in range(2 + nSeed % 9)}, random.Random(nSeed), strEvent)
            self.assertTrue(all(r["finish"] > 0 for r in dictRace["runners"]))
            self.assertLess(dictRace["winTime"], 90)
            self.assertLessEqual(len(dictRace["runners"]), 6)

    def test_needs_two(self):
        with self.assertRaises(ValueError):
            SimulateRace({"a": "A"})


if __name__ == "__main__":
    unittest.main()
