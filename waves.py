import random


def wave_kind(wave):
    kinds = ["grunt"] * (4 + 2 * wave)
    if wave >= 1:
        kinds += ["fast"] * wave
    if wave >= 2:
        kinds += ["tank"] * (wave // 2)
    if (wave + 1) % 5 == 0:
        kinds += ["boss"]
    random.shuffle(kinds)
    return kinds
