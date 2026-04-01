from __future__ import annotations

import json
import math
import os
import sys
import ctypes
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple, Optional, Any

from PyQt5 import QtCore, QtGui, QtWidgets


user32 = ctypes.windll.user32
VK_INSERT = 45
VK_LBUTTON = 1

WS_EX_LAYERED = 0x80000
WS_EX_TRANSPARENT = 0x20
WS_EX_TOPMOST = 0x00000008
GWL_EXSTYLE = -20

# Igual que menu.py (draw_menu)
THEME: Dict[str, Tuple[int, int, int]] = {
    "bg": (12, 12, 16),
    "panel": (18, 18, 24),
    "panel_2": (22, 22, 30),
    "header": (26, 26, 36),
    "footer": (16, 16, 22),
    "border": (70, 70, 95),
    "divider": (28, 28, 40),
    "accent": (180, 40, 40),
    "accent_2": (200, 70, 70),
    "hover": (50, 50, 70),
    "active": (62, 62, 92),
    "text": (245, 245, 245),
    "muted": (175, 175, 190),
    "dim": (140, 140, 155),
    "btn_bg": (24, 24, 32),
    "btn_bg_hover": (40, 40, 58),
    "btn_bg_on": (70, 40, 60),
}

HEADER_H = 24
SIDEBAR_W = 145
FOOTER_H = 32
MENU_W = 540
MENU_H = 560
BTN_COLS = 2
BTN_H = 26
BTN_V_SPACING = 4
BTN_H_SPACING = 10
BTN_INNER_MARGIN = 8

DOUBLE_CLICK_MS = 350

# Sliders aimbot (mismo esquema que menu._AIMBOT_SLIDERS; sin magic bullet en plantilla)
_AIMBOT_SLIDERS: List[Dict[str, Any]] = [
    {"label": "Aimbot FOV", "attr": "aimbot_fov", "min": 50.0, "max": 800.0, "step": 10.0},
    {"label": "Aimbot Smooth", "attr": "aimbot_smooth", "min": 5.0, "max": 10.0, "step": 0.01},
    {"label": "Mouse Aim Max Dist (m)", "attr": "mouse_aim_max_distance", "min": 50.0, "max": 1000.0, "step": 10.0},
]

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "single_overlay_config.json")


def _smooth_rating_label(v: float, min_v: float, max_v: float) -> str:
    if max_v <= min_v:
        return "Balanced"
    t = (v - min_v) / (max_v - min_v)
    if t <= 0.2:
        return "Ragey"
    if t <= 0.4:
        return "Fast"
    if t <= 0.7:
        return "Balanced"
    return "Legit"


@dataclass
class OverlayConfig:
    esp_enabled: bool = True
    draw_players: bool = True
    draw_zombies: bool = True
    draw_player_box: bool = True
    draw_zombie_box: bool = True
    draw_player_text: bool = True
    draw_zombie_text: bool = True
    crosshair_enabled: bool = True

    draw_items: bool = True
    draw_item_distance: bool = True
    item_max_distance: float = 400.0
    draw_items_weapon: bool = True
    draw_items_ammo: bool = True
    draw_items_magazine: bool = True
    draw_items_food: bool = True
    draw_items_drink: bool = True
    draw_items_medical: bool = True
    draw_items_tool: bool = True
    draw_items_crafting: bool = True
    draw_items_clothing: bool = True
    draw_items_backpack: bool = True
    draw_items_attachment: bool = True
    draw_items_explosive: bool = True
    draw_items_vehicle: bool = True
    draw_items_container: bool = True
    draw_items_misc: bool = True

    aimbot_enabled: bool = False
    aimbot_players: bool = True
    aimbot_zombies: bool = True
    aimbot_draw_fov: bool = True
    aimbot_fov: float = 250.0
    aimbot_smooth: float = 8.0
    mouse_aim_max_distance: float = 400.0

    def save(self) -> None:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(asdict(self), f, indent=2)


def load_config() -> OverlayConfig:
    if not os.path.exists(CONFIG_PATH):
        cfg = OverlayConfig()
        cfg.save()
        return cfg
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        cfg = OverlayConfig()
        for k, v in data.items():
            if hasattr(cfg, k):
                setattr(cfg, k, v)
        return cfg
    except Exception:
        return OverlayConfig()


def _clamp255(v: int) -> int:
    try:
        return 0 if v < 0 else 255 if v > 255 else int(v)
    except Exception:
        return 255


def _fill_rect(p: QtGui.QPainter, x: int, y: int, w: int, h: int, rgb: Tuple[int, int, int]) -> None:
    r, g, b = map(_clamp255, rgb)
    p.fillRect(QtCore.QRect(int(x), int(y), int(w), int(h)), QtGui.QColor(r, g, b))


def _box(p: QtGui.QPainter, x: int, y: int, w: int, h: int, rgb: Tuple[int, int, int]) -> None:
    r, g, b = map(_clamp255, rgb)
    pen = QtGui.QPen(QtGui.QColor(r, g, b), 1)
    old = p.pen()
    p.setPen(pen)
    p.setBrush(QtCore.Qt.NoBrush)
    p.drawRect(int(x), int(y), int(w), int(h))
    p.setPen(old)


def _shadow(p: QtGui.QPainter, x: int, y: int, w: int, h: int, layers: int = 3) -> None:
    for i in range(layers, 0, -1):
        off = i
        shade = 6 + (layers - i) * 3
        _fill_rect(p, x + off, y + off, w, h, (shade, shade, shade))


def _draw_text(
    p: QtGui.QPainter,
    x: int,
    y: int,
    text: str,
    r: int,
    g: int,
    b: int,
) -> None:
    p.setPen(QtGui.QColor(_clamp255(r), _clamp255(g), _clamp255(b)))
    p.drawText(int(x), int(y), text)


# Orden y etiquetas alineadas con menu._MENU_OPTIONS (solo grupos ESP / Items / Aimbot)
TAB_ITEMS: Dict[str, List[Dict[str, str]]] = {
    "ESP": [
        {"label": "ESP MASTER", "attr": "esp_enabled"},
        {"label": "Player ESP", "attr": "draw_players"},
        {"label": "   Player Name", "attr": "draw_player_text"},
        {"label": "   Player Box", "attr": "draw_player_box"},
        {"label": "Zombie ESP", "attr": "draw_zombies"},
        {"label": "   Zombie Name", "attr": "draw_zombie_text"},
        {"label": "   Zombie Box", "attr": "draw_zombie_box"},
        {"label": "Crosshair", "attr": "crosshair_enabled"},
    ],
    "Items": [
        {"label": "Item ESP (All)", "attr": "draw_items"},
        {"label": "Item Distance ESP", "attr": "draw_item_distance"},
        {"label": "Weapons", "attr": "draw_items_weapon"},
        {"label": "Ammo", "attr": "draw_items_ammo"},
        {"label": "Magazines", "attr": "draw_items_magazine"},
        {"label": "Food", "attr": "draw_items_food"},
        {"label": "Drink", "attr": "draw_items_drink"},
        {"label": "Medical", "attr": "draw_items_medical"},
        {"label": "Tools", "attr": "draw_items_tool"},
        {"label": "Crafting / Base", "attr": "draw_items_crafting"},
        {"label": "Clothing", "attr": "draw_items_clothing"},
        {"label": "Backpacks", "attr": "draw_items_backpack"},
        {"label": "Attachments", "attr": "draw_items_attachment"},
        {"label": "Explosives", "attr": "draw_items_explosive"},
        {"label": "Vehicle Parts", "attr": "draw_items_vehicle"},
        {"label": "Containers", "attr": "draw_items_container"},
        {"label": "Misc Items", "attr": "draw_items_misc"},
    ],
    "Aimbot": [
        {"label": "Mouse Aimbot", "attr": "aimbot_enabled"},
        {"label": "Aim at Players", "attr": "aimbot_players"},
        {"label": "Aim at Zombies", "attr": "aimbot_zombies"},
        {"label": "Draw FOV Circle", "attr": "aimbot_draw_fov"},
    ],
}

TABS_ORDER = ["ESP", "Items", "Aimbot"]

ESP_PLAYER_CHILDREN = frozenset(
    {"draw_player_text", "draw_player_box", "draw_player_skeleton", "draw_player_head_cross"}
)
ESP_ZOMBIE_CHILDREN = frozenset(
    {"draw_zombie_text", "draw_zombie_box", "draw_zombie_skeleton", "draw_zombie_head_cross"}
)


def _compute_esp_item_rects(
    items: List[Dict[str, str]], content_x: int, content_y: int, content_w: int
) -> List[Tuple[int, int, int, int]]:
    """Copia de menu._compute_esp_item_rects con tuplas hijas acotadas a los attrs del template."""
    x0 = int(content_x + BTN_INNER_MARGIN)
    y0 = int(content_y + 34)
    full_w = int(content_w - 2 * BTN_INNER_MARGIN)
    rects: List[Tuple[int, int, int, int]] = [(0, 0, 0, 0)] * len(items)
    idx_by_attr: Dict[str, int] = {}
    for i, opt in enumerate(items):
        a = opt.get("attr", "")
        if a:
            idx_by_attr[a] = i

    def _place_full(attr: str, cur_y: int) -> int:
        i = idx_by_attr.get(attr, -1)
        if i >= 0:
            rects[i] = (x0, cur_y, full_w, BTN_H)
            return cur_y + BTN_H + BTN_V_SPACING
        return cur_y

    def _place_children(attrs: Tuple[str, ...], cur_y: int) -> int:
        child_indices = [idx_by_attr.get(a, -1) for a in attrs]
        child_indices = [i for i in child_indices if i >= 0]
        if not child_indices:
            return cur_y
        indent = 18
        child_x0 = x0 + indent
        child_w = int((full_w - indent - BTN_H_SPACING) / 2)
        child_h = int(BTN_H * 0.8)
        for j, i in enumerate(child_indices):
            col = j % 2
            row = j // 2
            bx = child_x0 + col * (child_w + BTN_H_SPACING)
            by = cur_y + row * (child_h + BTN_V_SPACING)
            rects[i] = (bx, by, child_w, child_h)
        rows = int(math.ceil(len(child_indices) / 2.0))
        return cur_y + rows * (child_h + BTN_V_SPACING)

    cy = y0
    cy = _place_full("esp_enabled", cy)
    cy = _place_full("draw_players", cy)
    cy = _place_children(
        (
            "draw_player_text",
            "draw_player_box",
            "draw_player_skeleton",
            "draw_player_head_cross",
            "draw_player_distance",
            "draw_player_corpses",
        ),
        cy,
    )
    cy = _place_full("draw_zombies", cy)
    cy = _place_children(
        (
            "draw_zombie_text",
            "draw_zombie_box",
            "draw_zombie_skeleton",
            "draw_zombie_head_cross",
            "draw_zombie_distance",
            "draw_zombie_corpses",
        ),
        cy,
    )
    remaining: List[int] = []
    for i, opt in enumerate(items):
        if rects[i] != (0, 0, 0, 0):
            continue
        remaining.append(i)
    cols = 2
    if remaining:
        inner_w = full_w
        card_w = int((inner_w - BTN_H_SPACING * (cols - 1)) / cols)
        card_h = BTN_H
        for k, i in enumerate(remaining):
            row = k // cols
            col = k % cols
            bx = x0 + col * (card_w + BTN_H_SPACING)
            by = cy + row * (card_h + BTN_V_SPACING)
            rects[i] = (bx, by, card_w, card_h)
    for i in range(len(rects)):
        if rects[i] == (0, 0, 0, 0):
            rects[i] = (x0, cy, full_w, BTN_H)
            cy += BTN_H + BTN_V_SPACING
    return rects


class OverlayWindow(QtWidgets.QWidget):
    def __init__(self, cfg: OverlayConfig) -> None:
        super().__init__()
        self.cfg = cfg
        self.menu_open = True
        self.active_tab = 0
        self.menu_x = 40
        self.menu_y = 60
        self.menu_collapsed = False
        self._dragging = False
        self._drag_off_x = 0
        self._drag_off_y = 0
        self._prev_mouse_down = False
        self._last_header_click_ms = 0
        self.sidebar_hover: Optional[int] = None
        self.hover_row: Optional[int] = None
        self.exit_hover = False
        self._slider_dragging: Optional[str] = None
        self._hwnd: Optional[int] = None

        self.setWindowFlags(
            QtCore.Qt.FramelessWindowHint
            | QtCore.Qt.WindowStaysOnTopHint
            | QtCore.Qt.Tool
        )
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground, True)

        geo = QtWidgets.QApplication.primaryScreen().geometry()
        self.setGeometry(geo)

        self.text_font = QtGui.QFont("Arial", 7)
        self.text_font.setBold(False)

        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

    def showEvent(self, event: QtGui.QShowEvent) -> None:
        super().showEvent(event)
        try:
            hwnd = int(self.winId())
            self._hwnd = hwnd
            ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            ex |= WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex)
        except Exception:
            pass

    def _pressed(self, vk: int) -> bool:
        try:
            return user32.GetAsyncKeyState(vk) & 1 != 0
        except Exception:
            return False

    def _mouse_down(self) -> bool:
        try:
            return user32.GetAsyncKeyState(VK_LBUTTON) & 32768 != 0
        except Exception:
            return False

    def _mouse_clicked(self) -> bool:
        down = self._mouse_down()
        clicked = (not down) and self._prev_mouse_down
        self._prev_mouse_down = down
        return clicked

    def _mouse_pos(self) -> Tuple[int, int]:
        pos = QtGui.QCursor.pos()
        return pos.x(), pos.y()

    def _clamp_menu(self, x: int, y: int) -> Tuple[int, int]:
        sw = self.width()
        sh = self.height()
        w, h = MENU_W, MENU_H
        x = max(0, min(int(x), max(0, sw - w)))
        y = max(0, min(int(y), max(0, sh - h)))
        return x, y

    def _tick(self) -> None:
        if self._pressed(VK_INSERT):
            self.menu_open = not self.menu_open
        self._process_input()
        self.update()

    def _process_input(self) -> None:
        cfg = self.cfg
        self.exit_hover = False
        self.sidebar_hover = None
        self.hover_row = None

        if not self.menu_open:
            self._dragging = False
            self._slider_dragging = None
            self.menu_collapsed = False
            return

        mx, my = self._mouse_pos()
        x, y = int(self.menu_x), int(self.menu_y)
        w, h = MENU_W, MENU_H
        header_h = HEADER_H
        sidebar_w = SIDEBAR_W
        footer_h = FOOTER_H

        header_hover = x <= mx <= x + w and y <= my <= y + header_h
        if header_hover and self._mouse_clicked():
            try:
                now_ms = int(QtCore.QDateTime.currentMSecsSinceEpoch())
            except Exception:
                now_ms = self._last_header_click_ms or 0
            if self._last_header_click_ms and now_ms - self._last_header_click_ms <= DOUBLE_CLICK_MS:
                self.menu_collapsed = not self.menu_collapsed
                self._last_header_click_ms = 0
            else:
                self._last_header_click_ms = now_ms

        if header_hover and self._mouse_down() and not self._dragging:
            self._dragging = True
            self._drag_off_x = mx - x
            self._drag_off_y = my - y

        if self._dragging:
            if self._mouse_down():
                nx = mx - self._drag_off_x
                ny = my - self._drag_off_y
                self.menu_x, self.menu_y = self._clamp_menu(nx, ny)
                return
            self._dragging = False

        if self.menu_collapsed:
            self._slider_dragging = None
            return

        tab_top = y + header_h + 10
        tab_row_h = 24
        for i, _name in enumerate(TABS_ORDER):
            ty = tab_top + i * tab_row_h
            if x + 8 <= mx <= x + sidebar_w - 8 and ty <= my <= ty + tab_row_h:
                self.sidebar_hover = i
                if self._mouse_clicked():
                    self.active_tab = i
                return

        content_x = x + sidebar_w + 10
        content_y = y + header_h + 10
        content_w = w - sidebar_w - 20
        footer_y = y + h - footer_h
        tab_name = TABS_ORDER[self.active_tab]
        items = TAB_ITEMS[tab_name]
        btn_cols_local = BTN_COLS if BTN_COLS > 0 else 1
        inner_w = content_w - 2 * BTN_INNER_MARGIN
        card_w = int((inner_w - BTN_H_SPACING * (btn_cols_local - 1)) / btn_cols_local)
        card_h = BTN_H
        grid_x0 = content_x + BTN_INNER_MARGIN
        grid_y0 = content_y + 34

        esp_rects: Optional[List[Tuple[int, int, int, int]]] = None
        if tab_name == "ESP":
            esp_rects = _compute_esp_item_rects(items, content_x, content_y, content_w)

        for idx, opt in enumerate(items):
            if tab_name == "ESP" and esp_rects is not None:
                bx, by, bw, bh = esp_rects[idx]
            else:
                row_idx = idx // btn_cols_local
                col_idx = idx % btn_cols_local
                bx = grid_x0 + col_idx * (card_w + BTN_H_SPACING)
                by = grid_y0 + row_idx * (card_h + BTN_V_SPACING)
                bw, bh = card_w, card_h
            if bx <= mx <= bx + bw and by <= my <= by + bh:
                self.hover_row = idx
                attr = opt["attr"]
                if self._mouse_clicked():
                    cur = bool(getattr(cfg, attr, False))
                    new_val = not cur
                    setattr(cfg, attr, new_val)
                    if attr == "aimbot_enabled" and not new_val:
                        self._slider_dragging = None
                    try:
                        cfg.save()
                    except Exception:
                        pass
                break

        aimbot_on = bool(getattr(cfg, "aimbot_enabled", False))
        if tab_name == "Aimbot":
            rows = (len(items) + btn_cols_local - 1) // btn_cols_local if items else 0
            if rows > 0:
                cards_bottom = grid_y0 + rows * (card_h + BTN_V_SPACING) - BTN_V_SPACING
            else:
                cards_bottom = grid_y0
            slider_y = cards_bottom + 28
            for s in _AIMBOT_SLIDERS:
                sx = content_x + 14
                sy = slider_y
                sw = content_w - 28
                sh = 18
                inside_slider = sx <= mx <= sx + sw and sy <= my <= sy + sh
                if inside_slider and self._mouse_down():
                    self._slider_dragging = s["attr"]
                if not self._mouse_down() and self._slider_dragging == s["attr"]:
                    self._slider_dragging = None
                if self._slider_dragging == s["attr"] and sw > 0:
                    t = (mx - sx) / float(sw)
                    t = max(0.0, min(1.0, t))
                    value = s["min"] + t * (s["max"] - s["min"])
                    value = round(value / s["step"]) * s["step"]
                    setattr(cfg, s["attr"], float(value))
                    try:
                        cfg.save()
                    except Exception:
                        pass
                slider_y += 44
            if not aimbot_on and self._slider_dragging in {s["attr"] for s in _AIMBOT_SLIDERS}:
                self._slider_dragging = None

        if tab_name == "Items":
            rows = (len(items) + btn_cols_local - 1) // btn_cols_local if items else 0
            if rows > 0:
                cards_bottom = grid_y0 + rows * (card_h + BTN_V_SPACING) - BTN_V_SPACING
            else:
                cards_bottom = grid_y0
            slider_y = cards_bottom + 28
            sx = content_x + 14
            sy = slider_y
            sw = content_w - 28
            sh = 18
            inside_slider = sx <= mx <= sx + sw and sy <= my <= sy + sh
            if inside_slider and self._mouse_down():
                self._slider_dragging = "item_max_distance"
            if not self._mouse_down() and self._slider_dragging == "item_max_distance":
                self._slider_dragging = None
            if self._slider_dragging == "item_max_distance" and sw > 0:
                min_v = 0.0
                max_v = 2000.0
                t = (mx - sx) / float(sw)
                t = max(0.0, min(1.0, t))
                value = min_v + t * (max_v - min_v)
                value = round(value / 10.0) * 10.0
                try:
                    setattr(cfg, "item_max_distance", float(value))
                    cfg.save()
                except Exception:
                    pass

        exit_w, exit_h = 92, 26
        exit_x = x + w - exit_w - 12
        exit_y = footer_y + (footer_h - exit_h) // 2
        if exit_x <= mx <= exit_x + exit_w and exit_y <= my <= exit_y + exit_h:
            self.exit_hover = True
            if self._mouse_clicked():
                app = QtWidgets.QApplication.instance()
                if app is not None:
                    app.quit()
                else:
                    os._exit(0)

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing, True)
        p.setFont(self.text_font)

        p.setCompositionMode(QtGui.QPainter.CompositionMode_Source)
        p.fillRect(self.rect(), QtCore.Qt.transparent)
        p.setCompositionMode(QtGui.QPainter.CompositionMode_SourceOver)

        cfg = self.cfg
        x, y = int(self.menu_x), int(self.menu_y)

        # Demo overlay: crosshair + FOV
        if cfg.crosshair_enabled:
            cx = self.width() // 2
            cy = self.height() // 2
            p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255), 1))
            p.drawLine(cx - 10, cy, cx + 10, cy)
            p.drawLine(cx, cy - 10, cx, cy + 10)

        if cfg.aimbot_draw_fov:
            cx = self.width() // 2
            cy = self.height() // 2
            r = int(max(1, min(800, float(cfg.aimbot_fov))))
            p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 120), 1))
            p.drawEllipse(cx - r, cy - r, r * 2, r * 2)

        if not self.menu_open:
            p.end()
            return

        w, h = MENU_W, MENU_H
        header_h = HEADER_H
        sidebar_w = SIDEBAR_W
        footer_h = FOOTER_H

        if self.menu_collapsed:
            h = header_h + 4

        _shadow(p, x, y, w, h, layers=3)
        _fill_rect(p, x, y, w, h, THEME["panel"])
        _box(p, x, y, w, h, THEME["border"])

        _fill_rect(p, x, y, w, header_h, THEME["header"])
        _fill_rect(p, x, y + header_h - 2, w, 2, THEME["accent"])
        _draw_text(p, x + 12, y + 10, "CristianHack", *THEME["text"])
        indicator = "▼" if self.menu_collapsed else "▲"
        _draw_text(p, x + w - 20, y + 8, indicator, *THEME["muted"])

        if self.menu_collapsed:
            p.end()
            return

        sidebar_h = h - header_h - footer_h
        _fill_rect(p, x, y + header_h, sidebar_w, sidebar_h, THEME["panel_2"])
        _fill_rect(p, x + sidebar_w - 1, y + header_h, 1, sidebar_h, THEME["divider"])

        tab_top = y + header_h + 10
        tab_row_h = 24
        for i, tab in enumerate(TABS_ORDER):
            ty = tab_top + i * tab_row_h
            if i == self.active_tab:
                _fill_rect(p, x + 8, ty, sidebar_w - 16, tab_row_h, THEME["active"])
                _fill_rect(p, x + 8, ty, 3, tab_row_h, THEME["accent"])
            elif self.sidebar_hover == i:
                _fill_rect(p, x + 8, ty, sidebar_w - 16, tab_row_h, THEME["hover"])
            col = THEME["text"] if i == self.active_tab else THEME["muted"]
            _draw_text(p, x + 18, ty + 6, tab, *col)

        content_x = x + sidebar_w + 10
        content_y = y + header_h + 10
        content_w = w - sidebar_w - 20
        content_h = h - header_h - footer_h - 14

        _fill_rect(p, content_x, content_y, content_w, content_h, THEME["bg"])
        _box(p, content_x, content_y, content_w, content_h, THEME["divider"])

        tab_name = TABS_ORDER[self.active_tab]
        items = TAB_ITEMS[tab_name]
        _draw_text(p, content_x + 12, content_y + 8, tab_name, *THEME["muted"])

        inner_w = content_w - 2 * BTN_INNER_MARGIN
        btn_cols_local = BTN_COLS if BTN_COLS > 0 else 1
        card_w = int((inner_w - BTN_H_SPACING * (btn_cols_local - 1)) / btn_cols_local)
        card_h = BTN_H
        grid_x0 = content_x + BTN_INNER_MARGIN
        grid_y0 = content_y + 34

        esp_rects: Optional[List[Tuple[int, int, int, int]]] = None
        if tab_name == "ESP":
            esp_rects = _compute_esp_item_rects(items, content_x, content_y, content_w)

        for idx, opt in enumerate(items):
            if tab_name == "ESP" and esp_rects is not None:
                bx, by, bw, bh = esp_rects[idx]
            else:
                row_idx = idx // btn_cols_local
                col_idx = idx % btn_cols_local
                bx = grid_x0 + col_idx * (card_w + BTN_H_SPACING)
                by = grid_y0 + row_idx * (card_h + BTN_V_SPACING)
                bw, bh = card_w, card_h

            attr = opt.get("attr", "")
            enabled = bool(getattr(cfg, attr, False))
            esp_player_children = ESP_PLAYER_CHILDREN
            esp_zombie_children = ESP_ZOMBIE_CHILDREN
            is_esp_child = tab_name == "ESP" and (attr in esp_player_children or attr in esp_zombie_children)

            if is_esp_child:
                base_color = THEME["panel_2"] if not enabled else THEME["active"]
            else:
                base_color = THEME["btn_bg_on"] if enabled else THEME["btn_bg"]

            if self.hover_row == idx:
                if is_esp_child:
                    base_color = THEME["hover"]
                elif enabled:
                    base_color = (
                        min(THEME["btn_bg_on"][0] + 20, 255),
                        min(THEME["btn_bg_on"][1] + 20, 255),
                        min(THEME["btn_bg_on"][2] + 20, 255),
                    )
                else:
                    base_color = THEME["btn_bg_hover"]

            _fill_rect(p, bx, by, bw, bh, base_color)
            _box(p, bx, by, bw, bh, THEME["divider"])
            if is_esp_child:
                strip_col = THEME["accent"] if enabled else THEME["divider"]
                _fill_rect(p, bx, by, 3, bh, strip_col)

            label_x = bx + (14 if is_esp_child else 8)
            _draw_text(p, label_x, by + 6, opt["label"].strip(), *THEME["text"])

            if tab_name == "Items" and attr in {
                "draw_items_weapon",
                "draw_items_ammo",
                "draw_items_magazine",
                "draw_items_food",
                "draw_items_drink",
                "draw_items_medical",
                "draw_items_tool",
                "draw_items_crafting",
                "draw_items_clothing",
                "draw_items_backpack",
                "draw_items_attachment",
                "draw_items_explosive",
                "draw_items_vehicle",
                "draw_items_container",
                "draw_items_misc",
            }:
                cat_colors: Dict[str, Tuple[int, int, int]] = {
                    "Weapon": (255, 120, 70),
                    "Ammo": (255, 220, 90),
                    "Magazine": (120, 230, 120),
                    "Food": (80, 200, 255),
                    "Drink": (255, 120, 160),
                    "Medical": (190, 140, 255),
                    "Tool": (130, 230, 230),
                    "Crafting": (255, 180, 100),
                    "Clothing": (200, 200, 255),
                    "Backpack": (180, 255, 140),
                    "Attachment": (255, 200, 120),
                    "Explosive": (255, 100, 100),
                    "Vehicle": (150, 200, 255),
                    "Container": (200, 180, 160),
                    "Misc": (200, 200, 200),
                }
                key = {
                    "draw_items_weapon": "Weapon",
                    "draw_items_ammo": "Ammo",
                    "draw_items_magazine": "Magazine",
                    "draw_items_food": "Food",
                    "draw_items_drink": "Drink",
                    "draw_items_medical": "Medical",
                    "draw_items_tool": "Tool",
                    "draw_items_crafting": "Crafting",
                    "draw_items_clothing": "Clothing",
                    "draw_items_backpack": "Backpack",
                    "draw_items_attachment": "Attachment",
                    "draw_items_explosive": "Explosive",
                    "draw_items_vehicle": "Vehicle",
                    "draw_items_container": "Container",
                    "draw_items_misc": "Misc",
                }.get(attr)
                if key and key in cat_colors:
                    chip_w, chip_h = 16, 10
                    chip_x = bx + bw - 64
                    chip_y = by + (bh - chip_h) // 2
                    _fill_rect(p, chip_x, chip_y, chip_w, chip_h, cat_colors[key])
                    _box(p, chip_x, chip_y, chip_w, chip_h, THEME["border"])

            state_str = "ON" if enabled else "OFF"
            state_col = THEME["accent_2"] if enabled else THEME["dim"]
            led_center_x = bx + bw - 12
            led_center_y = by + bh // 2
            led_radius = 4
            led_rect = QtCore.QRect(
                int(led_center_x - led_radius),
                int(led_center_y - led_radius),
                led_radius * 2,
                led_radius * 2,
            )
            led_col = THEME["accent"] if enabled else THEME["dim"]
            p.setPen(QtGui.QPen(QtGui.QColor(*THEME["border"]), 1))
            p.setBrush(QtGui.QColor(*led_col))
            p.drawEllipse(led_rect)
            state_y = int(led_center_y - 6)
            _draw_text(p, bx + bw - 40, state_y, state_str, *state_col)

        rows = (len(items) + btn_cols_local - 1) // btn_cols_local if items else 0
        if tab_name == "ESP" and esp_rects is not None:
            max_y = 0
            for r in esp_rects:
                max_y = max(max_y, r[1] + r[3])
            cards_bottom = max_y
        elif rows > 0:
            cards_bottom = grid_y0 + rows * (card_h + BTN_V_SPACING) - BTN_V_SPACING
        else:
            cards_bottom = grid_y0

        # Items: slider distancia (igual que draw_menu)
        if tab_name == "Items":
            slider_y = cards_bottom + 28
            max_slider_y = content_y + content_h - 40
            if slider_y > max_slider_y:
                slider_y = max_slider_y
            try:
                v = float(getattr(cfg, "item_max_distance", 400.0))
            except Exception:
                v = 400.0
            v = max(0.0, min(2000.0, v))
            setattr(cfg, "item_max_distance", float(v))
            _draw_text(p, content_x + 14, slider_y - 12, "Item Draw Distance", *THEME["text"])
            sx = content_x + 14
            sy = slider_y
            sw = content_w - 28
            sh = 18
            t = (v - 0.0) / 2000.0 if 2000.0 > 0 else 0.0
            t = max(0.0, min(1.0, t))
            track_y = sy + sh // 2 - 2
            track_h = 4
            track_bg = (30, 30, 44)
            _fill_rect(p, sx, track_y, sw, track_h, track_bg)
            filled_w = int(sw * t)
            if filled_w > 0:
                _fill_rect(p, sx, track_y, filled_w, track_h, THEME["accent"])
            _box(p, sx, track_y - 4, sw, track_h + 8, THEME["divider"])
            knob_x = sx + filled_w
            knob_r = 6
            knob_rect = QtCore.QRect(
                int(knob_x - knob_r), int(track_y + track_h // 2 - knob_r), int(knob_r * 2), int(knob_r * 2)
            )
            knob_col = THEME["accent_2"] if self._slider_dragging == "item_max_distance" else (220, 220, 230)
            p.setPen(QtGui.QPen(QtGui.QColor(*THEME["border"]), 1))
            p.setBrush(QtGui.QColor(*knob_col))
            p.drawEllipse(knob_rect)
            if v <= 0.0:
                value_text = "All (unlimited)"
            else:
                value_text = f"{int(v)} m"
            _draw_text(p, content_x + content_w - 200, sy - 10, value_text, *THEME["muted"])
            _draw_text(p, sx, track_y + track_h + 6, "0 = unlimited", *THEME["dim"])
            _draw_text(p, sx + sw - 120, track_y + track_h + 6, "Max 2000 m", *THEME["dim"])

        aimbot_on = bool(getattr(cfg, "aimbot_enabled", False))
        if tab_name == "Aimbot":
            slider_y = cards_bottom + 28
            max_slider_y = content_y + content_h - 40
            if slider_y > max_slider_y:
                slider_y = max_slider_y
            for s in _AIMBOT_SLIDERS:
                attr = s["attr"]
                min_v = float(s["min"])
                max_v = float(s["max"])
                try:
                    v = float(getattr(cfg, attr, min_v))
                except Exception:
                    v = min_v
                v = max(min_v, min(max_v, v))
                setattr(cfg, attr, float(v))
                if not aimbot_on and attr in {"aimbot_fov", "aimbot_smooth", "mouse_aim_max_distance"}:
                    pass
                _draw_text(p, content_x + 14, slider_y - 12, s["label"], *THEME["text"])
                sx = content_x + 14
                sy = slider_y
                sw = content_w - 28
                sh = 18
                t = (v - min_v) / (max_v - min_v) if max_v > min_v else 0.0
                t = max(0.0, min(1.0, t))
                track_y = sy + sh // 2 - 2
                track_h = 4
                track_bg = (30, 30, 44)
                _fill_rect(p, sx, track_y, sw, track_h, track_bg)
                filled_w = int(sw * t)
                if filled_w > 0:
                    _fill_rect(p, sx, track_y, filled_w, track_h, THEME["accent"])
                _box(p, sx, track_y - 4, sw, track_h + 8, THEME["divider"])
                knob_x = sx + filled_w
                knob_r = 6
                knob_rect = QtCore.QRect(
                    int(knob_x - knob_r), int(track_y + track_h // 2 - knob_r), int(knob_r * 2), int(knob_r * 2)
                )
                knob_col = THEME["accent_2"] if self._slider_dragging == attr else (220, 220, 230)
                if not aimbot_on:
                    knob_col = (120, 120, 130)
                p.setPen(QtGui.QPen(QtGui.QColor(*THEME["border"]), 1))
                p.setBrush(QtGui.QColor(*knob_col))
                p.drawEllipse(knob_rect)
                if attr == "aimbot_smooth":
                    value_text = f"{v:.2f}"
                    rating_text = _smooth_rating_label(v, min_v, max_v)
                    combined = f"{value_text} | {rating_text}"
                    _draw_text(p, content_x + content_w - 150, sy - 10, combined, *THEME["muted"])
                    _draw_text(p, sx, track_y + track_h + 6, "Fast", *THEME["dim"])
                    _draw_text(p, sx + sw - 52, track_y + track_h + 6, "Smooth", *THEME["dim"])
                elif attr == "aimbot_fov":
                    value_text = f"{int(v):d}"
                    _draw_text(
                        p,
                        content_x + content_w - 150,
                        sy - 10,
                        f"{value_text} radius",
                        *THEME["muted"],
                    )
                    _draw_text(p, sx, track_y + track_h + 6, "Small FOV", *THEME["dim"])
                    _draw_text(p, sx + sw - 80, track_y + track_h + 6, "Large FOV", *THEME["dim"])
                else:
                    value_text = f"{v:.2f}"
                    _draw_text(p, content_x + content_w - 150, sy - 10, value_text, *THEME["muted"])
                slider_y += 44

            _draw_text(
                p,
                content_x + 14,
                slider_y - 6,
                "Plantilla segura: sin lectura de memoria ni aim real.",
                *THEME["muted"],
            )

        fy = y + h - footer_h
        _fill_rect(p, x, fy, w, footer_h, THEME["footer"])
        _fill_rect(p, x, fy, w, 1, THEME["divider"])
        _draw_text(
            p,
            content_x + 8,
            fy + 12,
            "Click cards / drag sliders. Auto-saves.",
            *THEME["dim"],
        )

        exit_w, exit_h = 92, 26
        exit_x = x + w - exit_w - 12
        exit_y = fy + (footer_h - exit_h) // 2
        fill_rgb = THEME["accent_2"] if self.exit_hover else (135, 30, 30)
        _fill_rect(p, exit_x, exit_y, exit_w, exit_h, fill_rgb)
        _box(p, exit_x, exit_y, exit_w, exit_h, THEME["accent_2"])
        _draw_text(p, exit_x + 26, exit_y + 6, "EXIT", *THEME["text"])

        p.end()


def main() -> None:
    app = QtWidgets.QApplication(sys.argv)
    cfg = load_config()
    w = OverlayWindow(cfg)
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
