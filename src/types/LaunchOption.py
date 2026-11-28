from automaton_commons.types.LaunchOptionCore import LaunchOptionCore


# ==============================================
# LaunchOption: the launch modes plus their display labels and hover help.
#
# Single source of truth, shared by the launch menu (button grid) and the
# config editor (launchMode dropdown), so both always show the same names.
# ==============================================
class LaunchOption(LaunchOptionCore):
    LAUNCH_GUI = 0
    LAUNCH = 1
    LAUNCH_LOGIN = 2
    BASIC_AUTO = 3
    MW_AND_BASIC = 4

    # id -> {key, label, tip, ...}, fields described in LaunchOptionCore. Order here is the launch menu order.
    BUTTONS = {
        LAUNCH: {"key": "open_game", "endsInGame": True, "label": "Open the game",
            "tip": "Just starts Genshin and stops at the login screen so you can log in yourself."},
        LAUNCH_LOGIN: {"key": "log_in", "endsInGame": True, "label": "Log in",
            "tip": "Starts Genshin, logs in and leaves you in the open world."},
        BASIC_AUTO: {"key": "dailies", "label": "Do dailies",
            "tip": "Starts Genshin, logs in and claims your Battle Pass and mail."},
        MW_AND_BASIC: {"key": "dailies_miliastra", "label": "Do dailies + Miliastra",
            "tip": "Starts Genshin, logs in, claims Battle Pass and mail, then runs the Miliastra combo."},
    }
