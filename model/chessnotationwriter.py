from typing import List, Any, Dict
from model.metadatawriter import MetadataWriter


class ChessNotationWriter:
    def __init__(self, format_notace: str = "PGN"):
        super().__init__()
        self.format_notace: str = format_notace
        self.game_transcript: List[str] = []

    def pridat_tah(self, tah_zapis: str) -> None:
        self.game_transcript.append(tah_zapis)

    def generuj_fen(self, stav_desky: Any) -> str:
        return "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

    def exportuj_pgn(self, metadata: Dict[str, Any]) -> str:
        metadata_writer = MetadataWriter()
        out = metadata_writer.exportuj_metadata(metadata) + "\n\n"

        for i in range(0, len(self.game_transcript), 2):
            cislo = (i // 2) + 1
            tah1 = self.game_transcript[i]
            tah2 = self.game_transcript[i + 1] if i + 1 < len(self.game_transcript) else ""
            out += f"{cislo}. {tah1} {tah2} "

        return out.strip()