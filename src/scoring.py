import config

BASE_POINTS = config.MIN_POINTS
SPEED_BONUS_MAX = config.MAX_POINTS - config.MIN_POINTS
DEFAULT_DURATION = config.QUESTION_TIME


def hitung_poin(benar, waktu_jawab, durasi=DEFAULT_DURATION):
    if not benar or durasi <= 0 or waktu_jawab > durasi:
        return 0

    sisa = max(0.0, durasi - max(0.0, waktu_jawab))
    rasio = sisa / durasi
    bonus = round(SPEED_BONUS_MAX * rasio)
    return BASE_POINTS + bonus


def urutkan_skor(skor):
    return sorted(skor.items(), key=lambda item: item[1], reverse=True)
