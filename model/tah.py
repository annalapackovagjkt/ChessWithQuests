class Tah:
    def __init__(self, odkud: str = "", kam: str = "", figurka: str = ""):
        self.odkud = odkud
        self.kam = kam
        self.figurka = figurka

    def __str__(self):
        return f"{self.figurka} {self.odkud}->{self.kam}".strip()