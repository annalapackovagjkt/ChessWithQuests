from typing import List, Tuple, Optional

KLOUZAVE_FIGURKY = ("Věž", "Střelec", "Dáma")  # jdou o libovolný počet polí


class RevizorTahu:

    def __init__(self, herni_plocha) -> None:
        self.herni_plocha = herni_plocha
        self.en_passant_cil: Optional[Tuple[int, int]] = None

    def _figurky(self):
        vysledek = []
        for y in range(8):
            for x in range(8):
                f = self.herni_plocha.get_figurka(x, y)
                if f is not None:
                    vysledek.append((x, y, f))
        return vysledek

    def generuj_mozne_tahy(self, pozice: Tuple[int, int]) -> List[Tuple[int, int]]:
        plocha = self.herni_plocha
        x, y = pozice
        figurka = plocha.get_figurka(x, y)
        if figurka is None:
            return []

        tahy = []

        if figurka.nazev == "Pěšák":
            start_radek = 1 if figurka.barva_tym == 1 else 6
            for v in figurka.vektory:
                nx, ny = x + v.dx, y + v.dy
                if plocha.je_v_mezich(nx, ny) and plocha.get_figurka(nx, ny) is None:
                    tahy.append((nx, ny))
                    nx2, ny2 = x + 2 * v.dx, y + 2 * v.dy
                    if y == start_radek and plocha.je_v_mezich(nx2, ny2) \
                            and plocha.get_figurka(nx2, ny2) is None:
                        tahy.append((nx2, ny2))
            for v in figurka.vektory_utoku:
                nx, ny = x + v.dx, y + v.dy
                if not plocha.je_v_mezich(nx, ny):
                    continue
                cil = plocha.get_figurka(nx, ny)
                if cil is not None and cil.barva_tym != figurka.barva_tym:
                    tahy.append((nx, ny))
                elif cil is None and (nx, ny) == self.en_passant_cil:
                    bok = plocha.get_figurka(nx, y)
                    if bok is not None and bok.nazev == "Pěšák" and bok.barva_tym != figurka.barva_tym:
                        tahy.append((nx, ny))
            return tahy

        klouzava = figurka.nazev in KLOUZAVE_FIGURKY
        for v in figurka.vektory:
            nx, ny = x + v.dx, y + v.dy
            while plocha.je_v_mezich(nx, ny):
                cil = plocha.get_figurka(nx, ny)
                if cil is None:
                    tahy.append((nx, ny))
                elif cil.barva_tym != figurka.barva_tym:
                    tahy.append((nx, ny))
                    break
                else:
                    break
                if not klouzava:
                    break
                nx += v.dx
                ny += v.dy
        return tahy

    def _napadena_pole(self, pozice: Tuple[int, int]) -> List[Tuple[int, int]]:
        x, y = pozice
        figurka = self.herni_plocha.get_figurka(x, y)
        if figurka.nazev == "Pěšák":
            return [(x + v.dx, y + v.dy) for v in figurka.vektory_utoku]
        return self.generuj_mozne_tahy(pozice)

    def _pole_napadeno(self, pole: Tuple[int, int], barva_obrance: int) -> bool:
        for x, y, f in self._figurky():
            if f.barva_tym != barva_obrance and pole in self._napadena_pole((x, y)):
                return True
        return False

    def check_sach(self, barva_tym: int) -> bool:
        kral = None
        for x, y, f in self._figurky():
            if f.nazev == "Král" and f.barva_tym == barva_tym:
                kral = (x, y)
        if kral is None:
            return False
        return self._pole_napadeno(kral, barva_tym)

    def generuj_rosady(self, pozice: Tuple[int, int]) -> List[Tuple[int, int]]:
        plocha = self.herni_plocha
        x, y = pozice
        kral = plocha.get_figurka(x, y)
        if kral is None or kral.nazev != "Král" or kral.se_hybala:
            return []

        radek = 0 if kral.barva_tym == 1 else 7
        if (x, y) != (4, radek):
            return []
        if self.check_sach(kral.barva_tym):
            return []  # z šachu se rošovat nesmí

        def vez_ok(vx):
            vez = plocha.get_figurka(vx, radek)
            return vez is not None and vez.nazev == "Věž" \
                and vez.barva_tym == kral.barva_tym and not vez.se_hybala

        tahy = []
        if vez_ok(7) \
                and plocha.get_figurka(5, radek) is None and plocha.get_figurka(6, radek) is None \
                and not self._pole_napadeno((5, radek), kral.barva_tym) \
                and not self._pole_napadeno((6, radek), kral.barva_tym):
            tahy.append((6, radek))
        if vez_ok(0) \
                and all(plocha.get_figurka(i, radek) is None for i in (1, 2, 3)) \
                and not self._pole_napadeno((3, radek), kral.barva_tym) \
                and not self._pole_napadeno((2, radek), kral.barva_tym):
            tahy.append((2, radek))
        return tahy

    def generuj_bezpecne_tahy(self, pozice: Tuple[int, int]) -> List[Tuple[int, int]]:
        plocha = self.herni_plocha
        x, y = pozice
        figurka = plocha.get_figurka(x, y)
        if figurka is None:
            return []

        bezpecne = []
        for kx, ky in self.generuj_mozne_tahy(pozice):
            puvodni = plocha.mrizka[ky][kx]

            vedlejsi = None
            if figurka.nazev == "Pěšák" and puvodni is None and kx != x:
                vedlejsi = plocha.mrizka[y][kx]
                plocha.mrizka[y][kx] = None

            plocha.mrizka[y][x] = None
            plocha.mrizka[ky][kx] = figurka
            if not self.check_sach(figurka.barva_tym):
                bezpecne.append((kx, ky))
            plocha.mrizka[ky][kx] = puvodni
            plocha.mrizka[y][x] = figurka

            if vedlejsi is not None:
                plocha.mrizka[y][kx] = vedlejsi

        if figurka.nazev == "Král":
            bezpecne.extend(self.generuj_rosady(pozice))
        return bezpecne

    def _ma_tah(self, barva_tym: int) -> bool:
        for x, y, f in self._figurky():
            if f.barva_tym == barva_tym and self.generuj_bezpecne_tahy((x, y)):
                return True
        return False

    def check_mat(self, barva_tym: int) -> bool:
        return self.check_sach(barva_tym) and not self._ma_tah(barva_tym)

    def check_pat(self, barva_tym: int) -> bool:
        return (not self.check_sach(barva_tym)) and not self._ma_tah(barva_tym)