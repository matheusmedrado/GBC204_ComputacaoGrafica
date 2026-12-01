from functools import lru_cache

import numpy as np

# Cada valor guarda os cinco pixels de uma linha da letra.
GLYPHS = {
    "A": "0e 11 11 1f 11 11 11", "B": "1e 11 11 1e 11 11 1e",
    "C": "0e 11 10 10 10 11 0e", "D": "1e 11 11 11 11 11 1e",
    "E": "1f 10 10 1e 10 10 1f", "F": "1f 10 10 1e 10 10 10",
    "G": "0e 11 10 17 11 11 0f", "H": "11 11 11 1f 11 11 11",
    "I": "0e 04 04 04 04 04 0e", "J": "07 02 02 02 12 12 0c",
    "K": "11 12 14 18 14 12 11", "L": "10 10 10 10 10 10 1f",
    "M": "11 1b 15 15 11 11 11", "N": "11 19 19 15 13 13 11",
    "O": "0e 11 11 11 11 11 0e", "P": "1e 11 11 1e 10 10 10",
    "Q": "0e 11 11 11 15 12 0d", "R": "1e 11 11 1e 14 12 11",
    "S": "0f 10 10 0e 01 01 1e", "T": "1f 04 04 04 04 04 04",
    "U": "11 11 11 11 11 11 0e", "V": "11 11 11 11 11 0a 04",
    "W": "11 11 11 15 15 1b 11", "X": "11 11 0a 04 0a 11 11",
    "Y": "11 11 0a 04 04 04 04", "Z": "1f 01 02 04 08 10 1f",
    "0": "0e 11 13 15 19 11 0e", "1": "04 0c 04 04 04 04 0e",
    "2": "0e 11 01 02 04 08 1f", "3": "1e 01 01 0e 01 01 1e",
    "4": "02 06 0a 12 1f 02 02", "5": "1f 10 10 1e 01 01 1e",
    "6": "06 08 10 1e 11 11 0e", "7": "1f 01 02 04 08 08 08",
    "8": "0e 11 11 0e 11 11 0e", "9": "0e 11 11 0f 01 02 0c",
    "-": "00 00 00 1f 00 00 00", "/": "01 01 02 04 08 10 10",
    ":": "00 04 04 00 04 04 00", ".": "00 00 00 00 00 04 04",
    "+": "00 04 04 1f 04 04 00",
}
ROWS = {letter: bytes.fromhex(rows) for letter, rows in GLYPHS.items()}


def text_width(value, size):
    return max(0, (len(value) * 6 - 1) * size)


@lru_cache(maxsize=128)
def text_mask(value, size):
    mask = np.zeros((7, text_width(value, 1)), dtype=bool)
    for index, letter in enumerate(value):
        for row, bits in enumerate(ROWS.get(letter, ())):
            for col in range(5):
                if bits & (16 >> col):
                    mask[row, index * 6 + col] = True
    return mask.repeat(size, axis=0).repeat(size, axis=1) if size != 1 else mask


def draw_text(fb, x, y, value, color, size=1):
    mask = text_mask(value, size)
    height, width = mask.shape
    left, top = max(0, x), max(0, y)
    right, bottom = min(fb.width, x + width), min(fb.height, y + height)
    if left < right and top < bottom:
        visible = mask[top - y:bottom - y, left - x:right - x]
        fb.pixels[top:bottom, left:right][visible] = color
