"""起動と毎フレームの進行。画面（タイトル / 立地えらび / 店）を切り替え、sim を進める。"""

import pyxel

import audio
import const
import device as plat
import text_ja as t
from sim.game import Game
from view import sprites
from view.main_view import MainView
from view.select import Select
from view.title import Title

# sim のできごと → 効果音
_EVENT_SOUNDS = {"pay": "pay", "totonou": "totonou", "goal": "goal", "win": "win",
                 "business": "build", "quit": "error", "breakdown": "error", "ending": "win"}


class App:
    def __init__(self):
        self.w, h = plat.screen_size()
        pyxel.init(self.w, h, title=t.GAME_TITLE, fps=const.FPS)
        pyxel.mouse(not plat.is_touch())  # 指で触る端末ではカーソルを出さない
        sprites.load()
        audio.setup()
        self.font = pyxel.Font("assets/umplus_j10r.bdf")
        self.meta = plat.load_meta()
        audio.bgm_on, audio.se_on = self.meta["bgm"], self.meta["se"]
        self.game = None
        self.scene = None  # Title / Select / MainView のどれか
        self.waiting = False  # アプリが裏から戻った。タップされるまで止めておく
        self._show_title()
        print(f"[sauna] start screen={self.w}x{h} best_rank={self.meta['best_rank']}")
        pyxel.run(self.update, self.draw)

    # --- 画面の切り替え -----------------------------------------------
    def _saved_game(self):
        game = Game.from_dict(plat.load())
        return game if game is not None and not game.bankrupt else None

    def _show_title(self):
        self.game = None
        self.scene = Title(self.w, self.font, self._saved_game() is not None)

    def _show_select(self):
        self.game = None
        self.scene = Select(self.w, self.font, self.meta["best_rank"])

    def _play(self, game):
        self.game = game
        self.scene = MainView(game, self.w, self.font)

    # --- 毎フレーム ---------------------------------------------------
    def update(self):
        tapped = pyxel.btnp(pyxel.MOUSE_BUTTON_LEFT)
        if plat.took_hidden():  # アプリが裏に回っていた
            if self.game is not None:
                plat.save(self.game.to_dict())
            self.waiting = True
            return
        if self.waiting:  # このタップで音も鳴らし直される（index.html）
            self.waiting = not tapped
            return
        audio.update_bgm()
        if self.game is not None and pyxel.frame_count % const.AUTOSAVE_FRAMES == 0:
            plat.save(self.game.to_dict())
        if tapped:
            audio.play("tap")
        px, py = pyxel.mouse_x, pyxel.mouse_y
        scene = self.scene

        if isinstance(scene, Title):
            choice = scene.tap(px, py) if tapped else None
            if choice == "continue":
                self._play(self._saved_game())
            elif choice == "new":
                plat.clear_save()
                self._show_select()
        elif isinstance(scene, Select):
            location = scene.tap(px, py) if tapped else None
            if location:
                audio.play("ok")
                self._play(Game(location=location))
                plat.save(self.game.to_dict())
        else:
            self._update_play(tapped, px, py)

    def _update_play(self, tapped, px, py):
        view, game = self.scene, self.game
        if tapped and view.tap(px, py) == "restart":
            plat.clear_save()
            return self._show_select()
        if game.action_events:  # 建設などの操作で起きたこと。時間が止まっていても、その場で知らせる
            view.on_events(game.action_events)
            for event in game.action_events:
                self._sound_for(event)
            game.action_events.clear()
        if view.manage.sound_changed:
            view.manage.sound_changed = False
            self.meta["bgm"], self.meta["se"] = audio.bgm_on, audio.se_on
            plat.save_meta(self.meta)
        if view.manage.to_title:
            plat.save(game.to_dict())
            return self._show_title()

        for _ in range(view.speed):
            month_changed = game.step()
            view.on_events(game.events)
            for event in game.events:
                self._sound_for(event)
            if game.rank < self.meta["best_rank"]:
                self.meta["best_rank"] = game.rank
                plat.save_meta(self.meta)
            if month_changed:
                plat.save(game.to_dict())
                if game.bankrupt:
                    view.show_game_over()
                    audio.play("over")
                    break

    def _sound_for(self, event):
        kind = event[0]
        if kind == "rank":
            old, new = event[1], event[2]
            if new != old:
                audio.play("rank_up" if new < old else "rank_down")
        elif kind == "judging":
            audio.play("win" if self.game.judgments[event[3]]["hats"] else "goal")
        elif kind in _EVENT_SOUNDS:
            audio.play(_EVENT_SOUNDS[kind])

    def draw(self):
        self.scene.draw()
        if self.waiting:
            tw = self.font.text_width(t.RESUME)
            x, y = (self.w - tw) // 2, const.CORE_H // 2 - 6
            pyxel.rect(x - 10, y - 8, tw + 20, 27, const.BLACK)
            pyxel.rectb(x - 10, y - 8, tw + 20, 27, const.YELLOW)
            pyxel.text(x, y, t.RESUME, const.WHITE, self.font)
