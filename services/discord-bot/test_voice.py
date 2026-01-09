import random
from dice import roll

# Имитация пользователя
class MockMember:
    def __init__(self, name):
        self.display_name = name
        self.bot = False

# Загружаем фразы (как в bot.py)
def load_phrases(filename):
    with open(f"phrases/{filename}", "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]

JOIN = load_phrases("join.txt")
CRIT = load_phrases("critical.txt")

# Симуляция входа
user = MockMember("Тест")
dice = roll(8)

print(f"Пользователь: {user.display_name}")
print(f"Бросок: {dice}")

if dice.is_critical and CRIT:
    msg = random.choice(CRIT).format(user=user.display_name) + f" 🎲 {dice.result}"
else:
    msg = random.choice(JOIN).format(user=user.display_name)

print("Сообщение в чат:", msg)