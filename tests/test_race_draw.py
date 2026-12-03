import random
import unittest

from race_draw import Participants, SimulateBetting, SimulateRace


class RaceDrawTest(unittest.TestCase):
    def test_participants(self):
        objPeople = Participants()
        self.assertTrue(objPeople.Offer("!참여", " !참여 ", "a", "A"))
        self.assertFalse(objPeople.Offer("!참여", "!참여", "a", "A"))
        self.assertTrue(objPeople.Offer("!참여", "!참여 3", "a", "A"))
        self.assertEqual(objPeople.dictNumbers["a"], 3)
        for strBad in ("!참여 0", "!참여 13", "!참여 x", "!참여 3 4", "!참여 ³"):
            self.assertFalse(objPeople.Offer("!참여", strBad, "z", "Z"), strBad)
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

    def test_numbers_and_finalists(self):
        dictNames = {str(i): f"n{i}" for i in range(20)}
        for nSeed in range(60):
            dictRace = SimulateRace(dictNames, random.Random(nSeed), dictNumbers={"1": 5, "2": 5}, nLanes=12, nFinalists=3)
            listNumbers = [r["number"] for r in dictRace["runners"]]
            self.assertEqual(listNumbers, list(range(1, 13)))
            self.assertIn(dictRace["runners"][4]["name"], ("n1", "n2"))
            self.assertEqual(len(dictRace["finalists"]), 3)
            self.assertIn(dictRace["champion"], dictRace["finalists"])

    def test_betting(self):
        dictNames = {str(i): f"n{i}" for i in range(30)}
        dictNumbers = {str(i): i % 3 + 1 for i in range(30)}
        for nSeed in range(60):
            dictRace = SimulateBetting(dictNames, dictNumbers, 6, random.Random(nSeed))
            nNumber = dictRace["runners"][dictRace["finalists"][0]]["number"]
            self.assertIn(nNumber, (1, 2, 3))
            self.assertEqual(len(dictRace["backers"]), 10)
            self.assertEqual(dictNumbers[dictRace["championId"]], nNumber)
            self.assertEqual(dictRace["backers"][dictRace["champion"]], dictNames[dictRace["championId"]])
            self.assertEqual(sum(r["bets"] for r in dictRace["runners"]), 30)

    def test_needs_two(self):
        with self.assertRaises(ValueError):
            SimulateRace({"a": "A"})


if __name__ == "__main__":
    unittest.main()
