"""起動と毎フレームの進行。sim を進め、view に描かせる。"""

import pyxel

import const
import device as plat
from sim.game import Game
from view import sprites
from view.main_view import MainView
from view.select import Select


class App:
    def __init__(self):
        self.w, h = plat.screen_size()
        pyxel.init(self.w, h, title="SAUNA Inc.", fps=const.FPS)
        pyxel.mouse(not plat.is_touch())  # 指で触る端末ではカーソルを出さない
        sprites.load()
        self.font = pyxel.Font("assets/umplus_j10r.bdf")
        self.best_rank = plat.load_best_rank()
        self.game = self.view = self.select = None
        saved = Game.from_dict(plat.load())
        if saved is not None and not saved.bankrupt:
            self._play(saved)
        else:
            self._choose_location()
        print(f"[sauna] start screen={self.w}x{h} best_rank={self.best_rank}")
        pyxel.run(self.update, self.draw)

    def _choose_location(self):
        self.game = self.view = None
        self.select = Select(self.w, self.font, self.best_rank)

    def _play(self, game):
        self.select = None
        self.game = game
        self.view = MainView(game, self.w, self.font)

    def update(self):
        tapped = pyxel.btnp(pyxel.MOUSE_BUTTON_LEFT)
        if self.select is not None:
            location = self.select.tap(pyxel.mouse_x, pyxel.mouse_y) if tapped else None
            if location:
                self._play(Game(location=location))
                plat.save(self.game.to_dict())
            return
        if tapped and self.view.tap(pyxel.mouse_x, pyxel.mouse_y) == "restart":
            return self._choose_location()
        for _ in range(self.view.speed):
            month_changed = self.game.step()
            self.view.on_events(self.game.events)
            if self.game.rank < self.best_rank:
                self.best_rank = self.game.rank
                plat.save_best_rank(self.best_rank)
            if month_changed:
                plat.save(self.game.to_dict())
                if self.game.bankrupt:
                    self.view.show_game_over()
                    break

    def draw(self):
        (self.select or self.view).draw()
