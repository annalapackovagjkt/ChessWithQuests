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
    (5, "Seberte dohromady 3 pěšáky", "sebrana", 3, "Pěšák", 50),
    (6, "Seberte dohromady 5 figurek", "sebrana", 5, None, 100),
    (7, "Proveď rošádu", "rosada", 1, None, 80),
    (8, "Dej soupeři šach", "sach", 1, None, 50),
    (9, "Proměň pěšáka", "promena", 1, None, 100),
    (10, "Vezmi pěšáka braním mimochodem", "mimochodem", 1, None, 150),
    (11, "Odehrajte dohromady 20 tahů", "tah", 20, None, 50),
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


class QuestManager:
    ukladat = True
    SOUBOR = "questy_celkem.json"
    POCET_HERNICH = 5
    POCET_CELKOVYCH = 5

    def __init__(self, field_type: str = "StandardQuests"):
        self.field_type: str = field_type
        self.seznam_questu: List[Quest] = []
        self.celkove_questy: List[Quest] = []
            Quest(i, n, n, odmena=o, kategorie="celkove", udalost=u, cil=c, figurka=f)
            for (i, n, u, c, f, o) in CELKOVE_POOL
        ]
        self.dokonceno_ted: List[int] = []
        koren = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.soubor = os.path.join(koren, self.SOUBOR)
        self._nacti()
        self.nova_hra()

    def nova_hra(self) -> None:
        vyber = sample(HERNI_POOL, self.POCET_HERNICH)
        self.seznam_questu = [
            Quest(i, n, n, odmena=o, kategorie="hra", udalost=u, cil=c, figurka=f)
            for (i, n, u, c, f, o) in vyber
        ]

    def prida_quest(self, quest: Quest) -> None:
        if quest.kategorie == "celkove":
            self.celkove_questy.append(quest)
        else:
            self.seznam_questu.append(quest)

    def zobrazene_celkove(self) -> List[Quest]:
        hotove = [q for q in self.celkove_questy if q.id_quest in self.dokonceno_ted]
        aktivni = [q for q in self.celkove_questy if not q.splneno]
        return hotove + aktivni[:self.POCET_CELKOVYCH]

    def zkontroluj_questy(self, herni_data: Dict[str, Any]) -> List[Quest]:
        nove_splnene = []
        zmena_celkovych = False

        for q in self.seznam_questu + self.celkove_questy:
            if q.splneno:
                continue
            postup_pred = q.postup
            if q.vyhodnot(herni_data):
                q.splneno = True
                q.splnil = herni_data.get("barva")
                nove_splnene.append(q)
                if q.kategorie == "celkove":
                    self.dokonceno_ted.append(q.id_quest)
            if q.kategorie == "celkove" and q.postup != postup_pred:
                zmena_celkovych = True

        if zmena_celkovych:
            self._uloz()
        return nove_splnene

    def udalost(self, typ: str, barva=None, **data) -> List[Quest]:
        return self.zkontroluj_questy({"udalost": typ, "barva": barva, **data})

    def _nacti(self) -> None:
        try:
            with open(self.soubor, "r", encoding="utf-8") as f:
                data = json.load(f)
            for q in self.celkove_questy:
                zaznam = data.get(str(q.id_quest))
                if zaznam:
                    q.postup = int(zaznam.get("postup", 0))
                    q.splneno = bool(zaznam.get("splneno", False))
                    q.splnil = zaznam.get("splnil")
        except (OSError, ValueError, TypeError, AttributeError):
            pass

    def _uloz(self) -> None:
        if not QuestManager.ukladat:
            return
        data = {str(q.id_quest): {"postup": q.postup, "splneno": q.splneno, "splnil": q.splnil}
                for q in self.celkove_questy}
        try:
            with open(self.soubor, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError:
            pass