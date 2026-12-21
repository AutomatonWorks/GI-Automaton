from automaton_commons.utils.hotkeys.QoLKey import QoLKey, _KeyProperty


# Genshin's dialogue buttons, set in the QoL buttons tab (Dialogue). Alt, which shows their caps, stays fixed.
class DialogueKey(QoLKey):
    Auto = _KeyProperty("qol_dialogue_auto", "v")
    Log = _KeyProperty("qol_dialogue_log", "l")
    HideUi = _KeyProperty("qol_dialogue_hide_ui", "h")
    Audio = _KeyProperty("qol_dialogue_audio", "m")
    Notes = _KeyProperty("qol_dialogue_notes", "n")
