from phrases_loader import CRITICAL, JOIN_PHRASES
from dice import roll

print("Крит-фразы:", CRITICAL[:2])
print("Обычные фразы:", JOIN_PHRASES[:2])

d = roll(8)
print("Бросок:", d)