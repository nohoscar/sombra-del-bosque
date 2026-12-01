from films.muerte import MuerteEsbelto, audio_esbelto
SHOTS = [MuerteEsbelto()]
SUBS = []
STILLS = [(0, 1.0), (0, 3.4), (0, 4.0), (0, 4.6)]


def audio(mix, starts):
    audio_esbelto(mix)

