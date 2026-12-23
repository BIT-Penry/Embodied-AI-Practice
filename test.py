import sys

class NormalRobot:
    def __init__(self, name: str, pos: float = 0.0):
        self.name = name
        self.pos = pos

class StrictRobot:
    __slots__ = ("name", "pos")

    def __init__(self, name: str, pos: float = 0.0):
        self.name = name
        self.pos = pos

r1 = NormalRobot('A')
r1.ps = 5.0
