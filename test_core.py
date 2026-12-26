import unittest
from core import *

class TestDraft(unittest.TestCase):
    def test_pool(self):
        a=Arena()
        a.line('Draft.Notify {"draftId":"x","SelfPack":1,"SelfPick":1,"PackCards":"106226,106225,20"}')
        for i in range(2):
            a.line('{"DraftId":"x","Pack":1,"Pick":1,"GrpIds":[106226]}')
        self.assertEqual(a.pool('WU'),('WU',[0,0,1],0))
        self.assertEqual(a.pool('BR')[1],[0,0,0])
        a.line('Draft.Notify {"draftId":"x","SelfPack":1,"SelfPick":9,"PackCards":"106225"}')
        self.assertEqual(a.missing,['20'])
        a.line('GameStateMessage')
        self.assertEqual(a.mode,'Match')
        a.line('MatchGameRoomStateType_MatchCompleted')
        self.assertEqual(a.mode,'Idle')
        a.line('Draft.Notify {"draftId":"y","SelfPack":1,"SelfPick":1,"PackCards":"777"}')
        self.assertFalse(a.picks)
        self.assertIsNone(a.code)

    def test_data(self):
        for db in SETS.values():
            self.assertGreater(len(db),200)
            for card in db.values():
                r=rows(card,'')
                self.assertLessEqual(len(r),4)
                self.assertEqual(r,sorted(r,key=lambda x:-x[1]))
                for g,n,w in card['stats'].values():
                    self.assertTrue(g>=n>=w>=0)
