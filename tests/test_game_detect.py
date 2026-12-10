"""game_detect 의 런처 무시 · 후보 고르기 시험.  실행: python -m unittest discover -s tests"""
import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import game_detect as G  # noqa: E402


def _Steam(strId, strName="Steam Game"):
    return SimpleNamespace(bIsPlaying=True, strGameId=strId, strGameName=strName)


class LauncherTest(unittest.TestCase):
    def tearDown(self):
        G.SetUserLaunchers([])
        G.DICT_FOLDER_STEAM_IDS.clear()

    def test_league_client_is_ignored(self):
        # 롤 클라이언트 + 실제 게임 → 실제 게임만
        listGames = G.ListCandidateGames(None, {"leagueclientux.exe", "league of legends.exe"}, [],
                                         [("LeagueClientUx.exe", "League of Legends"),
                                          ("League of Legends.exe", "League of Legends (TM) Client")])
        self.assertEqual([objGame.strGameId for objGame in listGames], ["exe:league of legends.exe"])

    def test_client_alone_is_not_a_game(self):
        self.assertEqual(G.ListCandidateGames(None, {"leagueclientux.exe"}, [], [("LeagueClientUx.exe", "LoL")]), [])

    def test_mapped_launcher_is_ignored(self):
        self.assertIsNone(G.PickCurrentGame(None, {"steam.exe"}, ["exe:steam.exe"]))

    def test_classify_skips_launcher(self):
        self.assertIsNone(G.ClassifyProcess("LeagueClientUx.exe", "C:\\Riot Games\\League of Legends\\LeagueClientUx.exe",
                                            "League of Legends", bUseDiscord=False))

    def test_user_launcher(self):
        G.SetUserLaunchers(["MyLauncher.exe", "exe:other"])
        self.assertTrue(G.IsLauncherExe("mylauncher.exe"))
        self.assertTrue(G.IsLauncherExe("OTHER.EXE"))
        self.assertEqual(G.ListCandidateGames(None, set(), [], [("MyLauncher.exe", "x")]), [])


class CandidateTest(unittest.TestCase):
    def tearDown(self):
        G.DICT_FOLDER_STEAM_IDS.clear()

    def test_same_steam_game_counted_once(self):
        G.DICT_FOLDER_STEAM_IDS["eldenring.exe"] = "1245620"
        listGames = G.ListCandidateGames(_Steam("1245620", "ELDEN RING"), set(), [], [("eldenring.exe", "ELDEN RING")])
        self.assertEqual(len(listGames), 1)
        self.assertEqual(listGames[0].strSource, "steam")

    def test_known_exe_with_same_steam_id_counted_once(self):
        G.DICT_FOLDER_STEAM_IDS["overwatch.exe"] = "2357570"
        listGames = G.ListCandidateGames(None, {"overwatch.exe"}, [], [("Overwatch.exe", "Overwatch")])
        self.assertEqual([objGame.strGameId for objGame in listGames], ["2357570"])

    def test_two_games_and_remembered_pick(self):
        setExes = {"valorant-win64-shipping.exe"}
        listGames = G.ListCandidateGames(_Steam("1245620"), setExes, [])
        self.assertEqual(len(listGames), 2)
        self.assertEqual(G.PickCurrentGame(_Steam("1245620"), setExes, []).strGameId, "1245620")  # 기본: 스팀 먼저
        dictPicks = {G.CandidatesKey(listGames): "exe:valorant-win64-shipping.exe"}
        self.assertEqual(G.PickCurrentGame(_Steam("1245620"), setExes, [], None, dictPicks).strGameId,
                         "exe:valorant-win64-shipping.exe")

    def test_candidates_key_ignores_order(self):
        objA, objB = G.DetectedGame("1", "a", "steam"), G.DetectedGame("exe:b.exe", "b", "process")
        self.assertEqual(G.CandidatesKey([objA, objB]), G.CandidatesKey([objB, objA]))


if __name__ == "__main__":
    unittest.main()
