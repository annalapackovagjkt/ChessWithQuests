import json
import os
from random import sample
from typing import List, Dict, Any

from model.quest import Quest

HERNI_POOL = [
    (1, "Seber koně", "sebrana", 1, "Kůň", 50),
    (2, "Seber střelce", "sebrana", 1, "Střelec", 50),
    (3, "Seber věž", "sebrana", 1, "Věž", 80),
    (4, "Seber dámu", "sebrana", 1, "Dáma", 150),
    (5, "Seber 3 pěšáky", "sebrana", 3, "Pěšák", 50),
    (6, "Seber 5 figurek", "sebrana", 5, None, 100),
    (7, "Proveď rošádu", "rosada", 1, None, 80),
    (8, "Dej soupeři šach", "sach", 1, None, 50),
    (9, "Proměň pěšáka", "promena", 1, None, 100),
    (10, "Vezmi pěšáka braním mimochodem", "mimochodem", 1, None, 150),
    (11, "Odehraj 15 tahů", "tah", 15, None, 50),
]

CELKOVE_POOL = [
    (101, "Odehraj 3 hry", "konec", 3, None, 100),
    (102, "Seber celkem 20 figurek", "sebrana", 20, None, 150),
    (103, "Proveď 3 rošády", "rosada", 3, None, 150),
    (104, "Dej celkem 10 šachů", "sach", 10, None, 150),
    (105, "Proměň 3 pěšáky", "promena", 3, None, 200),
    (106, "Dej první šach mat", "mat", 1, None, 200),
    (107, "Odehraj 10 her", "konec", 10, None, 300),
    (108, "Seber celkem 10 koní", "sebrana", 10, "Kůň", 200),
    (109, "Vezmi 3× mimochodem", "mimochodem", 3, None, 300),
    (110, "Seber celkem 100 figurek", "sebrana", 100, None, 500),
    (111, "Dej 5 šach matů", "mat", 5, None, 400),
    (112, "Odehraj 25 her", "konec", 25, None, 500),
]


def _vytvor_questy(pool, kategorie: str) -> List[Quest]:
    return [
        Quest(i, n, n, odmena=o, kategorie=kategorie, udalost=u, cil=c, figurka=f)
        for (i, n, u, c, f, o) in pool
    ]


class QuestManager:
    ukladat = True
    SOUBOR = "questy_celkem.json"
    POCET_HERNICH = 3
    POCET_CELKOVYCH = 2
    BARVY = (1, -1)

    def __init__(self, field_type: str = "StandardQuests"):
        self.field_type: str = field_type
        # klíč = barva hráče
        self.hra_questy: Dict[int, List[Quest]] = {1: [], -1: []}
        self.celkove_questy: Dict[int, List[Quest]] = {
            b: _vytvor_questy(CELKOVE_POOL, "celkove") for b in self.BARVY
        }
        self.dokonceno_ted: Dict[int, List[int]] = {1: [], -1: []}

        self.body_hra: Dict[int, int] = {1: 0, -1: 0}
        self.body_celkem: Dict[int, int] = {1: 0, -1: 0}

        koren = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.soubor = os.path.join(koren, self.SOUBOR)
        self._nacti()
        self.nova_hra()

    def nova_hra(self) -> None:
        for b in self.BARVY:
            vyber = sample(HERNI_POOL, self.POCET_HERNICH)
            self.hra_questy[b] = _vytvor_questy(vyber, "hra")
            self.body_hra[b] = 0

    def prida_quest(self, quest: Quest, barva: int = 1) -> None:
        if quest.kategorie == "celkove":
            self.celkove_questy[barva].append(quest)
        else:
            self.hra_questy[barva].append(quest)

    def zobrazene_celkove(self, barva: int) -> List[Quest]:
        hotove = [q for q in self.celkove_questy[barva] if q.id_quest in self.dokonceno_ted[barva]]
        aktivni = [q for q in self.celkove_questy[barva] if not q.splneno]
        return hotove + aktivni[:self.POCET_CELKOVYCH]

    def zkontroluj_questy(self, herni_data: Dict[str, Any]) -> List[Quest]:
        barva = herni_data.get("barva")
        hraci = [barva] if barva in self.BARVY else list(self.BARVY)

        nove_splnene = []
        zmena = False

        for b in hraci:
            for q in self.hra_questy[b] + self.celkove_questy[b]:
                if q.splneno:
                    continue
                postup_pred = q.postup
                if q.vyhodnot(herni_data):
                    q.splneno = True
                    q.splnil = b
                    nove_splnene.append(q)
                    self.body_hra[b] += q.odmena
                    self.body_celkem[b] += q.odmena
                    zmena = True
                    if q.kategorie == "celkove":
                        self.dokonceno_ted[b].append(q.id_quest)
                if q.kategorie == "celkove" and q.postup != postup_pred:
                    zmena = True

        if zmena:
            self._uloz()
        return nove_splnene

    def udalost(self, typ: str, barva=None, **data) -> List[Quest]:
        return self.zkontroluj_questy({"udalost": typ, "barva": barva, **data})

    def _nacti(self) -> None:
        try:
            with open(self.soubor, "r", encoding="utf-8") as f:
                data = json.load(f)
            for b in self.BARVY:
                zaznam_hrace = data.get(str(b), {})
                if "questy" in zaznam_hrace:                 # nový formát
                    zaznamy = zaznam_hrace["questy"]
                    self.body_celkem[b] = int(zaznam_hrace.get("body", 0))
                else:
                    zaznamy = zaznam_hrace
                for q in self.celkove_questy[b]:
                    zaznam = zaznamy.get(str(q.id_quest))
                    if zaznam:
                        q.postup = int(zaznam.get("postup", 0))
                        q.splneno = bool(zaznam.get("splneno", False))
                        q.splnil = zaznam.get("splnil")
        except (OSError, ValueError, TypeError, AttributeError):
            pass

    def _uloz(self) -> None:
        if not QuestManager.ukladat:
            return
        data = {
            str(b): {
                "body": self.body_celkem[b],
                "questy": {
                    str(q.id_quest): {"postup": q.postup, "splneno": q.splneno, "splnil": q.splnil}
                    for q in self.celkove_questy[b]
                },
            }
            for b in self.BARVY
        }
        try:
            with open(self.soubor, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError:
            pass