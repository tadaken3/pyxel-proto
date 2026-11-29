"""起動と毎フレームの進行。sim を進め、view に描かせる。"""

import pyxel

import const
import device as plat
from sim.game import Game
from view import sprites
from view.main_view import MainView


class App:
    def __init__(self):
        w, h = plat.screen_size()
        pyxel.init(w, h, title="SAUNA Inc.", fps=const.FPS)
        pyxel.mouse(not plat.is_touch())  # 指で触る端末ではカーソルを出さない
        sprites.load()
        font = pyxel.Font("assets/umplus_j10r.bdf")
        self.game = Game.from_dict(plat.load()) or Game()
        self.view = MainView(self.game, w, font)
        print(f"[sauna] start screen={w}x{h} month={self.game.month}")
        pyxel.run(self.update, self.draw)

    def update(self):
        if pyxel.btnp(pyxel.MOUSE_BUTTON_LEFT):
            self.view.tap(pyxel.mouse_x, pyxel.mouse_y)
        for _ in range(self.view.speed):
            month_changed = self.game.step()
            self.view.on_events(self.game.events)
            if month_changed:
                plat.save(self.game.to_dict())

    def draw(self):
        self.view.draw()
