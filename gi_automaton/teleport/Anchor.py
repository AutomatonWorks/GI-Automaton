from gi_automaton.Constants import Nation


class Anchor:
    NAMES = {
        Nation.MONDSTADT: "Mondstadt",
        Nation.LIYUE: "Liyue",
        Nation.INAZUMA: "Inazuma",
        Nation.SUMERU: "Sumeru",
        Nation.FONTAINE: "Fontaine",
        Nation.NATLAN: "Natlan",
        Nation.NOD_KRAI: "NodKrai",
        Nation.SNEZHNAYA: "Snezhnaya",
        Nation.TRAIN: "Train",
    }

    @staticmethod
    def NameOf(anchorRef):
        return Anchor.NAMES[anchorRef] if isinstance(anchorRef, int) else anchorRef.__name__

    @staticmethod
    def FromName(name):
        for anchorId, anchorName in Anchor.NAMES.items():
            if anchorName == name:
                return anchorId
        return 0

    @staticmethod
    def Teleport(anchorRef):
        from gi_automaton.teleport.Teleportation import Teleportation

        if anchorRef == Nation.TRAIN:
            return Teleportation.ToTrain()
        if isinstance(anchorRef, int):
            return Teleportation.ToNation(anchorRef)
        return anchorRef.Teleport()
