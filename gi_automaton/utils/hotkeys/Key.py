from automaton_commons.utils.hotkeys.KeyCore import KeyCore

# Example
# GET -> Key.Bag -> returns "b"
# USE -> SendKey(Key.Bag)


class _KeyProperty:
    # AHK static `=>` property: read on every access through KeyCore.get (which caches the ini value)
    def __init__(self, iniKey, default):
        self._iniKey = iniKey
        self._default = default

    def __get__(self, instance, owner):
        return owner.Get(self._iniKey, self._default)


class Key(KeyCore):
    Characters = _KeyProperty("characters_key", "c")
    Handbook = _KeyProperty("handbook_key", "F1")
    BattlePass = _KeyProperty("battlepass_key", "F4")
    Events = _KeyProperty("events_key", "F5")
    Bag = _KeyProperty("bag_key", "b")
    Interact = _KeyProperty("interact_key", "f")
    Jump = _KeyProperty("jump_key", "Space")
    MoveForward = _KeyProperty("move_forward_key", "w")
    MoveBackward = _KeyProperty("move_backward_key", "s")
    MoveLeft = _KeyProperty("move_left_key", "a")
    MoveRight = _KeyProperty("move_right_key", "d")
    Map = _KeyProperty("map_key", "m")
    Gadget = _KeyProperty("gadget_key", "z")
    PartySlot1 = _KeyProperty("party_slot_1_key", "1")
    PartySlot2 = _KeyProperty("party_slot_2_key", "2")
    PartySlot3 = _KeyProperty("party_slot_3_key", "3")
    PartySlot4 = _KeyProperty("party_slot_4_key", "4")
    ResetCamera = _KeyProperty("reset_camera_key", "MButton")

    # Miliastra Wonderland has its own keybinds, separate from Teyvat's
    MWGameplayGuide = _KeyProperty("mw_gameplay_guide_key", "F1")
    MWCurrentLobby = _KeyProperty("mw_current_lobby_key", "F2")
    MWPass = _KeyProperty("mw_pass_key", "F4")
    MWPopular = _KeyProperty("mw_popular_key", "F6")
    MWInteract = _KeyProperty("mw_interact_key", "f")
    MWRoom = _KeyProperty("mw_room_key", "p")
    MWPartySlot1 = _KeyProperty("mw_party_slot_1_key", "1")
    MWPartySlot2 = _KeyProperty("mw_party_slot_2_key", "2")
    MWPartySlot3 = _KeyProperty("mw_party_slot_3_key", "3")
    MWPartySlot4 = _KeyProperty("mw_party_slot_4_key", "4")
