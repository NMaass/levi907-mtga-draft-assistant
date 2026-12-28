import unittest
from shortcuts import DEFAULT, KEYS, held_action, load_keys


class Settings(dict):
    value = dict.get


class TestShortcuts(unittest.TestCase):
    def test_default_and_upgrade(self):
        for settings in (Settings(), Settings(keys='ASBD')):
            self.assertEqual(load_keys(settings), (DEFAULT,'None'))
        self.assertEqual(load_keys(Settings(keys='ZX12')), (tuple('ZX12'),'Ctrl + Shift'))
        self.assertEqual(load_keys(Settings(keys='ZX12', shortcutsV2='F1,F2,F3,F4', modifier='Alt')),
                         (('F1','F2','F3','F4'),'Alt'))

    def test_hold_release_and_focus(self):
        for action,code in enumerate(range(0x75,0x79)):
            down={code}
            self.assertEqual(held_action(DEFAULT,'None',down.__contains__,lambda:True),action)
            self.assertIsNone(held_action(DEFAULT,'None',down.__contains__,lambda:False))
            down.clear()
            self.assertIsNone(held_action(DEFAULT,'None',down.__contains__,lambda:True))

    def test_exact_modifiers(self):
        keys=tuple('ASBD')
        down={KEYS['S'],16,17}
        self.assertEqual(held_action(keys,'Ctrl + Shift',down.__contains__,lambda:True),1)
        for modifier in ('None','Alt','Shift','Ctrl'):
            self.assertIsNone(held_action(keys,modifier,down.__contains__,lambda:True))
