from tkinter import Tk, Frame, Canvas, Label, Scrollbar
from tkinter import Toplevel, Button, messagebox
from model.manager import GameManager
from model.obchod import KATEGORIE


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

    def zmen_velikost(self, nova_velikost_pole: int):
        if nova_velikost_pole == self.velikost_pole:
            return
        self.velikost_pole = nova_velikost_pole
        self.config(width=8 * nova_velikost_pole, height=8 * nova_velikost_pole)
        self.prekresli()

    def prekresli(self):
        self.delete("all")
        self.vykresli_sachovnici()
        self.vykresli_figurky()
        self.vykresli_mozne_tahy()

    def vykresli_sachovnici(self):
        gm = self.game_manager
        tema = gm.obchod.barvy_tematu(gm.hraci[gm.aktivni_hrac].barva_tym)
        barvy = tema or self.barvy

        for radek in range(8):
            for sloupec in range(8):
                x1 = sloupec * self.velikost_pole
                y1 = radek * self.velikost_pole
                x2 = x1 + self.velikost_pole
                y2 = y1 + self.velikost_pole

                if self.vybrane_policko == (sloupec, radek):
                    barva = "#baca44"
                else:
                    barva = barvy[(radek + sloupec) % 2]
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
        font = ("Arial", max(12, int(self.velikost_pole * 0.6)))
        posun = max(1, self.velikost_pole // 50)  # posun stínu

        for y in range(8):
            for x in range(8):
                figurka = self.game_manager.plocha.get_figurka(x, y)
                if figurka:
                    symbol = symboly.get((figurka.nazev, figurka.barva_tym), "?")

                    cx = x * self.velikost_pole + self.velikost_pole / 2
                    cy = y * self.velikost_pole + self.velikost_pole / 2

                    barva_textu = "#ffffff" if figurka.barva_tym == 1 else "#111111"

                    self.create_text(
                        cx + posun, cy + posun, text=symbol,
                        font=font, fill="#000000"
                    )
                    self.create_text(
                        cx, cy, text=symbol,
                        font=font, fill=barva_textu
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
    SIRKA = 300
    SLOUPCE = 2
    VYSKA_JEDEN = 250
    VYSKA_OBA = 200
    IKONY = {"Vzhled": "🎨", "Výhody": "⚡", "Útok": "⚔️"}

    def __init__(self, parent, game_manager):
        super().__init__(parent, bg="#2e2e2e", width=self.SIRKA)
        self.pack_propagate(False)
        self.game_manager = game_manager

        self.obchod_otevren = {0: False, 1: False}
        self.pri_zmene_obchodu = None
        self.pri_nakupu = None
        self.zpravy = {0: None, 1: None}
        self.scroll_pozice = {0: 0.0, 1: 0.0}
        self._canvasy = {}

        Label(self, text="🎯 Questy", font=("Arial", 14, "bold"),
              fg="white", bg="#2e2e2e").pack(pady=(12, 0))

        self.seznam_frame = Frame(self, bg="#2e2e2e")
        self.seznam_frame.pack(fill="both", expand=True, padx=10)

        self.bind_all("<MouseWheel>", self._kolecko, add="+")

    def prepni_obchod(self, index):
        self.obchod_otevren[index] = not self.obchod_otevren[index]
        self.zpravy[index] = None
        self.aktualizuj_questy()
        if self.pri_zmene_obchodu:
            self.pri_zmene_obchodu(index, self.obchod_otevren[index])

    def _kolecko(self, event):
        w = self.winfo_containing(event.x_root, event.y_root)
        if w is None:
            return
        for c in self._canvasy.values():
            cesta = str(c)
            if str(w) == cesta or str(w).startswith(cesta + "."):
                c.yview_scroll(-3 if event.delta > 0 else 3, "units")
                return

    def _hlavicka_hrace(self, index, barva_tym):
        symbol = "♙" if barva_tym == 1 else "♟"
        barva = "Bílý" if barva_tym == 1 else "Černý"
        qm = self.game_manager.quest_manager

        radek = Frame(self.seznam_frame, bg="#2e2e2e")
        radek.pack(fill="x", pady=(10, 0))
        Label(radek, text=f"Hráč {index + 1} · {barva} {symbol}",
              font=("Arial", 12, "bold"), fg="white", bg="#2e2e2e").pack(side="left")

        Label(radek, text=f"(+{qm.body_hra[barva_tym]})",
              font=("Arial", 9), fg="#4caf50", bg="#2e2e2e").pack(side="right")
        Label(radek, text=f"⭐ {qm.body_celkem[barva_tym]}",
              font=("Arial", 12, "bold"), fg="#f0d9b5", bg="#2e2e2e").pack(side="right", padx=(0, 4))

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
            bg="#2e2e2e", wraplength=self.SIRKA - 35,
            justify="left", anchor="w"
        ).pack(fill="x", padx=6, pady=3)

    def _akce(self, index, barva_tym, polozka):
        ok, zprava = self.game_manager.obchod.akce(barva_tym, polozka.id)
        self.zpravy[index] = (zprava, ok)
        if self.pri_nakupu:
            self.pri_nakupu()
        else:
            self.aktualizuj_questy()

    def _polozka(self, rodic, index, barva_tym, p, radek, sloupec):
        obchod = self.game_manager.obchod
        wrap = (self.SIRKA - 40) // self.SLOUPCE - 20

        karta = Frame(rodic, bg="#2e2e2e", highlightthickness=2,
                      highlightbackground=self.RAMECEK, highlightcolor=self.RAMECEK)
        karta.grid(row=radek, column=sloupec, sticky="nsew", padx=2, pady=2)

        dol = Frame(karta, bg="#2e2e2e")
        dol.pack(side="bottom", fill="x", padx=6, pady=(2, 5))
        Label(dol, text=f"⭐ {p.cena}", font=("Arial", 9, "bold"),
              fg="#f0d9b5", bg="#2e2e2e").pack(side="left")

        text, stav = obchod.stav_tlacitka(barva_tym, p)
        Button(dol, text=text, state=stav, font=("Arial", 8), width=8,
               bd=0, relief="flat", bg="#1f1f1f", fg="white",
               disabledforeground="#777777",
               activebackground="#3a3a3a", activeforeground="white",
               cursor="hand2" if stav == "normal" else "arrow",
               command=lambda: self._akce(index, barva_tym, p)).pack(side="right")

        Label(karta, text=p.nazev, font=("Arial", 9, "bold"), fg="#dddddd",
              bg="#2e2e2e", wraplength=wrap, justify="left", anchor="w"
              ).pack(anchor="w", padx=6, pady=(4, 0))
        Label(karta, text=p.popis, font=("Arial", 8), fg="#aaaaaa",
              bg="#2e2e2e", wraplength=wrap, justify="left", anchor="w"
              ).pack(anchor="w", padx=6)

    def _obnov_scroll(self, index):
        c = self._canvasy.get(index)
        if c is not None and c.winfo_exists():
            c.update_idletasks()
            c.configure(scrollregion=c.bbox("all"))
            c.yview_moveto(self.scroll_pozice.get(index, 0.0))

    def _obchod(self, index, barva_tym):
        qm = self.game_manager.quest_manager
        obchod = self.game_manager.obchod
        otevrenych = sum(1 for v in self.obchod_otevren.values() if v)
        vyska = self.VYSKA_JEDEN if otevrenych == 1 else self.VYSKA_OBA

        ramecek = self._ramecek()
        Label(ramecek, text=f"🛒 ⭐ {qm.body_celkem[barva_tym]} bodů",
              font=("Arial", 11, "bold"), fg="#f0d9b5", bg="#2e2e2e"
              ).pack(side="left", padx=6, pady=4)
        Label(ramecek, text=f"z toho {qm.body_hra[barva_tym]} v této hře",
              font=("Arial", 8), fg="#aaaaaa", bg="#2e2e2e"
              ).pack(side="right", padx=6)

        zprava = self.zpravy.get(index)
        if zprava:
            text, ok = zprava
            Label(self.seznam_frame, text=text, font=("Arial", 9),
                  fg="#4caf50" if ok else "#ff5252", bg="#2e2e2e",
                  wraplength=self.SIRKA - 35, justify="left").pack(anchor="w", pady=1)

        kontejner = Frame(self.seznam_frame, bg="#2e2e2e")
        kontejner.pack(fill="x", pady=(3, 0))

        canvas = Canvas(kontejner, height=vyska, bg="#2e2e2e",
                        highlightthickness=0, yscrollincrement=20)
        posuvnik = Scrollbar(kontejner, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=posuvnik.set)
        posuvnik.pack(side="right", fill="y")
        canvas.pack(side="left", fill="x", expand=True)

        vnitrni = Frame(canvas, bg="#2e2e2e")
        okno_id = canvas.create_window((0, 0), window=vnitrni, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(okno_id, width=e.width))
        vnitrni.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        for s in range(self.SLOUPCE):
            vnitrni.grid_columnconfigure(s, weight=1, uniform="polozky")

        r = 0
        for kategorie in KATEGORIE:
            Label(vnitrni, text=f"{self.IKONY.get(kategorie, '')} {kategorie}",
                  font=("Arial", 10, "bold"), fg="#f0d9b5", bg="#2e2e2e"
                  ).grid(row=r, column=0, columnspan=self.SLOUPCE, sticky="w", pady=(5, 1))
            r += 1
            polozky = obchod.polozky(kategorie)
            for i, p in enumerate(polozky):
                radek_karty = r + i // self.SLOUPCE
                sloupec_karty = i % self.SLOUPCE
                self._polozka(vnitrni, index, barva_tym, p, radek_karty, sloupec_karty)
            r += (len(polozky) + self.SLOUPCE - 1) // self.SLOUPCE

        self._canvasy[index] = canvas
        self.after_idle(lambda i=index: self._obnov_scroll(i))

        Button(self.seznam_frame, text="← Zpět na questy", font=("Arial", 9),
               bd=0, relief="flat", bg="#1f1f1f", fg="white",
               activebackground="#3a3a3a", activeforeground="white", cursor="hand2",
               command=lambda: self.prepni_obchod(index)).pack(pady=(4, 0))

    def aktualizuj_questy(self):
        for i, c in self._canvasy.items():
            try:
                self.scroll_pozice[i] = c.yview()[0]
            except Exception:
                pass
        self._canvasy = {}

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

        levy = Frame(obsah, bg="#222222", width=sirka_desky, height=sirka_desky + 110)
        levy.pack(side="left", fill="both", expand=True, padx=(0, 10))
        levy.bind("<Configure>", self._pri_zmene_velikosti)

        stred = Frame(levy, bg="#222222")
        stred.place(relx=0.5, rely=0.5, anchor="center")

        self.hrac1_panel = HracPanelView(stred, self.game_manager, 0, sirka_desky)
        self.hrac1_panel.pack(pady=(0, 6))
        self.hrac1_panel.pri_obchod = lambda: self.quest_panel.prepni_obchod(0)

        self.board_view = BoardView(stred, self.game_manager, velikost_pole=velikost_pole)
        self.board_view.pack()
        self.board_view.pri_kliknuti = self.klik_na_pole

        self.hrac2_panel = HracPanelView(stred, self.game_manager, 1, sirka_desky)
        self.hrac2_panel.pack(pady=(6, 0))
        self.hrac2_panel.pri_obchod = lambda: self.quest_panel.prepni_obchod(1)

        self.quest_panel = QuestPanelView(obsah, self.game_manager)
        self.quest_panel.pack(side="right", fill="y")
        self.quest_panel.pri_zmene_obchodu = self._zmena_obchodu
        self.quest_panel.pri_nakupu = self.aktualizuj_vse

        self.aktualizuj_vse()
        self.tik()

    def _zmena_obchodu(self, index, otevren):
        panel = self.hrac1_panel if index == 0 else self.hrac2_panel
        panel.tlacitko_obchod.config(bg="#5a5a5a" if otevren else "#1f1f1f")

    def _pri_zmene_velikosti(self, event):
        volna_sirka = event.width
        volna_vyska = event.height - 110
        pole = max(30, min(volna_sirka, volna_vyska) // 8)
        if pole == self.board_view.velikost_pole:
            return
        self.board_view.zmen_velikost(pole)
        sirka = 8 * pole
        self.hrac1_panel.config(width=sirka)
        self.hrac2_panel.config(width=sirka)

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