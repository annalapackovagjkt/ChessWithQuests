from tkinter import Tk, Frame, Canvas, Label
from tkinter import Toplevel, Button
from model.manager import GameManager


class BoardView(Canvas):

    def __init__(self, parent, game_manager, velikost_pole=60):
        self.velikost_pole = velikost_pole
        sirka_vyska = 8 * self.velikost_pole
        super().__init__(parent, width=sirka_vyska, height=sirka_vyska, bg="white")

        self.game_manager = game_manager
        self.vybrane_policko = None
        self.mozne_tahy = []
        self.barvy = ["#f0d9b5", "#b58863"]  # světlé a tmavé pole
        self.pri_kliknuti = None             # funkci sem doplní hlavní okno
        self.bind("<Button-1>", self.on_click)

    def on_click(self, event):
        sloupec = event.x // self.velikost_pole
        radek = event.y // self.velikost_pole
        if 0 <= sloupec < 8 and 0 <= radek < 8 and self.pri_kliknuti:
            self.pri_kliknuti(sloupec, radek)

    def prekresli(self):
        self.delete("all")
        self.vykresli_sachovnici()
        self.vykresli_figurky()
        self.vykresli_mozne_tahy()

    def vykresli_sachovnici(self):
        for radek in range(8):
            for sloupec in range(8):
                x1 = sloupec * self.velikost_pole
                y1 = radek * self.velikost_pole
                x2 = x1 + self.velikost_pole
                y2 = y1 + self.velikost_pole

                if self.vybrane_policko == (sloupec, radek):
                    barva = "#baca44"
                else:
                    barva = self.barvy[(radek + sloupec) % 2]
                self.create_rectangle(
                    x1, y1, x2, y2,
                    fill=barva,
                    outline=""
                )

    def vykresli_figurky(self):
        symboly = {
            ("Pěšák", 1): "♙", ("Pěšák", -1): "♟",
            ("Věž", 1): "♖", ("Věž", -1): "♜",
            ("Kůň", 1): "♘", ("Kůň", -1): "♞",
            ("Střelec", 1): "♗", ("Střelec", -1): "♝",
            ("Dáma", 1): "♕", ("Dáma", -1): "♛",
            ("Král", 1): "♔", ("Král", -1): "♚"
        }

        for y in range(8):
            for x in range(8):
                figurka = self.game_manager.plocha.get_figurka(x, y)
                if figurka:
                    symbol = symboly.get((figurka.nazev, figurka.barva_tym), "?")

                    cx = x * self.velikost_pole + self.velikost_pole / 2
                    cy = y * self.velikost_pole + self.velikost_pole / 2

                    barva_textu = "#ffffff" if figurka.barva_tym == 1 else "#111111"

                    self.create_text(
                        cx + 1, cy + 1, text=symbol,
                        font=("Arial", 36), fill="#000000"
                    )
                    self.create_text(
                        cx, cy, text=symbol,
                        font=("Arial", 36), fill=barva_textu
                    )

    def vykresli_mozne_tahy(self):
        for x, y in self.mozne_tahy:
            cx = x * self.velikost_pole + self.velikost_pole / 2
            cy = y * self.velikost_pole + self.velikost_pole / 2
            if self.game_manager.plocha.get_figurka(x, y):
                r = self.velikost_pole * 0.45      # braní = kroužek kolem figurky
                self.create_oval(cx - r, cy - r, cx + r, cy + r,
                                 outline="#6a9955", width=4)
            else:
                r = self.velikost_pole * 0.15      # prázdné pole = tečka
                self.create_oval(cx - r, cy - r, cx + r, cy + r,
                                 fill="#6a9955", outline="")
class QuestPanelView(Frame):

    def __init__(self, parent, game_manager):
        super().__init__(parent, bg="#2e2e2e", width=250)
        self.pack_propagate(False)
        self.game_manager = game_manager

        Label(self, text="🎯 Questy", font=("Arial", 14, "bold"),
              fg="white", bg="#2e2e2e").pack(pady=(15, 5))

        self.seznam_frame = Frame(self, bg="#2e2e2e")
        self.seznam_frame.pack(fill="both", expand=True, padx=10)

    def _sekce(self, nadpis, questy, ukaz_kdo):
        Label(self.seznam_frame, text=nadpis, font=("Arial", 11, "bold"),
              fg="#f0d9b5", bg="#2e2e2e").pack(anchor="w", pady=(10, 2))

        for q in questy:
            text = f"{'✔' if q.splneno else '•'} {q.nazev}"
            if q.cil > 1 and not q.splneno:
                text += f" ({q.postup}/{q.cil})"
            text += f"  +{q.odmena}"
            if q.splneno and ukaz_kdo and q.splnil is not None:
                text += " – " + ("Bílý" if q.splnil == 1 else "Černý")

            Label(
                self.seznam_frame,
                text=text,
                font=("Arial", 10),
                fg="#4caf50" if q.splneno else "#dddddd",
                bg="#2e2e2e",
                wraplength=225,
                justify="left"
            ).pack(anchor="w", pady=2)

    def aktualizuj_questy(self):
        for widget in self.seznam_frame.winfo_children():
            widget.destroy()

        qm = self.game_manager.quest_manager
        self._sekce("🎮 Questy této hry", qm.seznam_questu, True)
        self._sekce("🏆 Celkové questy", qm.zobrazene_celkove(), False)

class InfoPanelView(Frame):
    def __init__(self, parent, game_manager):
        super().__init__(parent, bg="#1f1f1f", height=40)
        self.game_manager = game_manager
        self.label_stav = Label(self, text="Na tahu: Bílý", font=("Arial", 12, "bold"), fg="white", bg="#1f1f1f")
        self.label_stav.pack(pady=8)

    def aktualizuj_stav(self, zprava=None):
        if zprava:
            self.label_stav.config(text=zprava)
            return

        gm = self.game_manager
        hrac = gm.hraci[gm.aktivni_hrac]
        text_hrace = "Bílý (♙)" if hrac.barva_tym == 1 else "Černý (♟)"
        text = f"Na tahu: {text_hrace}"
        if gm.revizor_tahu.check_sach(hrac.barva_tym):
            text += "  –  ŠACH!"
        self.label_stav.config(text=text)

class HlavniOknoFrame(Frame):
    def __init__(self, root: Tk, game_manager):
        super().__init__(root, bg="#222222")
        self.game_manager = game_manager

        self.info_panel = InfoPanelView(self, self.game_manager)
        self.info_panel.pack(side="top", fill="x")

        obsah = Frame(self, bg="#222222")
        obsah.pack(fill="both", expand=True, padx=10, pady=10)

        velikost_pole = 60
        sirka_desky = 8 * velikost_pole

        levy = Frame(obsah, bg="#222222")
        levy.pack(side="left", padx=(0, 10))

        self.hrac1_panel = HracPanelView(levy, self.game_manager, 0, sirka_desky)
        self.hrac1_panel.pack(pady=(0, 6))

        self.board_view = BoardView(levy, self.game_manager, velikost_pole=velikost_pole)
        self.board_view.pack()
        self.board_view.pri_kliknuti = self.klik_na_pole

        self.hrac2_panel = HracPanelView(levy, self.game_manager, 1, sirka_desky)
        self.hrac2_panel.pack(pady=(6, 0))

        self.quest_panel = QuestPanelView(obsah, self.game_manager)
        self.quest_panel.pack(side="right", fill="y")

        self.aktualizuj_vse()
        self.tik()

    def _zrus_vyber(self):
        self.board_view.vybrane_policko = None
        self.board_view.mozne_tahy = []

    def vyber_promenu(self):
        okno = Toplevel(self)
        okno.title("Proměna pěšáka")
        okno.configure(bg="#222222")
        okno.resizable(False, False)
        okno.transient(self.winfo_toplevel())

        volba = {"nazev": "Dáma"}

        def vyber(nazev):
            volba["nazev"] = nazev
            okno.destroy()

        Label(okno, text="Na jakou figurku proměnit pěšáka?",
              font=("Arial", 12, "bold"), fg="white", bg="#222222").pack(padx=20, pady=(15, 10))

        radek = Frame(okno, bg="#222222")
        radek.pack(padx=15, pady=(0, 15))
        for nazev, symbol in (("Dáma", "♕"), ("Věž", "♖"), ("Střelec", "♗"), ("Kůň", "♘")):
            Button(radek, text=f"{symbol}\n{nazev}", font=("Arial", 14), width=8,
                   command=lambda n=nazev: vyber(n)).pack(side="left", padx=5)

        okno.protocol("WM_DELETE_WINDOW", lambda: vyber("Dáma"))
        okno.grab_set()
        self.wait_window(okno)
        return volba["nazev"]

    def klik_na_pole(self, sloupec, radek):
        gm = self.game_manager
        if gm.konec:
            return

        hrac = gm.hraci[gm.aktivni_hrac]
        figurka = gm.plocha.get_figurka(sloupec, radek)
        vybrane = self.board_view.vybrane_policko

        if figurka and figurka.barva_tym == hrac.barva_tym:
            if vybrane == (sloupec, radek):
                self._zrus_vyber()
            else:
                self.board_view.vybrane_policko = (sloupec, radek)
                self.board_view.mozne_tahy = gm.revizor_tahu.generuj_bezpecne_tahy((sloupec, radek))
        elif vybrane is not None:
            promena = "Dáma"
            vybrana_figurka = gm.plocha.get_figurka(*vybrane)
            posledni_radek = 7 if vybrana_figurka.barva_tym == 1 else 0
            if vybrana_figurka.nazev == "Pěšák" and radek == posledni_radek \
                    and (sloupec, radek) in gm.revizor_tahu.generuj_bezpecne_tahy(vybrane):
                promena = self.vyber_promenu()

            if gm.proved_tah(vybrane, (sloupec, radek), promena):
                self._zrus_vyber()
                self.aktualizuj_vse()
                zprava = gm.stav_hry()
                if zprava:
                    self.zobraz_konec_hry(zprava)
                return

        self.aktualizuj_vse()

    def aktualizuj_vse(self):
        self.board_view.prekresli()
        self.quest_panel.aktualizuj_questy()
        self.info_panel.aktualizuj_stav()
        self.hrac1_panel.aktualizuj()
        self.hrac2_panel.aktualizuj()

    def tik(self):
        gm = self.game_manager
        zprava = gm.aktualizuj_cas()
        self.hrac1_panel.aktualizuj()
        self.hrac2_panel.aktualizuj()
        if zprava:
            self.aktualizuj_vse()
            self.zobraz_konec_hry(zprava)
        if not gm.konec:
            self.after(100, self.tik)

    def zobraz_konec_hry(self, zprava: str):
        self.game_manager.ukonci_hru(zprava)
        messagebox.showinfo("Konec hry", zprava)

class HracPanelView(Frame):
    ZELENA = "#4caf50"
    NEUTRALNI = "#2e2e2e"

    PORADI = ["Dáma", "Věž", "Střelec", "Kůň", "Pěšák"]
    SYMBOLY = {
        ("Pěšák", 1): "♙", ("Pěšák", -1): "♟",
        ("Věž", 1): "♖", ("Věž", -1): "♜",
        ("Kůň", 1): "♘", ("Kůň", -1): "♞",
        ("Střelec", 1): "♗", ("Střelec", -1): "♝",
        ("Dáma", 1): "♕", ("Dáma", -1): "♛",
        ("Král", 1): "♔", ("Král", -1): "♚"
    }

    def __init__(self, parent, game_manager, index_hrace, sirka):
        super().__init__(
            parent, bg="#2e2e2e", width=sirka, height=44,
            highlightthickness=3,
            highlightbackground=self.NEUTRALNI,
            highlightcolor=self.NEUTRALNI
        )
        self.pack_propagate(False)
        self.game_manager = game_manager
        self.index_hrace = index_hrace

        self.label = Label(self, text="", font=("Arial", 12, "bold"), fg="white", bg="#2e2e2e")
        self.label.pack(side="left", padx=10)

        self.label_cas = Label(self, text="10:00", font=("Consolas", 16, "bold"),
                               fg="white", bg="#1f1f1f", width=6)
        self.label_cas.pack(side="right", padx=(5, 8), pady=4)

        self.label_sebrane = Label(self, text="", font=("Arial", 16), bg="#2e2e2e")
        self.label_sebrane.pack(side="right", padx=5)

    def aktualizuj(self):
        gm = self.game_manager
        hrac = gm.hraci[self.index_hrace]

        symbol = "♙" if hrac.barva_tym == 1 else "♟"
        barva = "Bílý" if hrac.barva_tym == 1 else "Černý"
        self.label.config(text=f"Hráč {self.index_hrace + 1} · {barva} {symbol}")

        sebrane = list(gm.sebrane[hrac.barva_tym])
        sebrane.sort(key=lambda f: self.PORADI.index(f.nazev) if f.nazev in self.PORADI else 99)
        text = " ".join(self.SYMBOLY.get((f.nazev, f.barva_tym), "?") for f in sebrane)
        barva_textu = "#ffffff" if hrac.barva_tym == -1 else "#9e9e9e"
        self.label_sebrane.config(text=text, fg=barva_textu)

        zbyva = gm.zbyva[hrac.barva_tym]
        celkem = int(zbyva + 0.999)
        minuty, sekundy = divmod(celkem, 60)
        self.label_cas.config(
            text=f"{minuty:02d}:{sekundy:02d}",
            fg="#ff5252" if zbyva < 30 else "white"
        )

        je_na_tahu = (gm.aktivni_hrac == self.index_hrace)
        obrys = self.ZELENA if je_na_tahu else self.NEUTRALNI
        self.config(highlightbackground=obrys, highlightcolor=obrys)


if __name__ == "__main__":
    root = Tk()
    root.title("Chess with Quests")
    game_manager = GameManager()
    view = HlavniOknoFrame(root, game_manager)
    view.pack(fill="both", expand=True)
    root.mainloop()