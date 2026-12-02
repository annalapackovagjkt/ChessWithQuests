from typing import List, Dict, Any, Optional


class Quest:

    def __init__(self, id_quest: int, nazev: str, popis: str = "", odmena: int = 100,
                 kategorie: str = "hra", udalost: str = "", cil: int = 1,
                 figurka: Optional[str] = None):
        self.id_quest = id_quest
        self.nazev = nazev
        self.popis = popis or nazev
        self.odmena = odmena
        self.kategorie = kategorie
        self.udalost = udalost
        self.cil = cil
        self.figurka = figurka
        self.postup: int = 0
        self.splneno: bool = False
        self.splnil: Optional[int] = None

    def vyhodnot(self, herni_data: Dict[str, Any]) -> bool:
        if herni_data.get("udalost") != self.udalost:
            return False
        if self.figurka is not None and herni_data.get("figurka") != self.figurka:
            return False
        self.postup += 1
        return self.postup >= self.cil