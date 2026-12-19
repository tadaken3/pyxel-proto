"""起動と毎フレームの進行。画面（タイトル / 立地えらび / 店）を切り替え、sim を進める。"""

import pyxel

import audio
import const
import device as plat
import text_ja as t
from sim.game import Game
from view import gfx, palette
from view.main_view import MainView
from sim import achievements, archive, goals, location, rating_ask
from view.achievements import Achievements
from view.licenses import Licenses
from view.memories import Memories
from view.naming import Naming
from view.select import Select
from view.slots import Slots
from view.title import Title

# sim のできごと → 効果音
_EVENT_SOUNDS = {"pay": "pay", "totonou": "totonou", "goal": "goal", "win": "win", "viral": "goal", "sameshi_stage": "goal",
                 "business": "build", "quit": "error", "breakdown": "error", "stove": "error", "noise": "error", "rival": "error", "worn": "error", "ending": "win"}


class App:
    def __init__(self):
        self.w, h = plat.screen_size()       # 実際の画面（512×288 前後）
        self.ui_w = self.w // const.UI_SCALE  # 部品の座標での幅
        pyxel.init(self.w, h, title=t.GAME_TITLE, fps=const.FPS)
        pyxel.mouse(not plat.is_touch())  # 指で触る端末ではカーソルを出さない
        palette.setup()
        audio.setup()
        self.font = gfx.UIFont(pyxel.Font("assets/umplus_j12r.bdf"))
        self.small = pyxel.Font("assets/umplus_j10r.bdf")
        self.meta = plat.load_meta()
        self.meta.setdefault("achievements", [])
        self.meta.setdefault("review", [])
        self.review_pending = None  # 発表の画面を閉じたら、App Store の評価をお願いする場面
        self.slot = self.meta.get("slot", 0)  # いま遊んでいるセーブの枠
        self.from_slots = False               # 立地えらびに、枠えらびから来た（「もどる」の行き先）
        self.archive = plat.load_archive()  # 思い出: これまでに開いたお店の記録
        audio.bgm_on, audio.se_on = self.meta["bgm"], self.meta["se"]
        plat.set_keep_awake(self.meta.get("awake", False))
        self.game = None
        self.scene = None  # Title / Select / MainView のどれか
        self.waiting = False  # アプリが裏から戻った。タップされるまで止めておく
        self.press = None     # メイン画面で指を置いた点（離したときにタップ、なぞったら絵を動かす）
        self.last = None
        self.dragging = False
        self.hold = 0         # 指を置いたまま動かしていないフレーム数（長押しで部屋を持ち上げる）
        self.moving = False
        self._show_title()
        print(f"[sauna] start screen={self.w}x{h} best_rank={self.meta['best_rank']}")
        pyxel.run(self.update, self.draw)

    # --- 画面の切り替え -----------------------------------------------
    def _saved_game(self, slot=None):
        """その枠（なければ、いまの枠）のセーブ。ない・壊れている・倒産したあとなら None。"""
        game = Game.from_dict(plat.load(plat.slot_key(self.slot if slot is None else slot)))
        return game if game is not None and not game.bankrupt else None

    def _save(self, game):
        plat.save(game.to_dict(), plat.slot_key(self.slot))

    def _use_slot(self, slot):
        """これから遊ぶ枠を決めて、覚えておく（次の「つづきから」はこの枠）。"""
        self.slot = slot
        if self.meta.get("slot") != slot:
            self.meta["slot"] = slot
            plat.save_meta(self.meta)

    def _show_slots(self):
        """お店をえらぶ画面（セーブの枠 3 つ）。"""
        self.game = None
        entries = []
        for slot in range(plat.SLOTS):
            game = self._saved_game(slot)
            try:
                entries.append(archive.entry(game) if game is not None else None)
            except Exception:  # 記録が作れないセーブは、あいた枠として見せない（上書きさせない）
                entries.append({"name": "?"})
        self.scene = Slots(self.ui_w, self.font, entries, self.slot)

    def _show_title(self):
        self.game = None
        self.from_slots = False
        saved = self._saved_game()
        if saved is None:  # さいごに遊んだ枠が空なら、セーブのある枠をさがす
            for slot in range(plat.SLOTS):
                saved = self._saved_game(slot)
                if saved is not None:
                    self.slot = slot
                    break
        shop = None
        if saved is not None:  # 表題欄に、自分のお店の名前と、いちばん熱いサウナ室と水風呂の温度
            from view.iso import store_name
            warm = [r["temp"] for r in saved.rooms if r["temp"] is not None]
            shop = (store_name(saved), max(warm, default=saved.sauna_temp), saved.water_temp)
        self.scene = Title(self.ui_w, self.font, saved is not None, shop)

    def _show_select(self):
        self.game = None
        cleared = self.meta["cleared"]
        if plat.is_dev():  # 開発用のビルド（TestFlight）: どのステージも最初から選べる（記録は書きかえない）
            cleared = list(location.ORDER)
        self.scene = Select(self.ui_w, self.font, self.meta["best_rank"], cleared)

    def _play(self, game, new=False):
        self.game = game
        self.scene = MainView(game, self.w, self.font, self.small)
        progress = self.meta.get("tutorial")
        first = game.location == location.ORDER[0]  # 研修は、最初から選べるステージ（都心）の店でだけ聞く
        if new and first and (progress != "done" or plat.is_dev()):  # はじめての開店（開発用のビルドでは都心で毎回）
            self.scene.start_tutorial(0)
        elif type(progress) is int and progress > 0:  # 研修の途中でアプリを閉じた: その章から
            self.scene.start_tutorial(progress)
        elif new and not first:  # 2 つめからの店: 開店前に、間取りをタダで直せる
            game.preopen = True
            self.scene.flash(t.MSG_PREOPEN, 300)

    def _note_tutorial(self, view):
        """研修の進み具合を meta に残す（途中で閉じても、次はその章から）。"""
        tut = view.tutorial
        if tut is None:
            return
        progress = "done" if tut.done else tut.index
        if self.meta.get("tutorial") != progress and not (self.meta.get("tutorial") == "done" and not tut.done):
            self.meta["tutorial"] = progress
            plat.save_meta(self.meta)
        if tut.done:
            view.tutorial = None

    # --- 毎フレーム ---------------------------------------------------
    def update(self):
        tapped = pyxel.btnp(pyxel.MOUSE_BUTTON_LEFT)
        if plat.took_hidden():  # アプリが裏に回っていた
            if self.game is not None:
                self._save(self.game)
            self.waiting = True
            return
        if self.waiting:  # このタップで音も鳴らし直される（index.html）
            self.waiting = not tapped
            return
        audio.update_bgm()
        if self.game is not None and pyxel.frame_count % const.AUTOSAVE_FRAMES == 0:
            self._save(self.game)
        if tapped:
            audio.play("tap")
        px, py = pyxel.mouse_x, pyxel.mouse_y  # 実際の画面の座標
        ux, uy = px // const.UI_SCALE, py // const.UI_SCALE  # 部品の座標（タイトル・立地えらび）
        scene = self.scene

        if isinstance(scene, Title):
            choice = scene.tap(ux, uy) if tapped else None
            if choice == "licenses":
                self.scene = Licenses(self.ui_w, self.font, self.small)
            elif choice == "memories":
                live = [g.store_id for g in map(self._saved_game, range(plat.SLOTS)) if g is not None]
                self.scene = Memories(self.ui_w, self.w, self.font, self.small, self.archive, live)
            elif choice == "achievements":
                self.scene = Achievements(self.ui_w, self.font, self.meta["achievements"])
            elif choice == "continue":  # さいごに遊んだ枠のつづき
                self._use_slot(self.slot)
                self._play(self._saved_game())
            elif choice == "new":
                if scene.has_save:  # セーブがある: 枠をえらぶ（つづける・あいた枠ではじめる・閉店する）
                    self._show_slots()
                else:               # はじめて: 1 つめの枠で、そのまま立地えらびへ
                    self.slot = 0
                    self._show_select()
        elif isinstance(scene, Slots):
            choice = scene.tap(ux, uy) if tapped else None
            if choice == "back":
                self._show_title()
            elif choice:
                kind, slot = choice
                saved = self._saved_game(slot)
                if kind == "play" and saved is not None:
                    audio.play("ok")
                    self._use_slot(slot)
                    self._play(saved)
                elif kind == "new" and saved is None:  # あいた枠で新しい店（ほかの枠は消えない）
                    self.slot = slot
                    self.from_slots = True
                    self._show_select()
                elif kind == "erase":  # 閉店: 思い出に残して、枠をあける
                    if saved is not None:
                        self._record(saved, closed=True)
                    plat.clear_save(slot)
                    self._show_slots()
        elif isinstance(scene, Select):
            location = scene.tap(ux, uy) if tapped else None
            if location == "back":  # やめる: 来た画面へ（セーブはそのまま）
                if self.from_slots:
                    self._show_slots()
                else:
                    self._show_title()
            elif location:  # 開店の前に、お店の名前を決める
                audio.play("ok")
                game = Game(location=location)
                game.guided = goals.first_shop(location, self.meta["cleared"], self.meta.get("guide"))  # はじめての店だけ、できることを少しずつ開く
                self.scene = Naming(self.ui_w, self.font, game)
        elif isinstance(scene, Memories):
            closed = tapped and scene.tap(ux, uy)
            if scene.changed:  # 思い出を消した: すぐ保存する
                scene.changed = False
                self.archive = list(scene.entries)
                plat.save_archive(self.archive)
            if closed:
                self._show_title()
        elif isinstance(scene, Achievements):
            if tapped and scene.tap(ux, uy):  # 閉じたら、もとの画面へ
                if scene.back is not None:
                    self.scene = scene.back
                else:
                    self._show_title()
        elif isinstance(scene, Licenses):
            scene.hold(pyxel.btn(pyxel.MOUSE_BUTTON_LEFT), py)
            if tapped and scene.tap(ux, uy):  # 閉じたら、もとの画面へ
                if scene.back is not None:
                    self.scene = scene.back
                else:
                    self._show_title()
        elif isinstance(scene, Naming):
            done = scene.tap(ux, uy) if tapped else None
            if done == "back":  # 立地えらびへ（まだ何も消していない）
                self._show_select()
            elif done:
                audio.play("ok")
                old = self._saved_game()  # あいた枠にしか作らないが、念のため: 残っていたら閉店にして思い出へ
                if old is not None:
                    self._record(old, closed=True)
                self._use_slot(self.slot)
                self._play(scene.game, new=True)
                self._save(self.game)
                self._record(self.game)
        else:
            self._update_play(tapped, px, py)

    def _touch(self, view, tapped, px, py):
        """メイン画面の指: 置いて離したらタップ、なぞったら（拡大しているとき）絵を動かす。

        タップは離したときに、置いた点で行う。離したことを取りこぼしても、押していなければ離したとみなす。
        """
        pinch = plat.pinch()
        if pinch is not None:  # 2 本指: 拡大・縮小（タップ・なぞり・長押しはやめる）
            if self.moving:
                view.moving = None
            self.press, self.moving, self.dragging = None, False, False
            view.pinch(*pinch)
            return None
        view.pinch_end()
        down = pyxel.btn(pyxel.MOUSE_BUTTON_LEFT)
        if tapped:
            self.press, self.last, self.dragging = (px, py), (px, py), False
            self.hold, self.moving = 0, view.moving is not None  # カードから持ち上げてあれば、そのまま動かす
            return None
        if self.press is None:
            return None
        if down:
            sx, sy = self.press
            if self.moving:  # 持ち上げた部屋を指の下へ
                view.drag_move(px, py)
            elif not self.dragging and (px - sx) ** 2 + (py - sy) ** 2 > const.DRAG_START ** 2:
                self.dragging = view.can_pan(sx, sy)
                if not self.dragging:
                    self.hold = -10 ** 6  # なぞったので長押しにはしない
            elif not self.dragging:
                self.hold += 1
                if self.hold >= const.LONG_PRESS and view.begin_move(sx, sy):
                    self.moving = True
                    audio.play("tap")
            if self.dragging:
                view.pan(px - self.last[0], py - self.last[1])
            self.last = (px, py)
            return None
        press, self.press = self.press, None
        if self.moving:
            self.moving = False
            view.end_move()
            return None
        return None if self.dragging else view.tap(*press)

    def _update_play(self, tapped, px, py):
        view, game = self.scene, self.game
        if self._touch(view, tapped, px, py) == "restart":
            plat.clear_save(self.slot)  # 倒産: その枠をあけて、同じ枠でやり直す
            self.from_slots = False
            return self._show_select()
        self._note_tutorial(view)
        if not self.meta.get("guide") and goals.graduated(game):  # ぜんぶの機能を開いた: 次の店からは案内をつけない
            self.meta["guide"] = True
            plat.save_meta(self.meta)
        if game.action_events:  # 建設などの操作で起きたこと。時間が止まっていても、その場で知らせる
            view.on_events(game.action_events)
            for event in game.action_events:
                self._sound_for(event)
            game.action_events.clear()
        if view.manage.sound_changed:
            view.manage.sound_changed = False
            self.meta["bgm"], self.meta["se"], self.meta["awake"] = audio.bgm_on, audio.se_on, plat.awake_on
            plat.save_meta(self.meta)
        if view.manage.show_achievements:  # 経営 → その他 → 実績
            view.manage.show_achievements = False
            self.scene = Achievements(self.ui_w, self.font, self.meta["achievements"], back=view)
            return
        if view.manage.show_licenses:  # 経営 → その他 → ライセンス。閉じたらお店にもどる
            view.manage.show_licenses = False
            self.scene = Licenses(self.ui_w, self.font, self.small, back=view)
            return
        if view.manage.to_title:
            self.review_pending = None
            self._save(game)
            return self._show_title()

        if self.review_pending and not view.overlay and not view.overlay_queue:  # 発表を見終わった
            if not game.bankrupt:
                self.meta["review"].append(self.review_pending)
                plat.save_meta(self.meta)
                plat.request_review()
            self.review_pending = None

        steps = 0 if view.menu_open() else view.speed  # メニューを開いている間は時間を止める（落ちついて決められる）
        for _ in range(steps):
            month_changed = game.step()
            view.on_events(game.events)
            for event in game.events:
                self._sound_for(event)
            if game.rank < self.meta["best_rank"]:
                self.meta["best_rank"] = game.rank
                plat.save_meta(self.meta)
            self._note_awards(game)
            judged = any(e[0] == "judging" for e in game.events)
            if judged and not self.review_pending:
                self.review_pending = rating_ask.moment(game.judgments[-1], self.meta["review"])
            if month_changed or judged:  # 実績: 毎月と、発表の直後（しばりは発表のときの姿で）
                new = achievements.check(game, judged) - set(self.meta["achievements"])
                if new:
                    self.meta["achievements"] = [k for k in achievements.KEYS if k in new | set(self.meta["achievements"])]
                    plat.save_meta(self.meta)
                    for key in achievements.KEYS:
                        if key in new:
                            view.flash(t.MSG_ACHIEVEMENT.format(name=t.ACHIEVEMENTS[key][0]), 180)
                    view.celebrate(70)
            if month_changed:
                self._save(game)
                self._record(game)  # 思い出も毎月書き直す
                if game.bankrupt:
                    view.show_game_over()
                    audio.play("over")
                    break

    def _record(self, game, closed=False):
        """思い出（これまでのお店の記録）に、このお店をいまの姿で残す。"""
        try:
            self.archive = archive.merge(self.archive, archive.entry(game, closed))
        except Exception:  # 記録に失敗しても、遊びは止めない
            return
        plat.save_archive(self.archive)

    def _note_awards(self, game):
        """ムシュランでハットか部門賞を取ったら、そのステージを「受賞した」として残す（次のステージが開く）。"""
        for kind, _, _, index in game.events:
            if kind != "judging" or game.location in self.meta["cleared"]:
                continue
            result = game.judgments[index]
            if result["hats"] or result["awards"] or result.get("selected"):
                self.meta["cleared"].append(game.location)
                plat.save_meta(self.meta)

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
            x, y = (self.ui_w - tw) // 2, const.CORE_H // 2 - 6
            gfx.rect(x - 10, y - 8, tw + 20, 27, const.BLACK)
            gfx.rectb(x - 10, y - 8, tw + 20, 27, const.YELLOW)
            gfx.text(x, y, t.RESUME, const.WHITE, self.font)
