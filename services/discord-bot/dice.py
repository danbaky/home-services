import random
from typing import Tuple, Optional

class DiceRoll:
    def __init__(self, sides: int = 8):
        self.sides = sides
        self.result = random.randint(1, sides)
    
    @property
    def is_critical(self) -> bool:
        """Крит = 1 или максимум"""
        return self.result == 1 or self.result == self.sides
    
    def __str__(self):
        return f"d{self.sides} → {self.result} {'(КРИТ!)' if self.is_critical else ''}"

def roll(sides: int = 8) -> DiceRoll:
    """Бросить кубик. Возвращает объект с результатом и флагом крита."""
    return DiceRoll(sides)