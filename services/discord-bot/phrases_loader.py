#Загружаем фразы
def load_phrases(filename: str) -> list[str]:
    with open(f"phrases/{filename}", "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]

JOIN_PHRASES = load_phrases("join.txt")
LEAVE_PHRASES = load_phrases("leave.txt")
CRITICAL = load_phrases("critical.txt")