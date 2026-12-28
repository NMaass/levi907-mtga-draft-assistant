"""Windows virtual keys used only while Arena is in the foreground."""
DEFAULT = ('F6', 'F7', 'F8', 'F9')
KEYS = {f'F{i}': 0x6f+i for i in range(1, 13)}
KEYS.update({c: ord(c) for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'})
MODIFIERS = {'None': (), 'Shift': (16,), 'Ctrl': (17,), 'Ctrl + Shift': (17,16), 'Alt': (18,)}


def load_keys(settings):
    keys = tuple(settings.value('shortcutsV2', '').split(','))
    modifier = settings.value('modifier', 'None')
    if len(keys)==4 and len(set(keys))==4 and all(k in KEYS for k in keys) and modifier in MODIFIERS:
        return keys, modifier
    # Old releases stored only four letters/digits and always required Alt.
    legacy = settings.value('keys', 'ASBD')
    if legacy != 'ASBD' and len(legacy)==4 and len(set(legacy))==4 and all(k in KEYS for k in legacy):
        return tuple(legacy), 'Ctrl + Shift'
    return DEFAULT, 'None'


def held_action(keys, modifier, pressed, foreground):
    action = next((i for i,k in enumerate(keys) if pressed(KEYS[k])), None)
    if action is None:
        return None
    required = MODIFIERS[modifier]
    if any(bool(pressed(k)) != (k in required) for k in (16,17,18,91,92)):
        return None
    return action if foreground() else None
