import json
import os
import random
from typing import Dict, List, Optional, Tuple

from model.questmanager import HERNI_POOL, _vytvor_questy

KATEGORIE = ["Vzhled", "Výhody", "Útok"]


class Polozka:
    def __init__(self, id: str, kategorie: str, nazev: str, popis: str, cena: int,
                 typ: str, aktivni: bool = False, data: Optional[dict] = None):
        self.id = id
        self.kategorie = kategorie
        self.nazev = nazev
        self.popis = popis
        self.cena = cena
        self.typ = typ
        self.aktivni = aktivni
        self.data = data or {}


POLOZKY = [
    # --- Vzhled ---
    Polozka("tema_modra", "Vzhled", "Modrá šachovnice", "Chladné modré pole.", 150,
            "tema", True, {"barvy": ["#dee3e6", "#8ca2ad"]}),
    Polozka("tema_zelena", "Vzhled", "Zelená šachovnice", "Klasická turnajová zelená.", 150,
            "tema", True, {"barvy": ["#eeeed2", "#769656"]}),
    Polozka("tema_fialova", "Vzhled", "Fialová šachovnice", "Fialové pole pro odvážné.", 200,
            "tema", True, {"barvy": ["#e8dff5", "#8b6fb3"]}),
    Polozka("efekt_tahu", "Vzhled", "Efekt tahu", "Jiskry na poli, kam táhneš.", 100, "efekt", aktivni=True),
    Polozka("efekt_ztraty", "Vzhled", "Efekt ztráty", "Záblesk, když ti sebere figurku.", 120, "efekt", aktivni=True),
    Polozka("efekt_brani", "Vzhled", "Efekt braní", "Záblesk, když sebereš ty.", 120, "efekt", aktivni=True),
    # --- Výhody ---
    Polozka("plus_cas", "Výhody", "+60 sekund", "Hned přidá minutu na hodiny.", 100, "okamzite", True),
    Polozka("novy_quest", "Výhody", "Výměna questu", "Nesplněný quest hry za nový.", 80, "okamzite", True),
    Polozka("dvojity_tah", "Výhody", "Dvojitý tah", "Jednou táhneš dvakrát po sobě.", 300, "schopnost", aktivni=True),
    Polozka("stit", "Výhody", "Štít", "Jedna tvá figurka nejde 1 kolo sebrat.", 200, "schopnost", aktivni=True),
    # --- Útok ---
    Polozka("sabotaz", "Útok", "Sabotáž hodin", "Soupeři ubude 30 sekund.", 150, "okamzite", True),
    Polozka("zmrazeni", "Útok", "Zmrazení", "Soupeřova figurka se 1 kolo nehne.", 250, "schopnost", aktivni=True),
    Polozka("zed", "Útok", "Zeď", "Zablokuje pole, přes které soupeř 1 kolo netáhne.", 250, "schopnost", aktivni=True),
]


class Obchod:
    ukladat = True
    SOUBOR = "obchod.json"
    BARVY = (1, -1)

    def __init__(self, quest_manager, hra=None):
        self.qm = quest_manager
        self.hra = hra
        self.vlastni: Dict[int, List[str]] = {1: [], -1: []}
        self.tema: Dict[int, Optional[str]] = {1: None, -1: None}

        koren = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.soubor = os.path.join(koren, self.SOUBOR)
        self._nacti()

    @staticmethod
    def polozky(kategorie: str) -> List[Polozka]:
        return [p for p in POLOZKY if p.kategorie == kategorie]

    @staticmethod
    def najdi(id: Optional[str]) -> Optional[Polozka]:
        return next((p for p in POLOZKY if p.id == id), None)

    def barvy_tematu(self, barva: int) -> Optional[List[str]]:
        p = self.najdi(self.tema[barva])
        return p.data.get("barvy") if p else None


    HOTOVE_TYPY = ("tema", "okamzite")

    def je_hotova(self, p: Polozka) -> bool:
        return p.aktivni and p.typ in self.HOTOVE_TYPY

    def stav_tlacitka(self, barva: int, p: Polozka) -> Tuple[str, str]:
        if not self.je_hotova(p):
            return "Brzy", "disabled"
        if p.typ == "tema" and p.id in self.vlastni[barva]:
            return ("✔ Používáš", "normal") if self.tema[barva] == p.id else ("Použít", "normal")
        return "Koupit", "normal"


    def akce(self, barva: int, id: str) -> Tuple[bool, str]:
        p = self.najdi(id)
        if p is None or not self.je_hotova(p):
            return False, "Tato věc zatím není k dispozici."

        if p.typ == "tema" and id in self.vlastni[barva]:
            if self.tema[barva] == id:
                self.tema[barva] = None
                zprava = "Vráceno výchozí téma."
            else:
                self.tema[barva] = id
                zprava = f"Používáš: {p.nazev}."
            self._uloz()
            return True, zprava
        return self.kup(barva, id)

    def kup(self, barva: int, id: str) -> Tuple[bool, str]:
        p = self.najdi(id)
        if p is None or not p.aktivni:
            return False, "Tato věc zatím není k dispozici."

        mam = self.qm.body_celkem[barva]
        if mam < p.cena:
            return False, f"Chybí ti ještě {p.cena - mam} bodů."

        if p.typ == "tema":
            self.vlastni[barva].append(p.id)
            self.tema[barva] = p.id
            zprava = f"Koupeno a nasazeno: {p.nazev}."
        elif p.typ == "okamzite":
            ok, zprava = self._pouzij(barva, p)
            if not ok:
                return False, zprava
        else:
            return False, "Tato věc zatím není k dispozici."

        self.qm.body_celkem[barva] -= p.cena
        self.qm._uloz()
        self._uloz()
        return True, zprava

    def _pouzij(self, barva: int, p: Polozka) -> Tuple[bool, str]:
        gm = self.hra
        if gm is None or gm.konec:
            return False, "Hra už skončila."
        if p.id == "plus_cas":
            gm.zbyva[barva] += 60
            return True, "Přidáno 60 sekund."
        if p.id == "sabotaz":
            gm.zbyva[-barva] = max(1.0, gm.zbyva[-barva] - 30)
            return True, "Soupeři ubylo 30 sekund."
        if p.id == "novy_quest":
            return self._vymen_quest(barva)
        return False, "Tato věc zatím není k dispozici."

    def _vymen_quest(self, barva: int) -> Tuple[bool, str]:
        questy = self.qm.hra_questy[barva]
        nesplnene = [q for q in questy if not q.splneno]
        if not nesplnene:
            return False, "Nemáš žádný nesplněný quest k výměně."
        drzene = {q.id_quest for q in questy}
        volne = [d for d in HERNI_POOL if d[0] not in drzene]
        if not volne:
            return False, "Není z čeho vybrat."
        stary = random.choice(nesplnene)
        novy = _vytvor_questy([random.choice(volne)], "hra")[0]
        questy[questy.index(stary)] = novy
        return True, f"Nový quest: {novy.nazev}."

    def _nacti(self) -> None:
        try:
            with open(self.soubor, "r", encoding="utf-8") as f:
                data = json.load(f)
            for b in self.BARVY:
                zaznam = data.get(str(b), {})
                self.vlastni[b] = [i for i in zaznam.get("vlastni", []) if self.najdi(i)]
                tema = zaznam.get("tema")
                self.tema[b] = tema if tema in self.vlastni[b] else None
        except (OSError, ValueError, TypeError, AttributeError):
            pass

    def _uloz(self) -> None:
        if not Obchod.ukladat:
            return
        data = {str(b): {"vlastni": self.vlastni[b], "tema": self.tema[b]} for b in self.BARVY}
        try:
            with open(self.soubor, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError:
            pass