from typing import List, Optional, Tuple
from model.tah import Tah
from model.revizortahu import RevizorTahu
from model.timer import Timer
from model.questmanager import QuestManager
from model.logger import GameLogger
from model.metadatawriter import MetadataWriter
from model.chessnotationwriter import ChessNotationWriter
from model.hrac import Hrac
from model.uzivatel import Uzivatel
from model.herniplocha import HerniPlocha
from model.figurka import Figurka
from model.quest import Quest
from model.dama import Dáma
from model.vez import Věž
from model.kun import Kůň
from model.strelec import Střelec
import time
from model.obchod import Obchod


class GameManager:

    PISMENA = {"Král": "K", "Dáma": "D", "Věž": "V", "Střelec": "S", "Kůň": "J", "Pěšák": ""}

    @staticmethod
    def _pole(pozice: Tuple[int, int]) -> str:
        return "abcdefgh"[pozice[0]] + str(pozice[1] + 1)

    def __init__(self, plocha: Optional[HerniPlocha] = None, hraci: Optional[List[Hrac]] = None):
        self.plocha: HerniPlocha = plocha if plocha else HerniPlocha()
        self.hraci: List[Hrac] = hraci if hraci is not None else [
            Hrac(id_hrace=1, jmeno="Bílý", barva_tym=1),
            Hrac(id_hrace=2, jmeno="Černý", barva_tym=-1)
        ]
        self.aktivni_hrac: int = 0
        self.aktualni_tah: Optional[Tah] = None

        self.casovac: Timer = Timer()
        self.game_logger: GameLogger = GameLogger("zapas.log")
        self.revizor_tahu: RevizorTahu = RevizorTahu(self.plocha)
        self.quest_manager: QuestManager = QuestManager()
        self.obchod: Obchod = Obchod(self.quest_manager, self)

        self.metadata_writer: MetadataWriter = MetadataWriter()
        self.chess_writer: ChessNotationWriter = ChessNotationWriter("PGN")
        self.sebrane = {1: [], -1: []}
        self.konec: bool = False
        self.pulty_bez_zmeny: int = 0
        self.pozice_pocty: dict = {}
        self._zaznamenej_pozici()
        self.zbyva = {1: 600.0, -1: 600.0}
        self.posledni_tik = time.monotonic()

    def zacni_tah(self) -> Tah:
        self.aktualni_tah = Tah()
        return self.aktualni_tah

    def mozne_tahy(self) -> List[Tah]:
        return []

    def zrus_tah(self) -> None:
        self.aktualni_tah = None

    def ukonci_hru(self, zprava: str) -> None:
        self.game_logger.konec_hry(zprava)
        self.quest_manager.udalost("konec")
        if zprava.startswith("Šach mat"):
            vitez = 1 if "Bílý" in zprava else -1
            self.quest_manager.udalost("mat", vitez)

    def proved_tah(self, odkud: Tuple[int, int], kam: Tuple[int, int], promena: str = "Dáma") -> bool:
        if self.konec:
            return False
        self.aktualizuj_cas()
        if self.konec:
            return False

        figurka = self.plocha.get_figurka(*odkud)
        hrac = self.hraci[self.aktivni_hrac]

        if figurka is None or figurka.barva_tym != hrac.barva_tym:
            return False
        if kam not in self.revizor_tahu.generuj_bezpecne_tahy(odkud):
            return False

        mimochodem = False
        sebrana = self.plocha.get_figurka(*kam)
        if figurka.nazev == "Pěšák" and sebrana is None and kam[0] != odkud[0]:
            sebrana = self.plocha.get_figurka(kam[0], odkud[1])
            self.plocha.mrizka[odkud[1]][kam[0]] = None
            mimochodem = True
        if sebrana is not None:
            self.sebrane[figurka.barva_tym].append(sebrana)

        self.plocha.posun_figurku(odkud, kam)
        figurka.se_hybala = True

        rosada = figurka.nazev == "Král" and abs(kam[0] - odkud[0]) == 2
        if rosada:
            y = kam[1]
            if kam[0] == 6:
                vez_odkud, vez_kam = (7, y), (5, y)
            else:
                vez_odkud, vez_kam = (0, y), (3, y)
            vez = self.plocha.get_figurka(*vez_odkud)
            self.plocha.posun_figurku(vez_odkud, vez_kam)
            vez.se_hybala = True

        if figurka.nazev == "Pěšák" and abs(kam[1] - odkud[1]) == 2:
            self.revizor_tahu.en_passant_cil = (odkud[0], (odkud[1] + kam[1]) // 2)
        else:
            self.revizor_tahu.en_passant_cil = None

        if figurka.nazev == "Pěšák" or sebrana is not None:
            self.pulty_bez_zmeny = 0
        else:
            self.pulty_bez_zmeny += 1

        promena_zapis = ""
        posledni_radek = 7 if figurka.barva_tym == 1 else 0
        if figurka.nazev == "Pěšák" and kam[1] == posledni_radek:
            tridy = {"Dáma": Dáma, "Věž": Věž, "Kůň": Kůň, "Střelec": Střelec}
            if promena not in tridy:
                promena = "Dáma"
            nova = tridy[promena](barva_tym=figurka.barva_tym)
            self.plocha.poloz_figurku(nova, kam[0], kam[1])
            promena_zapis = "=" + self.PISMENA[promena]

        self.aktivni_hrac = (self.aktivni_hrac + 1) % len(self.hraci)
        self._zaznamenej_pozici()

        if rosada:
            zapis = "O-O" if kam[0] == 6 else "O-O-O"
        else:
            zapis = (self.PISMENA[figurka.nazev] + self._pole(odkud)
                     + ("x" if sebrana is not None else "-")
                     + self._pole(kam) + promena_zapis)

        dalsi = self.hraci[self.aktivni_hrac].barva_tym
        if self.revizor_tahu.check_mat(dalsi):
            zapis += "#"
        elif self.revizor_tahu.check_sach(dalsi):
            zapis += "+"

        cislo = len(self.chess_writer.game_transcript) // 2 + 1
        self.chess_writer.pridat_tah(zapis)
        self.game_logger.zapis_tah(cislo, figurka.barva_tym, zapis)

        barva = figurka.barva_tym
        qs = self.quest_manager
        if sebrana is not None:
            qs.udalost("sebrana", barva, figurka=sebrana.nazev)
        if mimochodem:
            qs.udalost("mimochodem", barva)
        if rosada:
            qs.udalost("rosada", barva)
        if promena_zapis:
            qs.udalost("promena", barva)
        if zapis[-1] in "+#":
            qs.udalost("sach", barva)
        qs.udalost("tah", barva)
        return True

    @property
    def _klic_pozice(self):
        figurky = self.revizor_tahu._figurky()
        rozlozeni = tuple((x, y, f.nazev, f.barva_tym) for x, y, f in figurky)
        prava = tuple((x, y) for x, y, f in figurky
                      if f.nazev in ("Král", "Věž") and not f.se_hybala)
        return (rozlozeni, self.aktivni_hrac, prava, self.revizor_tahu.en_passant_cil)

    def _zaznamenej_pozici(self) -> None:
        klic = self._klic_pozice
        self.pozice_pocty[klic] = self.pozice_pocty.get(klic, 0) + 1

    def _nedostatek_materialu(self) -> bool:
        ostatni = [(x, y, f) for x, y, f in self.revizor_tahu._figurky() if f.nazev != "Král"]
        if not ostatni:
            return True
        if len(ostatni) == 1 and ostatni[0][2].nazev in ("Střelec", "Kůň"):
            return True
        if all(f.nazev == "Střelec" for _, _, f in ostatni):
            if len({(x + y) % 2 for x, y, _ in ostatni}) == 1:
                return True
        return False

    def aktualizuj_cas(self) -> Optional[str]:
        ted = time.monotonic()
        uplynulo = ted - self.posledni_tik
        self.posledni_tik = ted

        if self.konec:
            return None

        barva = self.hraci[self.aktivni_hrac].barva_tym
        self.zbyva[barva] = max(0.0, self.zbyva[barva] - uplynulo)

        if self.zbyva[barva] <= 0:
            self.konec = True
            vitez = "Černý" if barva == 1 else "Bílý"
            return f"Čas vypršel! Vyhrál {vitez}."
        return None

    def stav_hry(self) -> Optional[str]:
        barva = self.hraci[self.aktivni_hrac].barva_tym

        if self.revizor_tahu.check_mat(barva):
            self.konec = True
            vitez = "Černý" if barva == 1 else "Bílý"
            return f"Šach mat! Vyhrál {vitez}."
        if self.revizor_tahu.check_pat(barva):
            self.konec = True
            return "Pat – remíza."
        if self._nedostatek_materialu():
            self.konec = True
            return "Remíza – nedostatek materiálu."
        if self.pulty_bez_zmeny >= 100:
            self.konec = True
            return "Remíza – pravidlo 50 tahů."
        if self.pozice_pocty.get(self._klic_pozice, 0) >= 3:
            self.konec = True
            return "Remíza – trojí opakování pozice."
        return None

    def uloz_log(self) -> None:
        if self.aktualni_tah:
            self.game_logger.uloz_tah(self.aktualni_tah)
            self.chess_writer.pridat_tah(str(self.aktualni_tah))

            self.casovac.pocitej_cas(self.aktivni_hrac)
            self.aktivni_hrac = (self.aktivni_hrac + 1) % len(self.hraci)

    def get_stav(self) -> int:
        return 0

    def najdi_uzivatele(self, user_id: int) -> Optional[Uzivatel]:
        for hrac in self.hraci:
            if hrac.uzivatel and hrac.uzivatel.id_uzivatele == user_id:
                return hrac.uzivatel
        return Uzivatel(user_id, f"Uživatel_{user_id}")