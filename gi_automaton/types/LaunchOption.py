from automaton_commons.types.LaunchOptionCore import LaunchOptionCore


# ==============================================
# LaunchOption: the launch modes plus their display labels and hover help.
#
# Single source of truth, shared by the launch menu (button grid) and the
# config editor (launchMode dropdown), so both always show the same names.
# ==============================================
class LaunchOption(LaunchOptionCore):
    LAUNCH = "open_game"
    LAUNCH_LOGIN = "log_in"
    DAILIES = "dailies"
    DAILIES_MILIASTRA = "dailies_miliastra"

    # key -> {label, tip, ...}, fields described in LaunchOptionCore. Order here is the launch menu order.
    BUTTONS = {
        LAUNCH: {"endsInGame": True, "label": "Open the game",
            "tip": "Just starts Genshin and stops at the login screen so you can log in yourself."},
        LAUNCH_LOGIN: {"endsInGame": True, "label": "Log in",
            "tip": "Starts Genshin, logs in and leaves you in the open world."},
        DAILIES: {"label": "Do dailies",
            "tip": "Starts Genshin, logs in and claims your Battle Pass and mail."},
        DAILIES_MILIASTRA: {"label": "Do dailies and Miliastra",
            "tip": "Starts Genshin, logs in, claims Battle Pass and mail, then runs the Miliastra combo."},
    }
