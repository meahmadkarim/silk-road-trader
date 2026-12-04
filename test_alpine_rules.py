"""Reproduce the graphical game rule checks with python -m unittest test_alpine_rules."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import silk_road as game
import caravan_rules as rules


class AlpineRules(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(patch.object(game, "SCORE_FILE", Path(temp.name)/"scores.txt"))
        self.enterContext(patch.object(game.random,"uniform",return_value=1))
        self.roll = self.enterContext(patch.object(game.random,"randrange",return_value=99))
        self.p = rules.new_merchant("Tester","Normal")

    def trip(self,town):
        ok, report = rules.travel(self.p,town)
        self.assertTrue(ok,report)
        return report

    def test_score_record_boundaries_and_names(self):
        path = game.SCORE_FILE
        for ending in (b"", b"\n", b"\r", b"\r\n"):
            with self.subTest(ending=ending):
                path.write_bytes(b"Broken\x00Name,999,Easy\nOld,700" + ending)
                game.save_score("Sam, Ж", -3, "Hard")
                self.assertEqual(game.show_high_scores(),
                                 [(700, "Old", "Legacy"), (-3, "Sam, Ж", "Hard")])
        before = path.read_bytes()
        for name in (" ", "A\nB", "A\rB", "A\x00B"):
            with self.assertRaises(ValueError):
                game.save_score(name, 1, "Easy")
        self.assertEqual(path.read_bytes(), before)

    def test_invalid_transactions_leave_merchant_unchanged(self):
        before = copy.deepcopy(self.p)
        for amount in (0.5, True, "2", -1, 0, 10**5000):
            for buying in (True, False):
                self.assertFalse(rules.exchange(self.p, "felt", amount, buying)[0])
            with self.assertRaises(ValueError):
                rules.loan_quote(self.p, amount, True)
        self.assertFalse(rules.exchange(self.p, "unknown", 1, True)[0])
        self.assertFalse(rules.exchange(self.p, "felt", 1, "Sell")[0])
        self.assertFalse(rules.travel(self.p, "unknown")[0])
        with patch("builtins.input", side_effect=AssertionError("unexpected prompt")):
            self.assertFalse(rules.messages(game.trade, self.p, "buy")[0])
        self.assertEqual(self.p, before)

    def test_retry_failed_save_once_per_merchant(self):
        for finish in (game.finish, rules.finish):
            player = rules.new_merchant(finish.__module__, "Normal")
            with patch.object(game, "save_score", side_effect=PermissionError):
                rules.messages(finish, player)
            self.assertTrue(player["finished"])
            self.assertFalse(player["score_saved"])
            rules.messages(finish, player)
            rules.messages(finish, player)
        self.assertEqual(game.show_high_scores(), [(500, "silk_road", "Normal"),
                                                   (250, "caravan_rules", "Normal")])

    def test_legal_itinerary_and_multiplayer_scores(self):
        other = rules.new_merchant("Second","Normal")
        self.assertTrue(rules.exchange(self.p,"felt",20,True)[0])
        total_fee = 0
        for town in ("Tash Rabat","Kashgar","Tash Rabat","Kashgar","Naryn","Osh",
                     "Samarkand","Bukhara","Samarkand","Osh","Bukhara"):
            total_fee += rules.passage(self.p,town)[0]
            self.trip(town)
            if town=="Kashgar" and self.p["cargo"]["felt"]:
                self.assertTrue(rules.exchange(self.p,"felt",20,False)[0])
        self.assertEqual((self.p["day"],total_fee,self.p["coins"]),(14,600,300))
        self.assertEqual(list(self.p["visits"].values()),[2]*6)
        self.assertIn("Visited Every Town",self.p["achievements"])
        self.assertEqual(rules.passage(other,"Osh")[0],0)
        for p in [other,self.p,other,self.p]:
            rules.finish(p)
        self.assertEqual(game.show_high_scores(),[(300,"Tester","Normal"),(250,"Second","Normal")])

    def test_return_rejections_and_event_order(self):
        self.trip("Osh")
        self.p["coins"]=99
        for target in ["Osh","Naryn"]:
            before=copy.deepcopy(self.p)
            rolls=self.roll.call_count
            self.assertFalse(rules.travel(self.p,target)[0])
            self.assertEqual((self.p,self.roll.call_count),(before,rolls))
        self.p["coins"]=100
        self.trip("Naryn")
        self.assertEqual(self.p["coins"],0)
        self.trip("Samarkand")
        self.p["coins"]=250
        self.roll.return_value=0
        self.trip("Naryn")
        self.assertEqual(self.p["coins"],120)
        self.assertEqual(self.p["visits"]["Naryn"],3)
        self.trip("Bukhara")
        before=copy.deepcopy(self.p)
        self.assertFalse(rules.travel(self.p,"Naryn")[0])
        self.assertEqual(self.p,before)
        self.assertEqual(self.p["visits"]["Tash Rabat"],0)

    def test_last_arrival_and_score_rounding(self):
        p=self.p
        p["visits"]=dict.fromkeys(game.TOWNS,1)
        for cash,interest,expected in [(751,0,375),(0,0,0),(0,7,-7)]:
            p.update(coins=cash,interest=interest)
            self.assertEqual(rules.score(p),expected)
        p["visits"]=dict.fromkeys(game.TOWNS,2)
        p["visits"]["Osh"]=1
        p.update(coins=751,interest=0,day=30)
        self.assertEqual(rules.score(p),375)
        self.assertTrue(rules.exchange(p,"felt",1,True)[0])
        self.roll.return_value=15
        self.trip("Osh")
        self.assertEqual((p["day"],rules.missing_towns(p),rules.score(p)),(32,[],666))
        p["visits"]["Osh"]=1
        self.assertEqual(rules.score(p),333)

    def test_events_news_debt_and_trades(self):
        p=self.p
        for mode,settings in game.MODES.items():
            q=rules.new_merchant("A",mode)
            self.assertEqual(q["coins"],settings["coins"])
            storm=settings["bandits"]
            gift=storm+settings["storm"]
            for roll,coins,days in [(0,80,1),(storm,100,2),(gift,145,1),(gift+7,112,1),
                                    (gift+12,92,1),(gift+17,100,1)]:
                self.roll.return_value=roll
                q.update(coins=100,day=1)
                with patch.object(game.random,"randint",return_value=45):
                    game.road_event(q)
                self.assertEqual((q["coins"],q["day"]),(coins,days))
        for price,quantity in [(20,3),(10,3)]:
            p["prices"]["felt"]=price
            self.assertTrue(rules.exchange(p,"felt",quantity,True)[0])
        p["prices"]["felt"]=15
        self.assertTrue(rules.exchange(p,"felt",2,False)[0])
        self.assertEqual(p["achievements"],[])
        self.assertIn("First Profit",rules.exchange(p,"felt",2,False)[1])
        self.assertEqual(p["costs"]["felt"],[10,10])
        for item,qty,buy in [("felt",19,True),("felt",4,False),("spices",15,True),("tea",0,True)]:
            self.assertFalse(rules.exchange(p,item,qty,buy)[0])
        p.update(rules.loan_quote(p,11,True))
        self.assertEqual(p["interest"],2)
        p.update(rules.loan_quote(p,3,False))
        self.assertEqual((p["principal"],p["interest"]),(10,0))
        for expect,target in [("correct","Bukhara"),("wrong","Naryn")]:
            p["prices"]["felt"]=30
            with patch.object(game.random,"choice",side_effect=[target,"felt",True]):
                news=rules.messages(game.market_news,p)
                self.assertEqual(news,rules.messages(game.market_news,p))
            self.assertIn("Rumour "+expect,self.trip(target))
        game.SCORE_FILE.write_text("Old,700\nbroken\nBad,x,Hard\nLoss,-3,Easy\n")
        for n in range(6):
            game.save_score("B",n,"Normal")
        self.assertEqual([s for s,_,_ in game.show_high_scores()],[700,5,4,3,2])


if __name__=="__main__":
    unittest.main()
