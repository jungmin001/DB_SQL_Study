import inspect
import os
import random


class color:
    green = "\033[92m"
    red = "\033[91m"
    yellow = "\033[93m"
    blue = "\033[94m"
    white = "\033[0m"
    pink = "\033[95m"
    teal = "\033[96m"
    rdc = [green, red, yellow, blue, pink, teal]


def log(message: str, col: str = None) -> None:
    frame = inspect.stack()[1]
    filename = os.path.basename(frame.filename)
    line = frame.lineno

    if col is None:
        col = random.choice(color.rdc)

    print(f"{col}[{filename}:{line}] Log.{message}{color.white}")