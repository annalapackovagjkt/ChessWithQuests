import unittest
from model.manager import GameManager

from model.pesak import Pěšák
from model.vez import Věž
from model.kun import Kůň
from model.strelec import Střelec
from model.dama import Dáma
from model.kral import Král

from model.logger import GameLogger
GameLogger.zapis_povolen = False


def priprav(gm, figurky, na_tahu=0):
    gm.plocha.mrizka = [[None for _ in range(8)] for _ in range(8)]
    for cls, barva, x, y in figurky:
        gm.plocha.poloz_figurku(cls(barva_tym=barva), x, y)
    gm.aktivni_hrac = na_tahu
    gm.revizor_tahu.en_passant_cil = None
    gm.pozice_pocty = {}
    gm.pulty_bez_zmeny = 0
    gm.konec = False
    gm.sebrane = {1: [], -1: []}
    gm._zaznamenej_pozici()


def tahy(gm, x, y):
    return gm.revizor_tahu.generuj_bezpecne_tahy((x, y))


class ZakladniPravidla(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()

    def test_pocet_tahu_na_zacatku(self):
        for barva in (1, -1):
            pocet = sum(len(tahy(self.gm, x, y))
                        for x, y, f in self.gm.revizor_tahu._figurky()
                        if f.barva_tym == barva)
            self.assertEqual(pocet, 20, f"Na začátku má mít hráč {barva} 20 tahů, ale má {pocet}.")

    def test_spatny_hrac_nemuze_tahnout(self):
        self.assertFalse(self.gm.proved_tah((4, 6), (4, 5)), "Černý nesmí táhnout, když je na tahu bílý.")

    def test_nelegalni_tah_je_odmitnut(self):
        self.assertFalse(self.gm.proved_tah((4, 1), (4, 4)), "Pěšák nesmí o tři pole.")

    def test_stridani_hracu(self):
        self.assertTrue(self.gm.proved_tah((4, 1), (4, 3)))
        self.assertEqual(self.gm.aktivni_hrac, 1, "Po tahu bílého má být na tahu černý.")

    def test_pesak_diagonalne_jen_pri_branim(self):
        priprav(self.gm, [(Král, 1, 0, 0), (Král, -1, 7, 7),
                          (Pěšák, 1, 4, 1), (Pěšák, -1, 5, 2), (Pěšák, -1, 4, 2)])
        self.assertEqual(sorted(tahy(self.gm, 4, 1)), [(5, 2)],
                         "Zablokovaný pěšák smí jen brát úhlopříčně.")

    def test_kun_preskakuje(self):
        self.assertIn((2, 2), tahy(self.gm, 1, 0), "Kůň z b1 musí umět na c3 přes vlastní pěšáky.")

    def test_veze_je_na_zacatku_zablokovana(self):
        self.assertEqual(tahy(self.gm, 0, 0), [], "Věž na a1 se na začátku nemá kam hýbat.")

    def test_branim_se_sbira_figurka(self):
        priprav(self.gm, [(Král, 1, 4, 0), (Král, -1, 4, 7), (Pěšák, 1, 4, 3), (Pěšák, -1, 3, 4)])
        self.assertTrue(self.gm.proved_tah((4, 3), (3, 4)))
        self.assertEqual(len(self.gm.sebrane[1]), 1, "Bílý má mít sebranou jednu figurku.")
        self.assertEqual(self.gm.sebrane[-1], [], "Černý nemá mít sebráno nic.")


class SachAKral(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()

    def test_sach_je_rozpoznan(self):
        priprav(self.gm, [(Král, 1, 4, 0), (Král, -1, 0, 7), (Věž, -1, 4, 7)])
        self.assertTrue(self.gm.revizor_tahu.check_sach(1), "Věž na e8 dává šach králi na e1.")

    def test_sach_zablokovany(self):
        priprav(self.gm, [(Král, 1, 4, 0), (Král, -1, 0, 7), (Věž, -1, 4, 7), (Pěšák, 1, 4, 3)])
        self.assertFalse(self.gm.revizor_tahu.check_sach(1), "Pěšák zakrývá krále, šach není.")

    def test_kral_nemuze_do_sachu(self):
        priprav(self.gm, [(Král, 1, 4, 0), (Král, -1, 7, 7), (Věž, -1, 3, 7)])
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((3, 0), t, "Král nesmí na pole napadené věží.")
        self.assertNotIn((3, 1), t, "Král nesmí na pole napadené věží.")
        self.assertIn((5, 0), t)

    def test_pripnuta_figurka_se_nehybe(self):
        priprav(self.gm, [(Král, 1, 4, 0), (Král, -1, 0, 7), (Věž, 1, 4, 1), (Věž, -1, 4, 7)])
        t = tahy(self.gm, 4, 1)
        self.assertTrue(t, "Připnutá věž se může pohybovat po sloupci e.")
        self.assertTrue(all(x == 4 for x, y in t), "Připnutá věž nesmí opustit sloupec e.")

    def test_musi_se_resit_sach(self):
        priprav(self.gm, [(Král, 1, 4, 0), (Král, -1, 0, 7), (Věž, -1, 4, 7), (Věž, 1, 0, 3)])
        t = tahy(self.gm, 0, 3)
        self.assertEqual(sorted(t), [(4, 3)], "Věž smí jen zablokovat šach na e4.")


class KonecHry(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()

    def test_fools_mate(self):
        gm = self.gm
        for odkud, kam in [((5, 1), (5, 2)), ((4, 6), (4, 4)), ((6, 1), (6, 3)), ((3, 7), (7, 3))]:
            self.assertTrue(gm.proved_tah(odkud, kam), f"Tah {odkud}->{kam} měl být povolený.")
        zprava = gm.stav_hry()
        self.assertIsNotNone(zprava, "Po nejrychlejším matu hra musí skončit.")
        self.assertIn("Šach mat", zprava)
        self.assertIn("Černý", zprava)
        self.assertFalse(gm.proved_tah((0, 1), (0, 2)), "Po konci hry už nejde táhnout.")

    def test_mat_na_posledni_rade(self):
        priprav(self.gm, [(Král, -1, 7, 7), (Pěšák, -1, 6, 6), (Pěšák, -1, 7, 6),
                          (Věž, 1, 0, 7), (Král, 1, 4, 0)], na_tahu=1)
        self.assertTrue(self.gm.revizor_tahu.check_mat(-1))
        self.assertFalse(self.gm.revizor_tahu.check_pat(-1))

    def test_pat(self):
        priprav(self.gm, [(Král, -1, 7, 7), (Dáma, 1, 5, 6), (Král, 1, 6, 5)], na_tahu=1)
        self.assertTrue(self.gm.revizor_tahu.check_pat(-1), "Černý nemá tah a není v šachu = pat.")
        self.assertFalse(self.gm.revizor_tahu.check_mat(-1))
        self.assertIn("Pat", self.gm.stav_hry())

    def test_nedostatek_materialu(self):
        gm = self.gm
        priprav(gm, [(Král, 1, 0, 0), (Král, -1, 7, 7)])
        self.assertTrue(gm._nedostatek_materialu(), "Král proti králi je remíza.")
        priprav(gm, [(Král, 1, 0, 0), (Král, -1, 7, 7), (Střelec, 1, 2, 0)])
        self.assertTrue(gm._nedostatek_materialu(), "Král + střelec proti králi je remíza.")
        priprav(gm, [(Král, 1, 0, 0), (Král, -1, 7, 7), (Kůň, 1, 2, 0)])
        self.assertTrue(gm._nedostatek_materialu(), "Král + kůň proti králi je remíza.")
        priprav(gm, [(Král, 1, 0, 0), (Král, -1, 7, 7), (Střelec, 1, 2, 0), (Střelec, -1, 4, 0)])
        self.assertTrue(gm._nedostatek_materialu(), "Střelci na stejné barvě polí = remíza.")
        priprav(gm, [(Král, 1, 0, 0), (Král, -1, 7, 7), (Věž, 1, 2, 0)])
        self.assertFalse(gm._nedostatek_materialu(), "S věží se dá mat dát, není remíza.")
        priprav(gm, [(Král, 1, 0, 0), (Král, -1, 7, 7), (Pěšák, 1, 2, 2)])
        self.assertFalse(gm._nedostatek_materialu(), "S pěšákem se dá mat dát, není remíza.")

    def test_padesat_tahu(self):
        self.gm.pulty_bez_zmeny = 100
        self.assertIn("50", self.gm.stav_hry())

    def test_pocitadlo_50_tahu_se_nuluje_pesakem(self):
        gm = self.gm
        gm.proved_tah((1, 0), (2, 2))   # kůň
        self.assertEqual(gm.pulty_bez_zmeny, 1)
        gm.proved_tah((4, 6), (4, 4))   # pěšák
        self.assertEqual(gm.pulty_bez_zmeny, 0, "Tah pěšcem má nulovat počítadlo.")

    def test_troji_opakovani(self):
        gm = self.gm
        cyklus = [((1, 0), (2, 2)), ((1, 7), (2, 5)), ((2, 2), (1, 0)), ((2, 5), (1, 7))]
        for odkud, kam in cyklus:
            self.assertTrue(gm.proved_tah(odkud, kam))
        self.assertIsNone(gm.stav_hry(), "Po dvou opakováních ještě není remíza.")
        for odkud, kam in cyklus:
            self.assertTrue(gm.proved_tah(odkud, kam))
        zprava = gm.stav_hry()
        self.assertIsNotNone(zprava, "Pozice se opakovala potřetí, má být remíza.")
        self.assertIn("opakování", zprava)


class Rosada(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()

    def zaklad(self, navic=()):
        priprav(self.gm, [(Král, 1, 4, 0), (Věž, 1, 0, 0), (Věž, 1, 7, 0), (Král, -1, 4, 7)] + list(navic))

    def test_kratka_rosada(self):
        self.zaklad()
        self.assertIn((6, 0), tahy(self.gm, 4, 0))
        self.assertTrue(self.gm.proved_tah((4, 0), (6, 0)))
        self.assertEqual(self.gm.plocha.get_figurka(6, 0).nazev, "Král")
        self.assertEqual(self.gm.plocha.get_figurka(5, 0).nazev, "Věž", "Věž má skočit na f1.")
        self.assertIsNone(self.gm.plocha.get_figurka(7, 0), "Věž už nemá být na h1.")

    def test_dlouha_rosada(self):
        self.zaklad()
        self.assertIn((2, 0), tahy(self.gm, 4, 0))
        self.assertTrue(self.gm.proved_tah((4, 0), (2, 0)))
        self.assertEqual(self.gm.plocha.get_figurka(2, 0).nazev, "Král")
        self.assertEqual(self.gm.plocha.get_figurka(3, 0).nazev, "Věž", "Věž má skočit na d1.")
        self.assertIsNone(self.gm.plocha.get_figurka(0, 0), "Věž už nemá být na a1.")

    def test_rosada_nejde_kdyz_se_kral_hybal(self):
        self.zaklad()
        self.gm.plocha.get_figurka(4, 0).se_hybala = True
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((6, 0), t)
        self.assertNotIn((2, 0), t)

    def test_rosada_nejde_kdyz_se_vez_hybala(self):
        self.zaklad()
        self.gm.plocha.get_figurka(7, 0).se_hybala = True
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((6, 0), t, "Věž z h1 se hýbala, krátká rošáda nesmí.")
        self.assertIn((2, 0), t, "Druhá věž se nehýbala, dlouhá rošáda smí.")

    def test_rosada_nejde_pres_obsazene_pole(self):
        self.zaklad(navic=[(Kůň, 1, 6, 0)])
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((6, 0), t, "Mezi králem a věží stojí kůň.")
        self.assertIn((2, 0), t)

    def test_rosada_nejde_pres_napadene_pole(self):
        self.zaklad(navic=[(Věž, -1, 5, 5)])   # černá věž napadá f1
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((6, 0), t, "Král by prošel přes napadené pole f1.")
        self.assertIn((2, 0), t)

    def test_rosada_nejde_ze_sachu(self):
        self.zaklad(navic=[(Věž, -1, 4, 5)])
        t = tahy(self.gm, 4, 0)
        self.assertNotIn((6, 0), t)
        self.assertNotIn((2, 0), t)

    def test_cerna_rosada(self):
        priprav(self.gm, [(Král, -1, 4, 7), (Věž, -1, 7, 7), (Král, 1, 4, 0)], na_tahu=1)
        self.assertIn((6, 7), tahy(self.gm, 4, 7))
        self.assertTrue(self.gm.proved_tah((4, 7), (6, 7)))
        self.assertEqual(self.gm.plocha.get_figurka(5, 7).nazev, "Věž")


class BraniMimochodem(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()
        priprav(self.gm, [(Král, 1, 4, 0), (Král, -1, 4, 7), (Pěšák, 1, 4, 4), (Pěšák, -1, 3, 6)], na_tahu=1)

    def test_en_passant_funguje(self):
        gm = self.gm
        self.assertTrue(gm.proved_tah((3, 6), (3, 4)), "Černý pěšák jde o dvě pole vedle bílého.")
        self.assertIn((3, 5), tahy(gm, 4, 4), "Bílý pěšák má mít možnost braní mimochodem.")
        self.assertTrue(gm.proved_tah((4, 4), (3, 5)))
        self.assertIsNone(gm.plocha.get_figurka(3, 4), "Sebraný černý pěšák má zmizet.")
        self.assertEqual(gm.plocha.get_figurka(3, 5).nazev, "Pěšák")
        self.assertEqual(len(gm.sebrane[1]), 1, "Braný pěšák se má započítat mezi sebrané.")

    def test_en_passant_vyprsi(self):
        gm = self.gm
        gm.proved_tah((3, 6), (3, 4))
        gm.proved_tah((4, 0), (5, 0))    # bílý táhne jinak
        gm.proved_tah((4, 7), (5, 7))    # černý táhne
        self.assertNotIn((3, 5), tahy(gm, 4, 4), "Braní mimochodem platí jen hned následující tah.")


class Promena(unittest.TestCase):
    def setUp(self):
        self.gm = GameManager()

    def test_promena_na_vez(self):
        priprav(self.gm, [(Král, 1, 4, 0), (Král, -1, 7, 4), (Pěšák, 1, 0, 6)])
        self.assertTrue(self.gm.proved_tah((0, 6), (0, 7), "Věž"))
        self.assertEqual(self.gm.plocha.get_figurka(0, 7).nazev, "Věž")

    def test_promena_vychozi_dama(self):
        priprav(self.gm, [(Král, 1, 4, 0), (Král, -1, 7, 4), (Pěšák, 1, 0, 6)])
        self.assertTrue(self.gm.proved_tah((0, 6), (0, 7)))
        self.assertEqual(self.gm.plocha.get_figurka(0, 7).nazev, "Dáma")

    def test_promena_cerneho(self):
        priprav(self.gm, [(Král, 1, 7, 4), (Král, -1, 4, 7), (Pěšák, -1, 0, 1)], na_tahu=1)
        self.assertTrue(self.gm.proved_tah((0, 1), (0, 0), "Kůň"))
        self.assertEqual(self.gm.plocha.get_figurka(0, 0).nazev, "Kůň")

class ZapisTahu(unittest.TestCase):
    def test_zakladni_zapis(self):
        gm = GameManager()
        gm.proved_tah((4, 1), (4, 3))
        gm.proved_tah((4, 6), (4, 4))
        gm.proved_tah((6, 0), (5, 2))
        self.assertEqual(gm.chess_writer.game_transcript, ["e2-e4", "e7-e5", "Jg1-f3"])

    def test_zapis_matu(self):
        gm = GameManager()
        for odkud, kam in [((5, 1), (5, 2)), ((4, 6), (4, 4)), ((6, 1), (6, 3)), ((3, 7), (7, 3))]:
            gm.proved_tah(odkud, kam)
        self.assertEqual(gm.chess_writer.game_transcript[-1], "Dd8-h4#")

    def test_zapis_rosady(self):
        gm = GameManager()
        priprav(gm, [(Král, 1, 4, 0), (Věž, 1, 7, 0), (Král, -1, 4, 7)])
        gm.proved_tah((4, 0), (6, 0))
        self.assertEqual(gm.chess_writer.game_transcript[-1], "O-O")

    def test_zapis_promeny(self):
        gm = GameManager()
        priprav(gm, [(Král, 1, 4, 0), (Král, -1, 7, 4), (Pěšák, 1, 0, 6)])
        gm.proved_tah((0, 6), (0, 7), "Věž")
        self.assertEqual(gm.chess_writer.game_transcript[-1], "a7-a8=V")

if __name__ == "__main__":
    unittest.main(verbosity=2)