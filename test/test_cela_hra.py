"""
Kompletní testy hry ChessWithQuests.

Spuštění v PyCharmu: pravý klik do souboru -> Run 'Python tests in test_cela_hra.py'
Nebo v terminálu ve složce projektu:  python -m unittest test.test_cela_hra -v

Obsah:
  1. deska a začáteční postavení
  2. pohyb jednotlivých figurek (kontrola proti známým šachovým číslům)
  3. blokování a braní
  4. šach, přišpendlení, mat, pat
  5. rošáda, braní mimochodem, proměna pěšáka
  6. remízy (materiál, 50 tahů, trojí opakování)
  7. hodiny
  8. zápis tahů a log
  9. questy a body
 10. obchod
 11. 100 simulovaných náhodných partií, v nichž se po každém tahu kontrolují pravidla
"""
import os
import random
import tempfile
import time
import unittest

from model.logger import GameLogger
from model.questmanager import QuestManager
from model.obchod import Obchod, POLOZKY, KATEGORIE

# testy nesmí zapisovat do skutečných souborů hry
GameLogger.zapis_povolen = False
QuestManager.ukladat = False
Obchod.ukladat = False

from model.manager import GameManager
from model.herniplocha import HerniPlocha
from model.quest import Quest
from model.pesak import Pěšák
from model.vez import Věž
from model.kun import Kůň
from model.strelec import Střelec
from model.dama import Dáma
from model.kral import Král

BILY, CERNY = 1, -1


# ----------------------------------------------------------------- pomocné funkce
def priprav(gm, figurky, na_tahu=0):
    """Vyprázdní desku a postaví zadané figurky: [(Třída, barva, x, y), ...]."""
    gm.plocha.mrizka = [[None for _ in range(8)] for _ in range(8)]
    for cls, barva, x, y in figurky:
        gm.plocha.poloz_figurku(cls(barva_tym=barva), x, y)
    gm.aktivni_hrac = na_tahu
    gm.revizor_tahu.en_passant_cil = None
    gm.pozice_pocty = {}
    gm.pulty_bez_zmeny = 0
    gm.konec = False
    gm.sebrane = {1: [], -1: []}
    gm.chess_writer.game_transcript = []
    gm._zaznamenej_pozici()


def tahy(gm, x, y):
    return gm.revizor_tahu.generuj_bezpecne_tahy((x, y))


def hraj(gm, *tahy_):
    """Provede tahy zadané jako ((x, y), (x, y)); každý musí být povolený."""
    for odkud, kam in tahy_:
        assert gm.proved_tah(odkud, kam), f"Tah {odkud}->{kam} měl být povolený."


def vsechny_tahy(gm):
    barva = gm.hraci[gm.aktivni_hrac].barva_tym
    vysledek = []
    for x, y, f in gm.revizor_tahu._figurky():
        if f.barva_tym == barva:
            for kam in gm.revizor_tahu.generuj_bezpecne_tahy((x, y)):
                vysledek.append(((x, y), kam))
    return vysledek


def pocet_tahu_na_prazdne_desce(cls, x, y, barva=BILY):
    gm = GameManager()
    priprav(gm, [(cls, barva, x, y)])
    return len(tahy(gm, x, y))


# ======================================================================= 1. DESKA
class Deska(unittest.TestCase):
    def setUp(self):
        self.plocha = HerniPlocha()

    def test_na_zacatku_je_32_figurek(self):
        pocet = sum(1 for y in range(8) for x in range(8) if self.plocha.get_figurka(x, y))
        self.assertEqual(pocet, 32)

    def test_prvni_rada_je_spravne_seskladana(self):
        poradi = ["Věž", "Kůň", "Střelec", "Dáma", "Král", "Střelec", "Kůň", "Věž"]
        for x, nazev in enumerate(poradi):
            self.assertEqual(self.plocha.get_figurka(x, 0).nazev, nazev)
            self.assertEqual(self.plocha.get_figurka(x, 7).nazev, nazev)

    def test_pesaci_stoji_na_druhe_a_sedme_rade(self):
        for x in range(8):
            self.assertEqual(self.plocha.get_figurka(x, 1).nazev, "Pěšák")
            self.assertEqual(self.plocha.get_figurka(x, 6).nazev, "Pěšák")

    def test_barvy_tymu(self):
        for x in range(8):
            for y in (0, 1):
                self.assertEqual(self.plocha.get_figurka(x, y).barva_tym, BILY)
            for y in (6, 7):
                self.assertEqual(self.plocha.get_figurka(x, y).barva_tym, CERNY)

    def test_stred_desky_je_prazdny(self):
        for y in range(2, 6):
            for x in range(8):
                self.assertIsNone(self.plocha.get_figurka(x, y))

    def test_hranice_desky(self):
        self.assertTrue(self.plocha.je_v_mezich(0, 0))
        self.assertTrue(self.plocha.je_v_mezich(7, 7))
        for x, y in [(-1, 0), (0, -1), (8, 0), (0, 8), (8, 8)]:
            self.assertFalse(self.plocha.je_v_mezich(x, y))

    def test_pole_mimo_desku_je_prazdne(self):
        self.assertIsNone(self.plocha.get_figurka(9, 9))
        self.assertIsNone(self.plocha.get_figurka(-1, 3))

    def test_poloz_figurku_nastavi_pozici(self):
        f = Věž(barva_tym=BILY)
        self.plocha.poloz_figurku(f, 3, 4)
        self.assertIs(self.plocha.get_figurka(3, 4), f)
        self.assertEqual(f.pozice, (3, 4))

    def test_posun_figurku(self):
        f = self.plocha.get_figurka(4, 1)
        self.assertTrue(self.plocha.posun_figurku((4, 1), (4, 3)))
        self.assertIsNone(self.plocha.get_figurka(4, 1))
        self.assertIs(self.plocha.get_figurka(4, 3), f)
        self.assertEqual(f.pozice, (4, 3))

    def test_posun_prazdneho_pole_selze(self):
        self.assertFalse(self.plocha.posun_figurku((4, 4), (4, 5)))

    def test_pocatecni_pozice_figurek_odpovidaji_mrizce(self):
        for y in range(8):
            for x in range(8):
                f = self.plocha.get_figurka(x, y)
                if f:
                    self.assertEqual(f.pozice, (x, y))


# ============================================================ 2. POHYB FIGUREK
class PohybFigurek(unittest.TestCase):
    """Počty tahů na prázdné desce se porovnávají se známými hodnotami z šachové teorie."""

    def test_vez_ma_na_prazdne_desce_vzdy_14_tahu(self):
        for y in range(8):
            for x in range(8):
                with self.subTest(pole=(x, y)):
                    self.assertEqual(pocet_tahu_na_prazdne_desce(Věž, x, y), 14)

    def test_strelec_pocet_tahu_podle_uhlopricek(self):
        for y in range(8):
            for x in range(8):
                ocekavano = (8 - abs(x - y) - 1) + (8 - abs(x + y - 7) - 1)
                with self.subTest(pole=(x, y)):
                    self.assertEqual(pocet_tahu_na_prazdne_desce(Střelec, x, y), ocekavano)

    def test_dama_je_vez_plus_strelec(self):
        for y in range(8):
            for x in range(8):
                ocekavano = 14 + (8 - abs(x - y) - 1) + (8 - abs(x + y - 7) - 1)
                with self.subTest(pole=(x, y)):
                    self.assertEqual(pocet_tahu_na_prazdne_desce(Dáma, x, y), ocekavano)

    def test_kun_znama_pole(self):
        znama = {(0, 0): 2, (1, 0): 3, (2, 0): 4, (3, 0): 4, (1, 1): 4,
                 (2, 1): 6, (2, 2): 8, (3, 3): 8, (4, 4): 8, (7, 7): 2}
        for (x, y), ocekavano in znama.items():
            with self.subTest(pole=(x, y)):
                self.assertEqual(pocet_tahu_na_prazdne_desce(Kůň, x, y), ocekavano)

    def test_kral_na_krajich_a_ve_stredu(self):
        self.assertEqual(pocet_tahu_na_prazdne_desce(Král, 0, 0), 3)
        self.assertEqual(pocet_tahu_na_prazdne_desce(Král, 3, 0), 5)
        self.assertEqual(pocet_tahu_na_prazdne_desce(Král, 3, 3), 8)

    def test_soucty_tahu_na_celé_desce(self):
        """Známé součty přes všech 64 polí: kůň 336, střelec 560, věž 896, dáma 1456, král 420."""
        soucty = {Kůň: 336, Střelec: 560, Věž: 896, Dáma: 1456, Král: 420}
        for cls, ocekavano in soucty.items():
            soucet = sum(pocet_tahu_na_prazdne_desce(cls, x, y) for y in range(8) for x in range(8))
            with self.subTest(figurka=cls.__name__):
                self.assertEqual(soucet, ocekavano)

    def test_bily_pesak_z_vychozi_rady_ma_2_tahy(self):
        for x in range(8):
            gm = GameManager()
            priprav(gm, [(Pěšák, BILY, x, 1)])
            with self.subTest(x=x):
                self.assertEqual(sorted(tahy(gm, x, 1)), [(x, 2), (x, 3)])

    def test_pesak_mimo_vychozi_radu_ma_1_tah(self):
        for y in (2, 3, 4, 5, 6):
            gm = GameManager()
            priprav(gm, [(Pěšák, BILY, 3, y)])
            with self.subTest(y=y):
                self.assertEqual(tahy(gm, 3, y), [(3, y + 1)])

    def test_cerny_pesak_jde_dolu(self):
        gm = GameManager()
        priprav(gm, [(Pěšák, CERNY, 3, 6)])
        self.assertEqual(sorted(tahy(gm, 3, 6)), [(3, 4), (3, 5)])
        priprav(gm, [(Pěšák, CERNY, 3, 4)])
        self.assertEqual(tahy(gm, 3, 4), [(3, 3)])

    def test_figurka_na_prazdnem_poli_nema_tahy(self):
        gm = GameManager()
        priprav(gm, [])
        self.assertEqual(tahy(gm, 3, 3), [])


# ======================================================= 3. BLOKOVÁNÍ A BRANÍ
class BlokovaniABrani(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()

    def test_vez_se_zastavi_pred_vlastni_figurkou(self):
        priprav(self.gm, [(Věž, BILY, 0, 0), (Pěšák, BILY, 0, 3)])
        t = tahy(self.gm, 0, 0)
        self.assertIn((0, 2), t)
        self.assertNotIn((0, 3), t)
        self.assertNotIn((0, 4), t)

    def test_vez_vezme_soupere_a_nepokracuje(self):
        priprav(self.gm, [(Věž, BILY, 0, 0), (Pěšák, CERNY, 0, 3)])
        t = tahy(self.gm, 0, 0)
        self.assertIn((0, 3), t)
        self.assertNotIn((0, 4), t)

    def test_strelec_nepreskoci_figurku(self):
        priprav(self.gm, [(Střelec, BILY, 0, 0), (Pěšák, BILY, 2, 2)])
        t = tahy(self.gm, 0, 0)
        self.assertIn((1, 1), t)
        self.assertNotIn((2, 2), t)
        self.assertNotIn((3, 3), t)

    def test_dama_bere_ve_vsech_smerech(self):
        figurky = [(Dáma, BILY, 3, 3)] + [(Pěšák, CERNY, 3 + dx, 3 + dy)
                                           for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)]
        priprav(self.gm, figurky)
        self.assertEqual(len(tahy(self.gm, 3, 3)), 8)

    def test_kun_preskakuje(self):
        self.assertIn((2, 2), tahy(GameManager(), 1, 0))

    def test_kun_nemuze_na_vlastni_figurku(self):
        priprav(self.gm, [(Kůň, BILY, 1, 0), (Pěšák, BILY, 2, 2), (Pěšák, BILY, 0, 2)])
        self.assertEqual(tahy(self.gm, 1, 0), [(3, 1)])

    def test_kral_nemuze_na_vlastni_figurku(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Pěšák, BILY, 4, 1), (Pěšák, BILY, 3, 1)])
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((4, 1), t)
        self.assertNotIn((3, 1), t)

    def test_pesak_nemuze_brat_dopredu(self):
        priprav(self.gm, [(Pěšák, BILY, 4, 3), (Pěšák, CERNY, 4, 4)])
        self.assertEqual(tahy(self.gm, 4, 3), [])

    def test_pesak_nemuze_dvojkrok_pres_figurku(self):
        priprav(self.gm, [(Pěšák, BILY, 4, 1), (Pěšák, CERNY, 4, 2)])
        self.assertEqual(tahy(self.gm, 4, 1), [])
        priprav(self.gm, [(Pěšák, BILY, 4, 1), (Pěšák, CERNY, 4, 3)])
        self.assertEqual(tahy(self.gm, 4, 1), [(4, 2)])

    def test_pesak_bere_uhlopricne_jen_soupere(self):
        priprav(self.gm, [(Pěšák, BILY, 4, 3), (Pěšák, CERNY, 5, 4), (Pěšák, BILY, 3, 4)])
        self.assertEqual(sorted(tahy(self.gm, 4, 3)), [(4, 4), (5, 4)])

    def test_pesak_na_okraji_nebere_mimo_desku(self):
        priprav(self.gm, [(Pěšák, BILY, 0, 3), (Pěšák, CERNY, 1, 4)])
        self.assertEqual(sorted(tahy(self.gm, 0, 3)), [(0, 4), (1, 4)])

    def test_branim_se_sbira_figurka(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 4, 7), (Pěšák, BILY, 4, 3), (Pěšák, CERNY, 3, 4)])
        hraj(self.gm, ((4, 3), (3, 4)))
        self.assertEqual(len(self.gm.sebrane[BILY]), 1)
        self.assertEqual(self.gm.sebrane[CERNY], [])

    def test_na_zacatku_ma_kazdy_hrac_20_tahu(self):
        gm = GameManager()
        for barva in (BILY, CERNY):
            pocet = sum(len(tahy(gm, x, y)) for x, y, f in gm.revizor_tahu._figurky()
                        if f.barva_tym == barva)
            self.assertEqual(pocet, 20)

    def test_spatny_hrac_netahne(self):
        self.assertFalse(GameManager().proved_tah((4, 6), (4, 5)))

    def test_nelegalni_tah_je_odmitnut(self):
        self.assertFalse(GameManager().proved_tah((4, 1), (4, 4)))

    def test_tah_z_prazdneho_pole_je_odmitnut(self):
        self.assertFalse(GameManager().proved_tah((4, 4), (4, 5)))

    def test_hraci_se_stridaji(self):
        gm = GameManager()
        self.assertEqual(gm.aktivni_hrac, 0)
        hraj(gm, ((4, 1), (4, 3)))
        self.assertEqual(gm.aktivni_hrac, 1)
        hraj(gm, ((4, 6), (4, 4)))
        self.assertEqual(gm.aktivni_hrac, 0)

    def test_odmitnuty_tah_nemeni_hrace_ani_desku(self):
        gm = GameManager()
        gm.proved_tah((4, 1), (4, 5))
        self.assertEqual(gm.aktivni_hrac, 0)
        self.assertIsNotNone(gm.plocha.get_figurka(4, 1))


# ================================================= 4. ŠACH, PŘIŠPENDLENÍ, MAT, PAT
class SachMatPat(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()

    def test_sach_od_veze(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 0, 7), (Věž, CERNY, 4, 7)])
        self.assertTrue(self.gm.revizor_tahu.check_sach(BILY))
        self.assertFalse(self.gm.revizor_tahu.check_sach(CERNY))

    def test_sach_od_kone(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 0, 7), (Kůň, CERNY, 5, 2)])
        self.assertTrue(self.gm.revizor_tahu.check_sach(BILY))

    def test_sach_od_pesaka(self):
        priprav(self.gm, [(Král, BILY, 4, 3), (Král, CERNY, 0, 7), (Pěšák, CERNY, 5, 4)])
        self.assertTrue(self.gm.revizor_tahu.check_sach(BILY))

    def test_pesak_pred_pesakem_sach_nedava(self):
        priprav(self.gm, [(Král, BILY, 4, 3), (Král, CERNY, 0, 7), (Pěšák, CERNY, 4, 4)])
        self.assertFalse(self.gm.revizor_tahu.check_sach(BILY))

    def test_sach_je_zablokovany(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 0, 7), (Věž, CERNY, 4, 7), (Pěšák, BILY, 4, 3)])
        self.assertFalse(self.gm.revizor_tahu.check_sach(BILY))

    def test_kral_nemuze_do_sachu(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 7, 7), (Věž, CERNY, 3, 7)])
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((3, 0), t)
        self.assertNotIn((3, 1), t)
        self.assertIn((5, 0), t)

    def test_krale_nemohou_stat_vedle_sebe(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 4, 2)])
        t = tahy(self.gm, 4, 0)
        for pole in [(3, 1), (4, 1), (5, 1)]:
            self.assertNotIn(pole, t)

    def test_kral_nevezme_chranenou_figurku(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 7, 7), (Věž, CERNY, 4, 1), (Střelec, CERNY, 6, 3)])
        self.assertNotIn((4, 1), tahy(self.gm, 4, 0))

    def test_kral_vezme_nechranenou_figurku(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 7, 7), (Věž, CERNY, 4, 1)])
        self.assertIn((4, 1), tahy(self.gm, 4, 0))

    def test_pripnuta_figurka_se_nehybe(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 0, 7), (Věž, BILY, 4, 1), (Věž, CERNY, 4, 7)])
        t = tahy(self.gm, 4, 1)
        self.assertTrue(t)
        self.assertTrue(all(x == 4 for x, y in t))

    def test_pripnuty_kun_se_nehybe_vubec(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 0, 7), (Kůň, BILY, 4, 1), (Věž, CERNY, 4, 7)])
        self.assertEqual(tahy(self.gm, 4, 1), [])

    def test_musi_se_resit_sach_blokaci(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 0, 7), (Věž, CERNY, 4, 7), (Věž, BILY, 0, 3)])
        self.assertEqual(sorted(tahy(self.gm, 0, 3)), [(4, 3)])

    def test_musi_se_resit_sach_branim(self):
        priprav(self.gm, [(Král, BILY, 0, 0), (Král, CERNY, 7, 7), (Věž, CERNY, 0, 5), (Věž, BILY, 5, 5)])
        self.assertEqual(sorted(tahy(self.gm, 5, 5)), [(0, 5)])

    def test_fools_mate(self):
        gm = self.gm
        hraj(gm, ((5, 1), (5, 2)), ((4, 6), (4, 4)), ((6, 1), (6, 3)), ((3, 7), (7, 3)))
        zprava = gm.stav_hry()
        self.assertIn("Šach mat", zprava)
        self.assertIn("Černý", zprava)
        self.assertTrue(gm.konec)

    def test_scholars_mate(self):
        gm = self.gm
        hraj(gm, ((4, 1), (4, 3)), ((4, 6), (4, 4)), ((5, 0), (2, 3)), ((1, 7), (2, 5)),
             ((3, 0), (7, 4)), ((6, 7), (5, 5)), ((7, 4), (5, 6)))
        zprava = gm.stav_hry()
        self.assertIn("Šach mat", zprava)
        self.assertIn("Bílý", zprava)
        self.assertEqual(gm.chess_writer.game_transcript[-1], "Dh5xf7#")

    def test_mat_na_posledni_rade(self):
        priprav(self.gm, [(Král, CERNY, 7, 7), (Pěšák, CERNY, 6, 6), (Pěšák, CERNY, 7, 6),
                          (Věž, BILY, 0, 7), (Král, BILY, 4, 0)], na_tahu=1)
        self.assertTrue(self.gm.revizor_tahu.check_mat(CERNY))
        self.assertFalse(self.gm.revizor_tahu.check_pat(CERNY))

    def test_sach_neni_mat_kdyz_se_da_utect(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 0, 7), (Věž, CERNY, 4, 7)])
        self.assertTrue(self.gm.revizor_tahu.check_sach(BILY))
        self.assertFalse(self.gm.revizor_tahu.check_mat(BILY))

    def test_pat(self):
        priprav(self.gm, [(Král, CERNY, 7, 7), (Dáma, BILY, 5, 6), (Král, BILY, 6, 5)], na_tahu=1)
        self.assertTrue(self.gm.revizor_tahu.check_pat(CERNY))
        self.assertFalse(self.gm.revizor_tahu.check_mat(CERNY))
        self.assertIn("Pat", self.gm.stav_hry())

    def test_po_konci_hry_nejde_tahnout(self):
        gm = self.gm
        hraj(gm, ((5, 1), (5, 2)), ((4, 6), (4, 4)), ((6, 1), (6, 3)), ((3, 7), (7, 3)))
        gm.stav_hry()
        self.assertFalse(gm.proved_tah((0, 1), (0, 2)))

    def test_na_zacatku_hra_nekonci(self):
        self.assertIsNone(GameManager().stav_hry())


# =============================================== 5. ROŠÁDA, EN PASSANT, PROMĚNA
class Rosada(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()

    def zaklad(self, navic=()):
        priprav(self.gm, [(Král, BILY, 4, 0), (Věž, BILY, 0, 0), (Věž, BILY, 7, 0), (Král, CERNY, 4, 7)] + list(navic))

    def test_kratka_rosada(self):
        self.zaklad()
        self.assertIn((6, 0), tahy(self.gm, 4, 0))
        hraj(self.gm, ((4, 0), (6, 0)))
        self.assertEqual(self.gm.plocha.get_figurka(6, 0).nazev, "Král")
        self.assertEqual(self.gm.plocha.get_figurka(5, 0).nazev, "Věž")
        self.assertIsNone(self.gm.plocha.get_figurka(7, 0))

    def test_dlouha_rosada(self):
        self.zaklad()
        self.assertIn((2, 0), tahy(self.gm, 4, 0))
        hraj(self.gm, ((4, 0), (2, 0)))
        self.assertEqual(self.gm.plocha.get_figurka(2, 0).nazev, "Král")
        self.assertEqual(self.gm.plocha.get_figurka(3, 0).nazev, "Věž")
        self.assertIsNone(self.gm.plocha.get_figurka(0, 0))

    def test_cerna_rosada_oba_smery(self):
        priprav(self.gm, [(Král, CERNY, 4, 7), (Věž, CERNY, 0, 7), (Věž, CERNY, 7, 7), (Král, BILY, 4, 0)], na_tahu=1)
        t = tahy(self.gm, 4, 7)
        self.assertIn((6, 7), t)
        self.assertIn((2, 7), t)
        hraj(self.gm, ((4, 7), (2, 7)))
        self.assertEqual(self.gm.plocha.get_figurka(3, 7).nazev, "Věž")

    def test_nejde_kdyz_se_kral_hybal(self):
        self.zaklad()
        self.gm.plocha.get_figurka(4, 0).se_hybala = True
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((6, 0), t)
        self.assertNotIn((2, 0), t)

    def test_nejde_kdyz_se_vez_hybala(self):
        self.zaklad()
        self.gm.plocha.get_figurka(7, 0).se_hybala = True
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((6, 0), t)
        self.assertIn((2, 0), t)

    def test_nejde_pres_obsazene_pole(self):
        self.zaklad(navic=[(Kůň, BILY, 6, 0)])
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((6, 0), t)
        self.assertIn((2, 0), t)

    def test_dlouha_nejde_kdyz_stoji_figurka_na_b(self):
        self.zaklad(navic=[(Kůň, BILY, 1, 0)])
        self.assertNotIn((2, 0), tahy(self.gm, 4, 0))

    def test_nejde_pres_napadene_pole(self):
        self.zaklad(navic=[(Věž, CERNY, 5, 5)])
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((6, 0), t)
        self.assertIn((2, 0), t)

    def test_dlouha_jde_i_kdyz_je_napadene_pole_b(self):
        self.zaklad(navic=[(Věž, CERNY, 1, 5)])
        self.assertIn((2, 0), tahy(self.gm, 4, 0))

    def test_nejde_ze_sachu(self):
        self.zaklad(navic=[(Věž, CERNY, 4, 5)])
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((6, 0), t)
        self.assertNotIn((2, 0), t)

    def test_nejde_do_sachu(self):
        self.zaklad(navic=[(Věž, CERNY, 6, 5)])
        self.assertNotIn((6, 0), tahy(self.gm, 4, 0))

    def test_po_rosade_jsou_figurky_oznacene_jako_hybane(self):
        self.zaklad()
        hraj(self.gm, ((4, 0), (6, 0)))
        self.assertTrue(self.gm.plocha.get_figurka(6, 0).se_hybala)
        self.assertTrue(self.gm.plocha.get_figurka(5, 0).se_hybala)

    def test_po_navratu_krale_uz_rosada_nejde(self):
        self.zaklad()
        hraj(self.gm, ((4, 0), (5, 0)), ((4, 7), (4, 6)), ((5, 0), (4, 0)), ((4, 6), (4, 7)))
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((6, 0), t)
        self.assertNotIn((2, 0), t)

    def test_zapis_rosady(self):
        self.zaklad()
        hraj(self.gm, ((4, 0), (6, 0)))
        self.assertEqual(self.gm.chess_writer.game_transcript[-1], "O-O")
        self.zaklad()
        hraj(self.gm, ((4, 0), (2, 0)))
        self.assertEqual(self.gm.chess_writer.game_transcript[-1], "O-O-O")


class BraniMimochodem(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 4, 7), (Pěšák, BILY, 4, 4), (Pěšák, CERNY, 3, 6)], na_tahu=1)

    def test_en_passant_funguje(self):
        gm = self.gm
        hraj(gm, ((3, 6), (3, 4)))
        self.assertIn((3, 5), tahy(gm, 4, 4))
        hraj(gm, ((4, 4), (3, 5)))
        self.assertIsNone(gm.plocha.get_figurka(3, 4))
        self.assertEqual(gm.plocha.get_figurka(3, 5).nazev, "Pěšák")
        self.assertEqual(len(gm.sebrane[BILY]), 1)

    def test_en_passant_vyprsi(self):
        gm = self.gm
        hraj(gm, ((3, 6), (3, 4)), ((4, 0), (5, 0)), ((4, 7), (5, 7)))
        self.assertNotIn((3, 5), tahy(gm, 4, 4))

    def test_en_passant_nejde_po_dvou_jednotlivych_krocich(self):
        gm = self.gm
        hraj(gm, ((3, 6), (3, 5)), ((4, 0), (5, 0)), ((3, 5), (3, 4)))
        self.assertNotIn((3, 5), tahy(gm, 4, 4))

    def test_en_passant_cerny_bere_bileho(self):
        gm = GameManager()
        priprav(gm, [(Král, BILY, 4, 0), (Král, CERNY, 4, 7), (Pěšák, CERNY, 4, 3), (Pěšák, BILY, 3, 1)], na_tahu=0)
        hraj(gm, ((3, 1), (3, 3)))
        self.assertIn((3, 2), tahy(gm, 4, 3))
        hraj(gm, ((4, 3), (3, 2)))
        self.assertIsNone(gm.plocha.get_figurka(3, 3))

    def test_en_passant_nesmi_odkryt_vlastniho_krale(self):
        """Král a věž na jedné řadě s oběma pěšáky: braní by odkrylo šach, takže nesmí jít."""
        gm = GameManager()
        priprav(gm, [(Král, BILY, 0, 4), (Pěšák, BILY, 4, 4), (Pěšák, CERNY, 3, 6),
                     (Věž, CERNY, 7, 4), (Král, CERNY, 7, 7)], na_tahu=1)
        hraj(gm, ((3, 6), (3, 4)))
        self.assertNotIn((3, 5), tahy(gm, 4, 4))


class Promena(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()

    def test_vychozi_je_dama(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 7, 4), (Pěšák, BILY, 0, 6)])
        hraj(self.gm, ((0, 6), (0, 7)))
        self.assertEqual(self.gm.plocha.get_figurka(0, 7).nazev, "Dáma")

    def test_promena_na_kazdou_figurku(self):
        for nazev in ("Dáma", "Věž", "Střelec", "Kůň"):
            gm = GameManager()
            priprav(gm, [(Král, BILY, 4, 0), (Král, CERNY, 7, 4), (Pěšák, BILY, 0, 6)])
            gm.proved_tah((0, 6), (0, 7), nazev)
            with self.subTest(figurka=nazev):
                self.assertEqual(gm.plocha.get_figurka(0, 7).nazev, nazev)
                self.assertEqual(gm.plocha.get_figurka(0, 7).barva_tym, BILY)

    def test_promena_cerneho(self):
        priprav(self.gm, [(Král, BILY, 7, 4), (Král, CERNY, 4, 7), (Pěšák, CERNY, 0, 1)], na_tahu=1)
        self.gm.proved_tah((0, 1), (0, 0), "Kůň")
        self.assertEqual(self.gm.plocha.get_figurka(0, 0).nazev, "Kůň")
        self.assertEqual(self.gm.plocha.get_figurka(0, 0).barva_tym, CERNY)

    def test_promena_s_braním(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 4, 3), (Pěšák, BILY, 0, 6), (Věž, CERNY, 1, 7)])
        hraj(self.gm, ((0, 6), (1, 7)))
        self.assertEqual(self.gm.plocha.get_figurka(1, 7).nazev, "Dáma")
        self.assertEqual(len(self.gm.sebrane[BILY]), 1)

    def test_neplatny_nazev_promeny_da_damu(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 7, 4), (Pěšák, BILY, 0, 6)])
        self.gm.proved_tah((0, 6), (0, 7), "Nesmysl")
        self.assertEqual(self.gm.plocha.get_figurka(0, 7).nazev, "Dáma")

    def test_zapis_promeny(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 7, 4), (Pěšák, BILY, 0, 6)])
        self.gm.proved_tah((0, 6), (0, 7), "Věž")
        self.assertEqual(self.gm.chess_writer.game_transcript[-1], "a7-a8=V")

    def test_pesak_pred_promenou_ma_jeden_tah(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 7, 4), (Pěšák, BILY, 0, 6)])
        self.assertEqual(tahy(self.gm, 0, 6), [(0, 7)])


# ================================================================== 6. REMÍZY
class Remizy(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()

    def test_kral_proti_kralovi(self):
        priprav(self.gm, [(Král, BILY, 0, 0), (Král, CERNY, 7, 7)])
        self.assertTrue(self.gm._nedostatek_materialu())

    def test_kral_a_strelec_proti_kralovi(self):
        priprav(self.gm, [(Král, BILY, 0, 0), (Král, CERNY, 7, 7), (Střelec, BILY, 2, 0)])
        self.assertTrue(self.gm._nedostatek_materialu())

    def test_kral_a_kun_proti_kralovi(self):
        priprav(self.gm, [(Král, BILY, 0, 0), (Král, CERNY, 7, 7), (Kůň, BILY, 2, 0)])
        self.assertTrue(self.gm._nedostatek_materialu())

    def test_strelci_na_stejne_barve_poli(self):
        priprav(self.gm, [(Král, BILY, 0, 0), (Král, CERNY, 7, 7), (Střelec, BILY, 2, 0), (Střelec, CERNY, 4, 0)])
        self.assertTrue(self.gm._nedostatek_materialu())

    def test_strelci_na_ruznych_barvach_poli_nejsou_remiza(self):
        priprav(self.gm, [(Král, BILY, 0, 0), (Král, CERNY, 7, 7), (Střelec, BILY, 2, 0), (Střelec, CERNY, 3, 0)])
        self.assertFalse(self.gm._nedostatek_materialu())

    def test_vez_pesak_dama_staci_na_mat(self):
        for cls in (Věž, Pěšák, Dáma):
            priprav(self.gm, [(Král, BILY, 0, 0), (Král, CERNY, 7, 7), (cls, BILY, 2, 2)])
            with self.subTest(figurka=cls.__name__):
                self.assertFalse(self.gm._nedostatek_materialu())

    def test_dva_kone_nejsou_automaticka_remiza(self):
        priprav(self.gm, [(Král, BILY, 0, 0), (Král, CERNY, 7, 7), (Kůň, BILY, 2, 2), (Kůň, BILY, 3, 3)])
        self.assertFalse(self.gm._nedostatek_materialu())

    def test_stav_hry_hlasi_nedostatek_materialu(self):
        priprav(self.gm, [(Král, BILY, 0, 0), (Král, CERNY, 7, 7)])
        self.assertIn("materiálu", self.gm.stav_hry())

    def test_padesat_tahu(self):
        self.gm.pulty_bez_zmeny = 100
        self.assertIn("50", self.gm.stav_hry())

    def test_padesat_tahu_jeste_ne(self):
        self.gm.pulty_bez_zmeny = 99
        self.assertIsNone(self.gm.stav_hry())

    def test_pocitadlo_se_nuluje_tahem_pesce(self):
        gm = self.gm
        hraj(gm, ((1, 0), (2, 2)))
        self.assertEqual(gm.pulty_bez_zmeny, 1)
        hraj(gm, ((4, 6), (4, 4)))
        self.assertEqual(gm.pulty_bez_zmeny, 0)

    def test_pocitadlo_se_nuluje_branim(self):
        gm = self.gm
        priprav(gm, [(Král, BILY, 4, 0), (Král, CERNY, 4, 7), (Věž, BILY, 0, 0), (Pěšák, CERNY, 0, 5)])
        gm.pulty_bez_zmeny = 30
        hraj(gm, ((0, 0), (0, 5)))
        self.assertEqual(gm.pulty_bez_zmeny, 0)

    def test_troji_opakovani(self):
        gm = self.gm
        cyklus = [((1, 0), (2, 2)), ((1, 7), (2, 5)), ((2, 2), (1, 0)), ((2, 5), (1, 7))]
        hraj(gm, *cyklus)
        self.assertIsNone(gm.stav_hry())
        hraj(gm, *cyklus)
        self.assertIn("opakování", gm.stav_hry())

    def test_pozice_s_jinym_pravem_na_rosadu_neni_stejna(self):
        gm = self.gm
        priprav(gm, [(Král, BILY, 4, 0), (Věž, BILY, 7, 0), (Král, CERNY, 4, 7)])
        klic1 = gm._klic_pozice
        gm.plocha.get_figurka(7, 0).se_hybala = True
        self.assertNotEqual(klic1, gm._klic_pozice)


# ==================================================================== 7. HODINY
class Hodiny(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()

    def test_na_zacatku_ma_kazdy_10_minut(self):
        self.assertEqual(self.gm.zbyva, {1: 600.0, -1: 600.0})

    def test_cas_ubyva_jen_hraci_na_tahu(self):
        gm = self.gm
        gm.posledni_tik = time.monotonic() - 5
        gm.aktualizuj_cas()
        self.assertAlmostEqual(gm.zbyva[BILY], 595, delta=0.5)
        self.assertEqual(gm.zbyva[CERNY], 600.0)

    def test_po_tahu_bezi_cas_druhemu(self):
        gm = self.gm
        hraj(gm, ((4, 1), (4, 3)))
        gm.posledni_tik = time.monotonic() - 10
        gm.aktualizuj_cas()
        self.assertAlmostEqual(gm.zbyva[CERNY], 590, delta=0.5)
        self.assertAlmostEqual(gm.zbyva[BILY], 600, delta=0.5)

    def test_vyprseni_casu(self):
        gm = self.gm
        gm.zbyva[BILY] = 3.0
        gm.posledni_tik = time.monotonic() - 10
        zprava = gm.aktualizuj_cas()
        self.assertIn("Čas vypršel", zprava)
        self.assertIn("Černý", zprava)
        self.assertTrue(gm.konec)
        self.assertEqual(gm.zbyva[BILY], 0.0)

    def test_cas_nikdy_neni_zaporny(self):
        gm = self.gm
        gm.posledni_tik = time.monotonic() - 100000
        gm.aktualizuj_cas()
        self.assertGreaterEqual(gm.zbyva[BILY], 0.0)

    def test_po_vyprseni_nejde_tahnout(self):
        gm = self.gm
        gm.zbyva[BILY] = 1.0
        gm.posledni_tik = time.monotonic() - 10
        self.assertFalse(gm.proved_tah((4, 1), (4, 3)))

    def test_po_konci_hry_cas_dal_neubyva(self):
        gm = self.gm
        gm.konec = True
        gm.posledni_tik = time.monotonic() - 10
        gm.aktualizuj_cas()
        self.assertEqual(gm.zbyva[BILY], 600.0)


# =========================================================== 8. ZÁPIS A LOG
class ZapisATah(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()

    def test_zakladni_zapis(self):
        hraj(self.gm, ((4, 1), (4, 3)), ((4, 6), (4, 4)), ((6, 0), (5, 2)))
        self.assertEqual(self.gm.chess_writer.game_transcript, ["e2-e4", "e7-e5", "Jg1-f3"])

    def test_zapis_branim(self):
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 4, 7), (Pěšák, BILY, 4, 3), (Pěšák, CERNY, 3, 4)])
        hraj(self.gm, ((4, 3), (3, 4)))
        self.assertEqual(self.gm.chess_writer.game_transcript[-1], "e4xd5")

    def test_zapis_sachu(self):
        priprav(self.gm, [(Král, BILY, 0, 0), (Král, CERNY, 4, 7), (Věž, BILY, 0, 3)])
        hraj(self.gm, ((0, 3), (4, 3)))
        self.assertEqual(self.gm.chess_writer.game_transcript[-1], "Va4-e4+")

    def test_zapis_matu(self):
        hraj(self.gm, ((5, 1), (5, 2)), ((4, 6), (4, 4)), ((6, 1), (6, 3)), ((3, 7), (7, 3)))
        self.assertEqual(self.gm.chess_writer.game_transcript[-1], "Dd8-h4#")

    def test_pgn_export(self):
        hraj(self.gm, ((4, 1), (4, 3)), ((4, 6), (4, 4)), ((6, 0), (5, 2)))
        pgn = self.gm.chess_writer.exportuj_pgn({"Event": "Test"})
        self.assertIn('[Event "Test"]', pgn)
        self.assertIn("1. e2-e4 e7-e5", pgn)
        self.assertIn("2. Jg1-f3", pgn)

    def test_souradnice_na_notaci(self):
        self.assertEqual(GameLogger.souradnice_na_notaci((0, 0)), "a1")
        self.assertEqual(GameLogger.souradnice_na_notaci((4, 1)), "e2")
        self.assertEqual(GameLogger.souradnice_na_notaci((7, 7)), "h8")

    def test_tah_tridu_Tah(self):
        from model.tah import Tah
        self.assertEqual(str(Tah("e2", "e4", "Pěšák")), "Pěšák e2->e4")

    def test_log_zapisuje_tahy_a_konec(self):
        puvodni = GameLogger.zapis_povolen
        GameLogger.zapis_povolen = True
        try:
            with tempfile.TemporaryDirectory() as slozka:
                cesta = os.path.join(slozka, "test.log")
                log = GameLogger(cesta)
                self.assertFalse(os.path.exists(cesta), "Bez tahu se soubor nemá vytvářet.")
                log.zapis_tah(1, BILY, "e2-e4")
                log.zapis_tah(1, CERNY, "e7-e5")
                log.konec_hry("Pat – remíza.")
                with open(cesta, encoding="utf-8") as f:
                    obsah = f.read()
                self.assertEqual(obsah.count("NOVÁ HRA ZAHÁJENA"), 1)
                self.assertIn("1. Bílý: e2-e4", obsah)
                self.assertIn("1. Černý: e7-e5", obsah)
                self.assertIn("=== Pat – remíza. ===", obsah)
        finally:
            GameLogger.zapis_povolen = puvodni

    def test_dve_hry_v_jednom_logu_jsou_oddelene(self):
        puvodni = GameLogger.zapis_povolen
        GameLogger.zapis_povolen = True
        try:
            with tempfile.TemporaryDirectory() as slozka:
                cesta = os.path.join(slozka, "test.log")
                GameLogger(cesta).zapis_tah(1, BILY, "e2-e4")
                GameLogger(cesta).zapis_tah(1, BILY, "d2-d4")
                with open(cesta, encoding="utf-8") as f:
                    obsah = f.read()
                self.assertEqual(obsah.count("NOVÁ HRA ZAHÁJENA"), 2)
        finally:
            GameLogger.zapis_povolen = puvodni

    def test_vypnuty_log_nic_nezapisuje(self):
        with tempfile.TemporaryDirectory() as slozka:
            cesta = os.path.join(slozka, "test.log")
            GameLogger(cesta).zapis_tah(1, BILY, "e2-e4")
            self.assertFalse(os.path.exists(cesta))


# ============================================================ 9. QUESTY A BODY
class Questy(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()
        self.qm = self.gm.quest_manager

    def test_kazdy_hrac_ma_sve_questy(self):
        for b in (BILY, CERNY):
            self.assertEqual(len(self.qm.hra_questy[b]), 3)
            self.assertEqual(len(self.qm.zobrazene_celkove(b)), 3)

    def test_herni_questy_hrace_se_neopakuji(self):
        for b in (BILY, CERNY):
            ids = [q.id_quest for q in self.qm.hra_questy[b]]
            self.assertEqual(len(ids), len(set(ids)))

    def test_quest_splni_jen_ten_kdo_ho_udelal(self):
        self.qm.hra_questy = {
            BILY: [Quest(99, "Seber pěšáka", udalost="sebrana", figurka="Pěšák")],
            CERNY: [Quest(98, "Seber pěšáka", udalost="sebrana", figurka="Pěšák")],
        }
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 4, 7), (Pěšák, BILY, 4, 3), (Pěšák, CERNY, 3, 4)])
        hraj(self.gm, ((4, 3), (3, 4)))
        self.assertTrue(self.qm.hra_questy[BILY][0].splneno)
        self.assertEqual(self.qm.hra_questy[BILY][0].splnil, BILY)
        self.assertFalse(self.qm.hra_questy[CERNY][0].splneno)

    def test_postup_se_pocita_zvlast(self):
        self.qm.hra_questy = {
            BILY: [Quest(99, "Odehraj 2 tahy", udalost="tah", cil=2)],
            CERNY: [Quest(98, "Odehraj 2 tahy", udalost="tah", cil=2)],
        }
        hraj(self.gm, ((4, 1), (4, 3)), ((4, 6), (4, 4)))
        self.assertEqual(self.qm.hra_questy[BILY][0].postup, 1)
        self.assertEqual(self.qm.hra_questy[CERNY][0].postup, 1)
        hraj(self.gm, ((3, 1), (3, 3)))
        self.assertTrue(self.qm.hra_questy[BILY][0].splneno)
        self.assertFalse(self.qm.hra_questy[CERNY][0].splneno)

    def test_jina_figurka_se_nezapocita(self):
        self.qm.hra_questy = {BILY: [Quest(99, "Seber koně", udalost="sebrana", figurka="Kůň")], CERNY: []}
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 4, 7), (Pěšák, BILY, 4, 3), (Pěšák, CERNY, 3, 4)])
        hraj(self.gm, ((4, 3), (3, 4)))
        self.assertFalse(self.qm.hra_questy[BILY][0].splneno)

    def test_quest_rosady(self):
        self.qm.hra_questy = {BILY: [Quest(99, "Rošáda", udalost="rosada")], CERNY: []}
        priprav(self.gm, [(Král, BILY, 4, 0), (Věž, BILY, 7, 0), (Král, CERNY, 4, 7)])
        hraj(self.gm, ((4, 0), (6, 0)))
        self.assertTrue(self.qm.hra_questy[BILY][0].splneno)

    def test_quest_sachu(self):
        self.qm.hra_questy = {BILY: [Quest(99, "Šach", udalost="sach")], CERNY: []}
        priprav(self.gm, [(Král, BILY, 0, 0), (Král, CERNY, 4, 7), (Věž, BILY, 0, 3)])
        hraj(self.gm, ((0, 3), (4, 3)))
        self.assertTrue(self.qm.hra_questy[BILY][0].splneno)

    def test_quest_promeny(self):
        self.qm.hra_questy = {BILY: [Quest(99, "Proměna", udalost="promena")], CERNY: []}
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 7, 4), (Pěšák, BILY, 0, 6)])
        hraj(self.gm, ((0, 6), (0, 7)))
        self.assertTrue(self.qm.hra_questy[BILY][0].splneno)

    def test_quest_braní_mimochodem(self):
        self.qm.hra_questy = {BILY: [Quest(99, "Mimochodem", udalost="mimochodem")], CERNY: []}
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 4, 7), (Pěšák, BILY, 4, 4), (Pěšák, CERNY, 3, 6)], na_tahu=1)
        hraj(self.gm, ((3, 6), (3, 4)), ((4, 4), (3, 5)))
        self.assertTrue(self.qm.hra_questy[BILY][0].splneno)

    def test_body_za_quest(self):
        self.qm.hra_questy = {BILY: [Quest(99, "Pěšák", odmena=70, udalost="sebrana", figurka="Pěšák")], CERNY: []}
        pred = self.qm.body_celkem[BILY]
        priprav(self.gm, [(Král, BILY, 4, 0), (Král, CERNY, 4, 7), (Pěšák, BILY, 4, 3), (Pěšák, CERNY, 3, 4)])
        hraj(self.gm, ((4, 3), (3, 4)))
        self.assertEqual(self.qm.body_hra[BILY], 70)
        self.assertEqual(self.qm.body_hra[CERNY], 0)
        self.assertEqual(self.qm.body_celkem[BILY] - pred, 70)

    def test_quest_se_nesplni_dvakrat(self):
        self.qm.hra_questy = {BILY: [Quest(99, "Tah", odmena=10, udalost="tah")], CERNY: []}
        hraj(self.gm, ((4, 1), (4, 3)), ((4, 6), (4, 4)), ((3, 1), (3, 3)))
        self.assertEqual(self.qm.body_hra[BILY], 10)

    def test_konec_hry_se_pocita_obema(self):
        self.gm.ukonci_hru("Pat – remíza.")
        for b in (BILY, CERNY):
            q = next(q for q in self.qm.celkove_questy[b] if q.udalost == "konec")
            self.assertEqual(q.postup, 1)

    def test_mat_se_pocita_jen_viteznemu(self):
        self.gm.ukonci_hru("Šach mat! Vyhrál Bílý.")
        q_bily = next(q for q in self.qm.celkove_questy[BILY] if q.udalost == "mat")
        q_cerny = next(q for q in self.qm.celkove_questy[CERNY] if q.udalost == "mat")
        self.assertEqual(q_bily.postup, 1)
        self.assertEqual(q_cerny.postup, 0)

    def test_nova_hra_vynuluje_body_hry(self):
        self.qm.body_hra[BILY] = 120
        self.qm.nova_hra()
        self.assertEqual(self.qm.body_hra, {1: 0, -1: 0})

    def test_nova_hra_losuje_nove_questy(self):
        self.qm.nova_hra()
        for b in (BILY, CERNY):
            self.assertEqual(len(self.qm.hra_questy[b]), 3)
            self.assertTrue(all(not q.splneno for q in self.qm.hra_questy[b]))

    def test_zobrazene_celkove_ukazuji_dokoncene_a_dopln_dalsi(self):
        q = self.qm.celkove_questy[BILY][0]
        q.cil = 1
        self.qm.udalost(q.udalost, BILY, figurka=q.figurka)
        zobrazene = self.qm.zobrazene_celkove(BILY)
        self.assertIn(q, zobrazene)
        self.assertEqual(len(zobrazene), 4)   # 1 právě splněný + 3 nové

    def test_vsechny_questy_maji_unikatni_id(self):
        from model.questmanager import HERNI_POOL, CELKOVE_POOL
        ids = [d[0] for d in HERNI_POOL + CELKOVE_POOL]
        self.assertEqual(len(ids), len(set(ids)))

    def test_ulozeni_a_nacteni_celkovych_questu(self):
        puvodni = QuestManager.ukladat
        QuestManager.ukladat = True
        try:
            with tempfile.TemporaryDirectory() as slozka:
                qm = QuestManager()
                qm.soubor = os.path.join(slozka, "q.json")
                qm.body_celkem[BILY] = 321
                qm.celkove_questy[BILY][0].postup = 2
                qm._uloz()
                nove = QuestManager()
                nove.soubor = qm.soubor
                nove.body_celkem = {1: 0, -1: 0}
                for q in nove.celkove_questy[BILY]:
                    q.postup = 0
                nove._nacti()
                self.assertEqual(nove.body_celkem[BILY], 321)
                self.assertEqual(nove.celkove_questy[BILY][0].postup, 2)
        finally:
            QuestManager.ukladat = puvodni


# ================================================================ 10. OBCHOD
class ObchodTesty(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()
        self.gm.obchod.vlastni = {1: [], -1: []}
        self.gm.obchod.tema = {1: None, -1: None}
        self.qm = self.gm.quest_manager

    def test_katalog_ma_vsechny_kategorie(self):
        for kategorie in KATEGORIE:
            pocet = len(Obchod.polozky(kategorie))
            self.assertTrue(3 <= pocet <= 6, f"{kategorie}: {pocet} věcí")

    def test_id_veci_jsou_unikatni(self):
        ids = [p.id for p in POLOZKY]
        self.assertEqual(len(ids), len(set(ids)))

    def test_ceny_jsou_kladne(self):
        self.assertTrue(all(p.cena > 0 for p in POLOZKY))

    def test_nakup_tematu(self):
        self.qm.body_celkem[BILY] = 500
        ok, _ = self.gm.obchod.akce(BILY, "tema_modra")
        self.assertTrue(ok)
        self.assertEqual(self.qm.body_celkem[BILY], 350)
        self.assertEqual(self.gm.obchod.tema[BILY], "tema_modra")
        self.assertIsNotNone(self.gm.obchod.barvy_tematu(BILY))
        self.assertIsNone(self.gm.obchod.barvy_tematu(CERNY))

    def test_malo_bodu(self):
        self.qm.body_celkem[BILY] = 10
        ok, zprava = self.gm.obchod.akce(BILY, "tema_modra")
        self.assertFalse(ok)
        self.assertIn("Chybí", zprava)
        self.assertEqual(self.qm.body_celkem[BILY], 10)
        self.assertIsNone(self.gm.obchod.tema[BILY])

    def test_presne_dost_bodu_staci(self):
        self.qm.body_celkem[BILY] = 150
        ok, _ = self.gm.obchod.akce(BILY, "tema_modra")
        self.assertTrue(ok)
        self.assertEqual(self.qm.body_celkem[BILY], 0)

    def test_prepnuti_tematu_je_zdarma(self):
        self.qm.body_celkem[BILY] = 500
        self.gm.obchod.akce(BILY, "tema_modra")
        self.gm.obchod.akce(BILY, "tema_modra")
        self.assertIsNone(self.gm.obchod.tema[BILY])
        self.gm.obchod.akce(BILY, "tema_modra")
        self.assertEqual(self.gm.obchod.tema[BILY], "tema_modra")
        self.assertEqual(self.qm.body_celkem[BILY], 350)

    def test_prepnuti_mezi_dvema_tematy(self):
        self.qm.body_celkem[BILY] = 1000
        self.gm.obchod.akce(BILY, "tema_modra")
        self.gm.obchod.akce(BILY, "tema_zelena")
        self.assertEqual(self.gm.obchod.tema[BILY], "tema_zelena")
        self.gm.obchod.akce(BILY, "tema_modra")
        self.assertEqual(self.gm.obchod.tema[BILY], "tema_modra")
        self.assertEqual(self.qm.body_celkem[BILY], 700)

    def test_hrac_nema_tema_druheho_hrace(self):
        self.qm.body_celkem[BILY] = 500
        self.gm.obchod.akce(BILY, "tema_modra")
        self.assertEqual(self.gm.obchod.vlastni[CERNY], [])

    def test_plus_cas(self):
        self.qm.body_celkem[BILY] = 200
        pred = self.gm.zbyva[BILY]
        ok, _ = self.gm.obchod.akce(BILY, "plus_cas")
        self.assertTrue(ok)
        self.assertEqual(self.gm.zbyva[BILY], pred + 60)
        self.assertEqual(self.qm.body_celkem[BILY], 100)

    def test_plus_cas_jde_koupit_opakovane(self):
        self.qm.body_celkem[BILY] = 300
        self.gm.obchod.akce(BILY, "plus_cas")
        self.gm.obchod.akce(BILY, "plus_cas")
        self.assertEqual(self.gm.zbyva[BILY], 720.0)
        self.assertEqual(self.qm.body_celkem[BILY], 100)

    def test_sabotaz(self):
        self.qm.body_celkem[BILY] = 200
        pred = self.gm.zbyva[CERNY]
        ok, _ = self.gm.obchod.akce(BILY, "sabotaz")
        self.assertTrue(ok)
        self.assertEqual(self.gm.zbyva[CERNY], pred - 30)
        self.assertEqual(self.gm.zbyva[BILY], 600.0)

    def test_sabotaz_nikdy_nezabije_soupere(self):
        self.qm.body_celkem[BILY] = 200
        self.gm.zbyva[CERNY] = 10.0
        self.gm.obchod.akce(BILY, "sabotaz")
        self.assertGreaterEqual(self.gm.zbyva[CERNY], 1.0)

    def test_vymena_questu(self):
        self.qm.body_celkem[BILY] = 200
        ok, _ = self.gm.obchod.akce(BILY, "novy_quest")
        self.assertTrue(ok)
        self.assertEqual(len(self.qm.hra_questy[BILY]), 3)
        self.assertEqual(self.qm.body_celkem[BILY], 120)

    def test_vymena_questu_nahradi_jen_nesplneny(self):
        self.qm.body_celkem[BILY] = 200
        for q in self.qm.hra_questy[BILY][:2]:
            q.splneno = True
        splnene_id = [q.id_quest for q in self.qm.hra_questy[BILY][:2]]
        self.gm.obchod.akce(BILY, "novy_quest")
        self.assertEqual([q.id_quest for q in self.qm.hra_questy[BILY][:2]], splnene_id)

    def test_vymena_questu_selze_kdyz_jsou_vsechny_splnene(self):
        self.qm.body_celkem[BILY] = 200
        for q in self.qm.hra_questy[BILY]:
            q.splneno = True
        ok, _ = self.gm.obchod.akce(BILY, "novy_quest")
        self.assertFalse(ok)
        self.assertEqual(self.qm.body_celkem[BILY], 200, "Při neúspěchu se body nesmí odečíst.")

    def test_nehotova_vec_nejde_koupit(self):
        self.qm.body_celkem[BILY] = 1000
        for id_ in ("zmrazeni", "zed", "stit", "dvojity_tah", "efekt_tahu", "efekt_ztraty", "efekt_brani"):
            ok, _ = self.gm.obchod.akce(BILY, id_)
            with self.subTest(vec=id_):
                self.assertFalse(ok)
        self.assertEqual(self.qm.body_celkem[BILY], 1000)

    def test_neexistujici_vec(self):
        self.qm.body_celkem[BILY] = 1000
        ok, _ = self.gm.obchod.akce(BILY, "neexistuje")
        self.assertFalse(ok)

    def test_po_konci_hry_nejde_koupit_cas(self):
        self.qm.body_celkem[BILY] = 1000
        self.gm.konec = True
        ok, _ = self.gm.obchod.akce(BILY, "plus_cas")
        self.assertFalse(ok)
        self.assertEqual(self.qm.body_celkem[BILY], 1000)

    def test_tlacitka_podle_stavu(self):
        self.qm.body_celkem[BILY] = 500
        modra = Obchod.najdi("tema_modra")
        zmrazeni = Obchod.najdi("zmrazeni")
        self.assertEqual(self.gm.obchod.stav_tlacitka(BILY, modra), ("Koupit", "normal"))
        self.assertEqual(self.gm.obchod.stav_tlacitka(BILY, zmrazeni), ("Brzy", "disabled"))
        self.gm.obchod.akce(BILY, "tema_modra")
        self.assertEqual(self.gm.obchod.stav_tlacitka(BILY, modra), ("✔ Používáš", "normal"))
        self.gm.obchod.akce(BILY, "tema_modra")
        self.assertEqual(self.gm.obchod.stav_tlacitka(BILY, modra), ("Použít", "normal"))

    def test_ulozeni_a_nacteni_obchodu(self):
        puvodni = Obchod.ukladat
        Obchod.ukladat = True
        try:
            with tempfile.TemporaryDirectory() as slozka:
                self.qm.body_celkem[BILY] = 500
                self.gm.obchod.soubor = os.path.join(slozka, "o.json")
                self.gm.obchod.akce(BILY, "tema_zelena")
                nove = Obchod(self.qm, self.gm)
                nove.vlastni = {1: [], -1: []}
                nove.tema = {1: None, -1: None}
                nove.soubor = self.gm.obchod.soubor
                nove._nacti()
                self.assertEqual(nove.vlastni[BILY], ["tema_zelena"])
                self.assertEqual(nove.tema[BILY], "tema_zelena")
        finally:
            Obchod.ukladat = puvodni


# ======================================================= CELÉ HRY OD ZAČÁTKU DO KONCE
class CeleHry(unittest.TestCase):
    def test_zkracena_hra_do_matu_vcetne_questu_a_zapisu(self):
        gm = GameManager()
        hraj(gm, ((5, 1), (5, 2)), ((4, 6), (4, 4)), ((6, 1), (6, 3)), ((3, 7), (7, 3)))
        zprava = gm.stav_hry()
        gm.ukonci_hru(zprava)
        self.assertTrue(gm.konec)
        self.assertEqual(gm.chess_writer.game_transcript, ["f2-f3", "e7-e5", "g2-g4", "Dd8-h4#"])
        mat_cerny = next(q for q in gm.quest_manager.celkove_questy[CERNY] if q.udalost == "mat")
        self.assertEqual(mat_cerny.postup, 1)

    def test_italska_hra_sebrane_figurky(self):
        gm = GameManager()
        hraj(gm, ((4, 1), (4, 3)), ((4, 6), (4, 4)), ((6, 0), (5, 2)), ((1, 7), (2, 5)),
             ((5, 0), (2, 3)), ((6, 7), (5, 5)), ((5, 2), (4, 4)), ((5, 5), (4, 3)))
        self.assertEqual([f.nazev for f in gm.sebrane[BILY]], ["Pěšák"])
        self.assertEqual([f.nazev for f in gm.sebrane[CERNY]], ["Pěšák"])
        self.assertIsNone(gm.stav_hry())

    def test_nova_hra_je_nezavisla_na_predchozi(self):
        a = GameManager()
        hraj(a, ((4, 1), (4, 3)))
        b = GameManager()
        self.assertIsNone(b.plocha.get_figurka(4, 3))
        self.assertEqual(b.chess_writer.game_transcript, [])
        self.assertEqual(b.aktivni_hrac, 0)


# ============================================ 11. 100 SIMULOVANÝCH NÁHODNÝCH PARTIÍ
MAX_PULTAHU = 80          # kolik půltahů se v každé partii nejvýš odehraje
POCET_PARTII = 100


def zkontroluj_stav_hry(test, gm, pocet_pultahu):
    """Pravidla, která musí platit po KAŽDÉM tahu v jakékoli partii."""
    figurky = gm.revizor_tahu._figurky()

    # figurka si pamatuje, kde stojí
    for x, y, f in figurky:
        test.assertEqual(f.pozice, (x, y), f"{f} neodpovídá poli {(x, y)}")

    # po jednom králi každé barvy
    for barva in (BILY, CERNY):
        kralove = [f for _, _, f in figurky if f.nazev == "Král" and f.barva_tym == barva]
        test.assertEqual(len(kralove), 1, "Král zmizel nebo se zdvojil.")

    # nic se neztratí: figurky na desce + sebrané = 32
    sebrano = len(gm.sebrane[BILY]) + len(gm.sebrane[CERNY])
    test.assertEqual(len(figurky) + sebrano, 32, "Počet figurek nesedí.")

    # počet zapsaných tahů = počet odehraných půltahů
    test.assertEqual(len(gm.chess_writer.game_transcript), pocet_pultahu)

    # na tahu je ten, kdo má být
    test.assertEqual(gm.aktivni_hrac, pocet_pultahu % 2)

    # hráč, který právě táhl, nemá svého krále v šachu
    tahl = BILY if pocet_pultahu % 2 == 1 else CERNY
    test.assertFalse(gm.revizor_tahu.check_sach(tahl), "Hráč zůstal ve vlastním šachu.")

    # zápis posledního tahu odpovídá tomu, jestli je soupeř v šachu
    if pocet_pultahu:
        posledni = gm.chess_writer.game_transcript[-1]
        na_tahu = gm.hraci[gm.aktivni_hrac].barva_tym
        je_sach = gm.revizor_tahu.check_sach(na_tahu)
        test.assertEqual(posledni[-1] in "+#", je_sach, f"Zápis {posledni} nesedí na šach.")
        if posledni.endswith("#"):
            test.assertTrue(gm.revizor_tahu.check_mat(na_tahu))


def odehraj_nahodnou_partii(test, seed):
    rnd = random.Random(seed)
    gm = GameManager()
    pultahu = 0
    for _ in range(MAX_PULTAHU):
        mozne = vsechny_tahy(gm)
        if not mozne:
            # bez tahu musí být mat nebo pat a hra to musí ohlásit
            zprava = gm.stav_hry()
            test.assertIsNotNone(zprava, "Hráč nemá tah, ale hra to nehlásí.")
            test.assertTrue("mat" in zprava.lower() or "pat" in zprava.lower())
            return pultahu, zprava
        odkud, kam = rnd.choice(mozne)
        promena = rnd.choice(["Dáma", "Věž", "Střelec", "Kůň"])
        test.assertTrue(gm.proved_tah(odkud, kam, promena), f"Povolený tah {odkud}->{kam} byl odmítnut.")
        pultahu += 1
        zkontroluj_stav_hry(test, gm, pultahu)
        zprava = gm.stav_hry()
        if zprava:
            test.assertTrue(gm.konec)
            test.assertFalse(gm.proved_tah(*rnd.choice(mozne)), "Po konci hry nesmí jít táhnout.")
            return pultahu, zprava
    return pultahu, None


class NahodnePartie(unittest.TestCase):
    """Každá z 100 partií je samostatný test (test_partie_001 ... test_partie_100)."""


def _vytvor_test_partie(cislo):
    def test(self):
        odehrano, _ = odehraj_nahodnou_partii(self, seed=cislo)
        self.assertGreater(odehrano, 0)
    test.__name__ = f"test_partie_{cislo:03d}"
    return test


for _cislo in range(1, POCET_PARTII + 1):
    _t = _vytvor_test_partie(_cislo)
    setattr(NahodnePartie, _t.__name__, _t)


if __name__ == "__main__":
    unittest.main(verbosity=2)