from tkinter import Tk, Frame, Canvas, Label
from tkinter import Toplevel, Button, messagebox
from model.manager import GameManager


class BoardView(Canvas):

    def __init__(self, parent, game_manager, velikost_pole=60):
        self.velikost_pole = velikost_pole
        sirka_vyska = 8 * self.velikost_pole
        super().__init__(parent, width=sirka_vyska, height=sirka_vyska, bg="white")

        self.game_manager = game_manager
        self.vybrane_policko = None
        self.mozne_tahy = []
        self.barvy = ["#f0d9b5", "#b58863"]
        self.pri_kliknuti = None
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
                r = self.velikost_pole * 0.45
                self.create_oval(cx - r, cy - r, cx + r, cy + r,
                                 outline="#6a9955", width=4)
            else:
                r = self.velikost_pole * 0.15
                self.create_oval(cx - r, cy - r, cx + r, cy + r,
                                 fill="#6a9955", outline="")
class QuestPanelView(Frame):
    RAMECEK = "#161616"
    POLOZKY = []

    def __init__(self, parent, game_manager):
        super().__init__(parent, bg="#2e2e2e", width=270)
        self.pack_propagate(False)
        self.game_manager = game_manager

        self.obchod_otevren = {0: False, 1: False}
        self.pri_zmene_obchodu = None

        Label(self, text="🎯 Questy", font=("Arial", 14, "bold"),
              fg="white", bg="#2e2e2e").pack(pady=(12, 0))

        self.seznam_frame = Frame(self, bg="#2e2e2e")
        self.seznam_frame.pack(fill="both", expand=True, padx=10)

    def prepni_obchod(self, index):
        self.obchod_otevren[index] = not self.obchod_otevren[index]
        self.aktualizuj_questy()
        if self.pri_zmene_obchodu:
            self.pri_zmene_obchodu(index, self.obchod_otevren[index])

    def _hlavicka_hrace(self, index, barva_tym):
        symbol = "♙" if barva_tym == 1 else "♟"
        barva = "Bílý" if barva_tym == 1 else "Černý"
        qm = self.game_manager.quest_manager

        radek = Frame(self.seznam_frame, bg="#2e2e2e")
        radek.pack(fill="x", pady=(12, 0))
        Label(radek, text=f"Hráč {index + 1} · {barva} {symbol}",
              font=("Arial", 12, "bold"), fg="white", bg="#2e2e2e").pack(side="left")
        Label(radek, text=f"⭐ {qm.body_hra[barva_tym]}",
              font=("Arial", 12, "bold"), fg="#f0d9b5", bg="#2e2e2e").pack(side="right")

    def _sekce(self, nadpis, questy):
        Label(self.seznam_frame, text=nadpis, font=("Arial", 10, "bold"),
              fg="#f0d9b5", bg="#2e2e2e").pack(anchor="w", pady=(6, 2))
        for q in questy:
            self._quest(q)

    def _ramecek(self):
        ramecek = Frame(
            self.seznam_frame, bg="#2e2e2e",
            highlightthickness=2,
            highlightbackground=self.RAMECEK,
            highlightcolor=self.RAMECEK
        )
        ramecek.pack(fill="x", pady=2)
        return ramecek

    def _quest(self, q):
        ramecek = self._ramecek()

        text = f"{'✔' if q.splneno else '•'} {q.nazev}"
        if q.cil > 1 and not q.splneno:
            text += f" ({q.postup}/{q.cil})"
        text += f"  +{q.odmena}"

        Label(
            ramecek, text=text, font=("Arial", 9),
            fg="#4caf50" if q.splneno else "#dddddd",
            bg="#2e2e2e", wraplength=235,
            justify="left", anchor="w"
        ).pack(fill="x", padx=6, pady=3)

    def _obchod(self, index, barva_tym):
        qm = self.game_manager.quest_manager

        Label(self.seznam_frame, text="🛒 Obchod", font=("Arial", 10, "bold"),
              fg="#f0d9b5", bg="#2e2e2e").pack(anchor="w", pady=(6, 2))

        ramecek = self._ramecek()
        Label(ramecek, text=f"⭐ {qm.body_celkem[barva_tym]} bodů",
              font=("Arial", 14, "bold"), fg="#f0d9b5", bg="#2e2e2e").pack(pady=(6, 0))
        Label(ramecek, text=f"z toho {qm.body_hra[barva_tym]} za tuto hru",
              font=("Arial", 9), fg="#aaaaaa", bg="#2e2e2e").pack(pady=(0, 6))

        Label(self.seznam_frame, text="Co si můžeš koupit", font=("Arial", 10, "bold"),
              fg="#f0d9b5", bg="#2e2e2e").pack(anchor="w", pady=(6, 2))

        if not self.POLOZKY:
            Label(self.seznam_frame, text="Zatím tu nic není.\nZboží brzy přibude.",
                  font=("Arial", 9), fg="#aaaaaa", bg="#2e2e2e").pack(pady=8)
        else:
            for nazev, cena in self.POLOZKY:
                radek = self._ramecek()
                Label(radek, text=nazev, font=("Arial", 9), fg="#dddddd",
                      bg="#2e2e2e").pack(side="left", padx=6, pady=3)
                Label(radek, text=f"⭐ {cena}", font=("Arial", 9, "bold"), fg="#f0d9b5",
                      bg="#2e2e2e").pack(side="right", padx=6)

            Button(self.seznam_frame, text="← Zpět na questy", font=("Arial", 9),
                   bd=0, relief="flat", bg="#1f1f1f", fg="white",
                   activebackground="#3a3a3a", activeforeground="white", cursor="hand2",
                   command=lambda: self.prepni_obchod(index)).pack(pady=(6, 0))

        def aktualizuj_questy(self):
            for widget in self.seznam_frame.winfo_children():
                widget.destroy()

            gm = self.game_manager
            qm = gm.quest_manager
            for i, hrac in enumerate(gm.hraci):
                b = hrac.barva_tym
                self._hlavicka_hrace(i, b)
                if self.obchod_otevren[i]:
                    self._obchod(i, b)
                else:
                    self._sekce("🎮 Hra", qm.hra_questy[b])
                    self._sekce("🏆 Celkově", qm.zobrazene_celkove(b))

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
        self.hrac1_panel.pri_obchod = lambda: self.quest_panel.prepni_obchod(0)

        self.board_view = BoardView(levy, self.game_manager, velikost_pole=velikost_pole)
        self.board_view.pack()
        self.board_view.pri_kliknuti = self.klik_na_pole

        self.hrac2_panel = HracPanelView(levy, self.game_manager, 1, sirka_desky)
        self.hrac2_panel.pack(pady=(6, 0))
        self.hrac2_panel.pri_obchod = lambda: self.quest_panel.prepni_obchod(1)

        self.quest_panel = QuestPanelView(obsah, self.game_manager)
        self.quest_panel.pack(side="right", fill="y")
        self.quest_panel.pri_zmene_obchodu = self._zmena_obchodu

        self.aktualizuj_vse()
        self.tik()

    def _zmena_obchodu(self, index, otevren):
        panel = self.hrac1_panel if index == 0 else self.hrac2_panel
        panel.tlacitko_obchod.config(bg="#5a5a5a" if otevren else "#1f1f1f")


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
        for okno in self.obchod_okna.values():
            if okno.winfo_exists():
                okno.obnov()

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

        self.pri_obchod = None
        self.tlacitko_obchod = Button(
            self, text="🛒", font=("Arial", 11), bd=0, relief="flat",
            bg="#1f1f1f", fg="white", activebackground="#3a3a3a", activeforeground="white",
            cursor="hand2", command=self._klik_obchod
        )
        self.tlacitko_obchod.pack(side="left", padx=(0, 6), pady=6)

        self.label_cas = Label(self, text="10:00", font=("Consolas", 16, "bold"),
                               fg="white", bg="#1f1f1f", width=6)
        self.label_cas.pack(side="right", padx=(5, 8), pady=4)

        self.label_sebrane = Label(self, text="", font=("Arial", 16), bg="#2e2e2e")
        self.label_sebrane.pack(side="right", padx=5)

    def _klik_obchod(self):
        if self.pri_obchod:
            self.pri_obchod()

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