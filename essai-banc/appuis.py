# Appuis simulés : un bouton toutes les 900 ms, sans toucher la carte.
import steami as _s
from time import sleep_ms as _z
from time import ticks_diff as _d
from time import ticks_ms as _t


class _Appuis(_s.Buttons):
    SUITE = ('A', 'RIGHT', 'UP', 'B', 'DOWN', 'LEFT', 'A', 'MENU')
    debut = _t()
    dernier = 0
    vus = []

    def _suivre(self):
        rang = _d(_t(), _Appuis.debut) // 900
        if rang > _Appuis.dernier:
            _Appuis.dernier = rang
            _Appuis.vus.append(self.SUITE[(rang - 1) % 8])

    def was_pressed(self, nom):
        self._suivre()
        if nom in _Appuis.vus:
            _Appuis.vus.remove(nom)
            return True
        return False

    def was_released(self, nom):
        return False

    def is_pressed(self, nom):
        ecoule = _d(_t(), _Appuis.debut)
        rang = ecoule // 900
        return rang > 0 and ecoule % 900 < 150 and self.SUITE[(rang - 1) % 8] == nom

    def wait_for_press(self, timeout_ms=None):
        depart = _t()
        _Appuis.vus.clear()
        while timeout_ms is None or _d(_t(), depart) < timeout_ms:
            self._suivre()
            if _Appuis.vus:
                return _Appuis.vus.pop(0)
            _z(10)
        return None


_s.Buttons = _Appuis
