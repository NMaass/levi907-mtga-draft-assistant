import unittest
from shortcuts import DEFAULT, KEYS, held_action, load_keys


class Settings(dict):
    value = dict.get


class TestShortcuts(unittest.TestCase):
    def test_default_and_upgrade(self):
        for settings in (Settings(), Settings(keys='ASBD')):
            self.assertEqual(load_keys(settings), (DEFAULT,'Alt'))
        self.assertEqual(load_keys(Settings(keys='ZX12')), (tuple('ZX12'),'Alt'))
        self.assertEqual(load_keys(Settings(keys='ZX12', shortcutsV2='F1,F2,F3,F4', modifier='Alt')),
                         (('F1','F2','F3','F4'),'Alt'))

    def test_hold_release_and_focus(self):
        for action,code in enumerate(map(ord,"ASBD")):
            down={18,code}
            self.assertEqual(held_action(DEFAULT,'Alt',down.__contains__,lambda:True),action)
            self.assertIsNone(held_action(DEFAULT,'Alt',down.__contains__,lambda:False))
            down.remove(18)
            self.assertIsNone(held_action(DEFAULT,'Alt',down.__contains__,lambda:True))
            down={18}
            self.assertIsNone(held_action(DEFAULT,'Alt',down.__contains__,lambda:True))

    def test_saved_function_keys(self):
        keys, modifier=load_keys(Settings(shortcutsV2='F6,F7,F8,F9',modifier='None'))
        self.assertEqual(held_action(keys,modifier,{0x75}.__contains__,lambda:True),0)

    def test_exact_modifiers(self):
        keys=tuple('ASBD')
        down={KEYS['S'],16,17}
        self.assertEqual(held_action(keys,'Ctrl + Shift',down.__contains__,lambda:True),1)
        for modifier in ('None','Alt','Shift','Ctrl'):
            self.assertIsNone(held_action(keys,modifier,down.__contains__,lambda:True))
