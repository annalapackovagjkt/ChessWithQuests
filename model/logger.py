import os
from datetime import datetime
from typing import Any


class GameLogger:
    zapis_povolen = True

    def __init__(self, soubor_path: str = "game.log"):
        if not os.path.isabs(soubor_path):
            koren = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            soubor_path = os.path.join(koren, soubor_path)
        self.soubor_path: str = soubor_path
        self.hlavicka_zapsana: bool = False

    def _zapis(self, text: str) -> None:
        if not GameLogger.zapis_povolen:
            return
        with open(self.soubor_path, "a", encoding="utf-8") as f:
            if not self.hlavicka_zapsana:
                if os.path.exists(self.soubor_path) and os.path.getsize(self.soubor_path) > 0:
                    f.write("\n")
                cas = datetime.now().strftime("%d.%m.%Y %H:%M")
                f.write(f"--- NOVÁ HRA ZAHÁJENA ({cas}) ---\n")
                self.hlavicka_zapsana = True
            f.write(text + "\n")

    def uloz_tah(self, tah: Any) -> None:
        self._zapis(f"Tah: {tah}")

    def zapis_tah(self, cislo: int, barva_tym: int, zapis: str) -> None:
        hrac = "Bílý" if barva_tym == 1 else "Černý"
        self._zapis(f"{cislo}. {hrac}: {zapis}")

    def konec_hry(self, zprava: str) -> None:
        self._zapis(f"=== {zprava} ===")

    @staticmethod
    def souradnice_na_notaci(pozice: tuple[int, int]) -> str:
        sloupce = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
        x, y = pozice
        return f"{sloupce[x]}{y + 1}"