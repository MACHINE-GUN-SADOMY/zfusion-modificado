"""
Este módulo implementa la lógica de funcionamiento del menú (interacción y renderizado).
Utiliza los datos definidos en menu_data.py para construir la interfaz.
Reorganizado para soportar layout dinámico de elementos padres e hijos.
"""
from __future__ import annotations
import os, sys, time, ctypes, math
from ctypes import wintypes
from typing import Callable, Dict, List, Tuple, Any, Optional
from PyQt5 import QtGui, QtCore

# Importación de datos y constantes
from menu_data import THEME, SIZES, TABS_ORDER, MENU_OPTIONS, AIMBOT_SLIDERS, BONE_OPTIONS
from Process.esp_config import ESPConfig, list_configs, delete_config, load_config, get_config_path

# Evitar generación de bytecode
sys.dont_write_bytecode = True
os.environ.setdefault('PYTHONDONTWRITEBYTECODE', '1')

user32 = ctypes.windll.user32

class InputManager:
    """Gestiona las entradas de teclado y ratón de bajo nivel."""
    @staticmethod
    def is_pressed(vk: int) -> bool:
        try: return user32.GetAsyncKeyState(vk) & 1 != 0
        except: return False

    @staticmethod
    def is_mouse_down() -> bool:
        try: return user32.GetAsyncKeyState(1) & 0x8000 != 0
        except: return False

    @staticmethod
    def get_mouse_pos() -> Tuple[int, int]:
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        return (int(pt.x), int(pt.y))

    @staticmethod
    def vk_to_name(vk: int) -> str:
        names = {1: 'LMB', 2: 'RMB', 4: 'MMB', 5: 'X1', 6: 'X2', 8: 'BCK', 9: 'TAB', 13: 'ENT', 16: 'SHF', 17: 'CTRL', 18: 'ALT', 32: 'SPC'}
        if vk in names: return names[vk]
        if 48 <= vk <= 57 or 65 <= vk <= 90: return chr(vk)
        return f'VK_{vk:02X}'

class SpectreMenu:
    """Motor principal del menú: maneja el estado, la entrada y el dibujo."""
    def __init__(self):
        self.is_open = True
        self.is_collapsed = False
        self.active_tab = 0
        self.x, self.y = 40, 60
        
        self._dragging = False
        self._drag_offset = (0, 0)
        self._slider_dragging = None
        self._prev_mouse_down = False
        
        self.bone_dropdown_open = False
        self.aimkey_listening = False
        self.aimkey_listen_skip = 0
        
        self._brush_cache = {}
        self.config_list = []
        self.config_input_text = ""
        self.config_typing = False
        self.config_last_refresh = 0
        self.config_status_msg = ""
        self.config_status_timer = 0
        self.last_header_click = 0
        self.last_aimkey_click = 0

    # --- LÓGICA DE LAYOUT ---

    def _get_tab_items(self, tab_idx):
        name = TABS_ORDER[tab_idx]
        return [o for o in MENU_OPTIONS if o['group'] == name]

    def _compute_dynamic_layout(self, items, cx, cy, cw):
        """
        Calcula rectángulos dinámicamente:
        - Padres: Ancho completo.
        - Hijos (con '   '): 2 columnas con sangría.
        """
        x0, y0 = int(cx + SIZES['margin']), int(cy + 34)
        fw = int(cw - 2 * SIZES['margin'])
        rects = [None] * len(items)
        
        curr_y = y0
        i = 0
        while i < len(items):
            label = items[i]['label']
            if not label.startswith('   '):
                # Es un elemento PADRE
                rects[i] = (x0, curr_y, fw, SIZES['btn_h'])
                curr_y += SIZES['btn_h'] + SIZES['btn_spacing_v']
                i += 1
                
                # Buscar HIJOS inmediatamente después
                start_child = i
                while i < len(items) and items[i]['label'].startswith('   '):
                    i += 1
                
                count = i - start_child
                if count > 0:
                    indent = 18
                    cw_ = int((fw - indent - SIZES['btn_spacing_h']) / 2)
                    ch_ = int(SIZES['btn_h'] * 0.9)
                    for j in range(count):
                        col, row = j % 2, j // 2
                        rx = x0 + indent + col * (cw_ + SIZES['btn_spacing_h'])
                        ry = curr_y + row * (ch_ + SIZES['btn_spacing_v'])
                        rects[start_child + j] = (rx, ry, cw_, ch_)
                    curr_y += ((count + 1) // 2) * (ch_ + SIZES['btn_spacing_v'])
            else:
                # Elemento huérfano
                rects[i] = (x0, curr_y, fw, SIZES['btn_h'])
                curr_y += SIZES['btn_h'] + SIZES['btn_spacing_v']
                i += 1
        return rects, curr_y

    # --- ENTRADA ---

    def process_input(self, cfg: ESPConfig):
        if InputManager.is_pressed(45): self.is_open = not self.is_open
        if not self.is_open: return

        if self.aimkey_listening:
            self._handle_aimkey_listener(cfg)
            return

        mx, my = InputManager.get_mouse_pos()
        clicked = self._mouse_clicked()
        down = InputManager.is_mouse_down()

        # 1. Header & Arrastre
        if self.x <= mx <= self.x + SIZES['menu_w'] and self.y <= my <= self.y + SIZES['header_h']:
            if clicked:
                if (time.time() * 1000) - self.last_header_click < 350: 
                    self.is_collapsed = not self.is_collapsed
                self.last_header_click = time.time() * 1000
            if down and not self._dragging:
                self._dragging, self._drag_offset = True, (mx - self.x, my - self.y)
        
        if self._dragging:
            if down: self.x, self.y = mx - self._drag_offset[0], my - self._drag_offset[1]
            else: self._dragging = False
            return

        if self.is_collapsed: return

        # 2. Sidebar (Tabs)
        for i in range(len(TABS_ORDER)):
            ty = self.y + SIZES['header_h'] + 10 + i * 24
            if self.x + 8 <= mx <= self.x + SIZES['sidebar_w'] - 8 and ty <= my <= ty + 24:
                if clicked: 
                    self.active_tab = i
                    self.bone_dropdown_open = False
                    self._slider_dragging = None

        # 3. Contenido de la pestaña
        cx, cy = self.x + SIZES['sidebar_w'] + 10, self.y + SIZES['header_h'] + 10
        cw = SIZES['menu_w'] - SIZES['sidebar_w'] - 20
        tab_name = TABS_ORDER[self.active_tab]
        
        if tab_name == 'Configs':
            self._process_configs_input(mx, my, clicked, cx, cy, cw, cfg)
        else:
            self._process_dynamic_tab_input(mx, my, clicked, down, cx, cy, cw, tab_name, cfg)

        # 4. Botón Salir
        ex, ey = self.x + SIZES['menu_w'] - 104, self.y + SIZES['menu_h'] - SIZES['footer_h'] + 3
        if ex <= mx <= ex + 92 and ey <= my <= ey + 26 and clicked: os._exit(0)

    def _process_dynamic_tab_input(self, mx, my, clicked, down, cx, cy, cw, tab_name, cfg):
        items = self._get_tab_items(self.active_tab)
        rects, cards_bottom = self._compute_dynamic_layout(items, cx, cy, cw)
        
        # Botones Toggles
        for i, rect in enumerate(rects):
            if not rect: continue
            bx, by, bw, bh = rect
            if bx <= mx <= bx + bw and by <= my <= by + bh and clicked:
                attr = items[i]['attr']
                if attr == 'aimbot_key_listen':
                    if (time.time() * 1000) - self.last_aimkey_click < 400:
                        self.aimkey_listening, self.aimkey_listen_skip = True, 15
                    else: self.last_aimkey_click = time.time() * 1000
                else:
                    setattr(cfg, attr, not getattr(cfg, attr, False))
                    cfg.save()
                return

        # Extras según pestaña
        if tab_name == 'Aimbot': 
            self._process_aimbot_extras(mx, my, clicked, down, cx, cy, cw, cards_bottom, cfg)
        elif tab_name == 'Items': 
            self._process_items_extras(mx, my, down, cx, cy, cw, cards_bottom, cfg)

    def _handle_aimkey_listener(self, cfg):
        if self.aimkey_listen_skip > 0:
            self.aimkey_listen_skip -= 1
            return
        for vk in range(1, 256):
            if vk != 45 and user32.GetAsyncKeyState(vk) & 0x8000:
                cfg.aimbot_key, self.aimkey_listening = vk, False
                cfg.save()
                break

    def _process_configs_input(self, mx, my, clicked, cx, cy, cw, cfg):
        now = time.time()
        if now - self.config_last_refresh > 1.0:
            self.config_list = [c for c in list_configs() if c.lower() not in {'dayz_esp_config', 'single_overlay_config', 'config', 'settings'}]
            self.config_last_refresh = now
        
        ix, iy, iw = cx + 10, cy + 40, cw - 110
        if ix <= mx <= ix + iw and iy <= my <= iy + 26 and clicked: self.config_typing = True
        elif clicked: self.config_typing = False
            
        if self.config_typing:
            self._handle_typing()

        bx = cx + cw - 90
        if bx <= mx <= bx + 80 and iy <= my <= iy + 26 and clicked and self.config_input_text.strip():
            self._create_new_config(cfg, now)

        for i, cn in enumerate(self.config_list):
            self._handle_config_entry_input(i, cn, cx, cy, cw, iy, clicked, cfg, now)

    def _handle_typing(self):
        for vk in range(0x20, 0x5B):
            if user32.GetAsyncKeyState(vk) & 1:
                c = chr(vk).lower() if not (user32.GetAsyncKeyState(0x10)&0x8000) else chr(vk)
                if c.isalnum() or c in '_- ': self.config_input_text += c.replace(' ','_')
        if user32.GetAsyncKeyState(8) & 1: self.config_input_text = self.config_input_text[:-1]
        if user32.GetAsyncKeyState(13) & 1: self.config_typing = False

    def _create_new_config(self, cfg, now):
        n = self.config_input_text.strip()
        new_cfg = ESPConfig()
        for f in ESPConfig.__dataclass_fields__: setattr(new_cfg, f, getattr(cfg, f))
        new_cfg.save(get_config_path(n))
        self.config_input_text, self.config_last_refresh, self.config_status_msg, self.config_status_timer = "", 0, f"Creado: {n}", now + 3

    def _handle_config_entry_input(self, i, cn, cx, cy, cw, iy, clicked, cfg, now):
        iy_ = iy + 40 + i * 32
        for b_idx, act in enumerate(["L", "S", "D"]):
            bx_ = cx + cw - 180 + b_idx * 60
            if bx_ <= InputManager.get_mouse_pos()[0] <= bx_ + 50 and iy_ + 3 <= InputManager.get_mouse_pos()[1] <= iy_ + 25 and clicked:
                if act == "L":
                    loaded = load_config(cn)
                    for f in ESPConfig.__dataclass_fields__: setattr(cfg, f, getattr(loaded, f))
                    self.config_status_msg = f"Cargado {cn}"
                elif act == "S": cfg.save(get_config_path(cn)); self.config_status_msg = f"Guardado {cn}"
                elif act == "D": delete_config(cn); self.config_last_refresh, self.config_status_msg = 0, f"Eliminado {cn}"
                self.config_status_timer = now + 3

    def _process_aimbot_extras(self, mx, my, clicked, down, cx, cy, cw, cards_bottom, cfg):
        by_bone = cards_bottom + 12
        bx_bone, bw_bone = cx + SIZES['margin'], cw - 2*SIZES['margin']
        if bx_bone <= mx <= bx_bone + bw_bone and by_bone <= my <= by_bone + 22 and clicked: 
            self.bone_dropdown_open = not self.bone_dropdown_open
        
        if self.bone_dropdown_open:
            for i, (_, attr) in enumerate(BONE_OPTIONS):
                if bx_bone + 4 <= mx <= bx_bone + bw_bone - 4 and (by_bone + 26 + i * 20) <= my <= (by_bone + 26 + i * 20) + 18 and clicked:
                    for _, a in BONE_OPTIONS: setattr(cfg, a, a == attr)
                    cfg.save()
            if clicked and not (bx_bone <= mx <= bx_bone + bw_bone and by_bone <= my <= by_bone + 22): 
                self.bone_dropdown_open = False

        slider_y = by_bone + 22 + (len(BONE_OPTIONS)*20+16 if self.bone_dropdown_open else 16)
        for i, s in enumerate(AIMBOT_SLIDERS):
            sy = slider_y + i * 44
            if cx + 14 <= mx <= cx + cw - 14 and sy <= my <= sy + 18 and down: 
                self._slider_dragging = s['attr']
            if not down and self._slider_dragging == s['attr']: 
                self._slider_dragging = None
            if self._slider_dragging == s['attr']:
                val = s['min'] + max(0.0, min(1.0, (mx - (cx + 14)) / (cw - 28))) * (s['max'] - s['min'])
                setattr(cfg, s['attr'], float(round(val / s['step']) * s['step'])); cfg.save()

    def _process_items_extras(self, mx, my, down, cx, cy, cw, cards_bottom, cfg):
        sy = cards_bottom + 28
        if cx + 14 <= mx <= cx + cw - 14 and sy <= my <= sy + 18 and down: 
            self._slider_dragging = 'item_max_distance'
        if not down and self._slider_dragging == 'item_max_distance': 
            self._slider_dragging = None
        if self._slider_dragging == 'item_max_distance':
            val = round((max(0.0, min(1.0, (mx - (cx + 14)) / (cw - 28))) * 2000.0) / 10.0) * 10.0
            setattr(cfg, 'item_max_distance', float(val)); cfg.save()

    # --- DIBUJO ---

    def draw(self, painter: QtGui.QPainter, draw_text: Callable, cfg: ESPConfig):
        if not self.is_open: return
        x, y, w, h = int(self.x), int(self.y), SIZES['menu_w'], SIZES['menu_h']
        if self.is_collapsed: h = SIZES['header_h'] + 4

        # Fondo y Borde
        self._fill_rect(painter, x, y, w, h, THEME['panel'])
        self._box(painter, x, y, w, h, THEME['border'])

        # Header
        self._fill_rect(painter, x, y, w, SIZES['header_h'], THEME['header'])
        self._fill_rect(painter, x, y + SIZES['header_h'] - 2, w, 2, THEME['accent'])
        draw_text(painter, x + 12, y + 10, 'Spectre DayZ', *THEME['text'])
        draw_text(painter, x + w - 20, y + 8, '▼' if self.is_collapsed else '▲', *THEME['muted'])
        
        if self.is_collapsed: return

        # Sidebar
        self._draw_sidebar(painter, draw_text, x, y, h)

        # Content Area
        cx, cy = x + SIZES['sidebar_w'] + 10, y + SIZES['header_h'] + 10
        cw = w - SIZES['sidebar_w'] - 20
        ch = h - SIZES['header_h'] - SIZES['footer_h'] - 14
        self._fill_rect(painter, cx, cy, cw, ch, THEME['bg'])
        self._box(painter, cx, cy, cw, ch, THEME['divider'])

        tab_name = TABS_ORDER[self.active_tab]
        draw_text(painter, cx + 12, cy + 8, tab_name, *THEME['muted'])

        if tab_name == 'Configs':
            self._draw_configs(painter, draw_text, cx, cy, cw)
        else:
            items = self._get_tab_items(self.active_tab)
            rects, cards_bottom = self._compute_dynamic_layout(items, cx, cy, cw)
            self._draw_dynamic_options(painter, draw_text, items, rects, cfg)
            
            if tab_name == 'Aimbot': 
                self._draw_aimbot_extras(painter, draw_text, cx, cy, cw, cards_bottom, cfg)
            elif tab_name == 'Items': 
                self._draw_items_extras(painter, draw_text, cx, cy, cw, cards_bottom, cfg)

        # Footer
        fy = y + h - SIZES['footer_h']
        self._fill_rect(painter, x, fy, w, SIZES['footer_h'], THEME['footer'])
        ex, ey = x + w - 104, fy + 3
        self._fill_rect(painter, ex, ey, 92, 26, (130,30,30))
        self._box(painter, ex, ey, 92, 26, (150,40,40))
        draw_text(painter, ex + 26, ey + 6, 'EXIT', *THEME['text'])

    def _draw_sidebar(self, painter, draw_text, x, y, h):
        self._fill_rect(painter, x, y + SIZES['header_h'], SIZES['sidebar_w'], h - SIZES['header_h'] - SIZES['footer_h'], THEME['panel_2'])
        for i, tab in enumerate(TABS_ORDER):
            ty = y + SIZES['header_h'] + 10 + i * 24
            if i == self.active_tab:
                self._fill_rect(painter, x + 8, ty, SIZES['sidebar_w'] - 16, 24, THEME['active'])
                self._fill_rect(painter, x + 8, ty, 3, 24, THEME['accent'])
            draw_text(painter, x + 18, ty + 6, tab, *(THEME['text'] if i == self.active_tab else THEME['muted']))

    def _draw_dynamic_options(self, painter, draw_text, items, rects, cfg):
        for i, opt in enumerate(items):
            rect = rects[i]
            if not rect: continue
            bx, by, bw, bh = rect
            
            en = bool(getattr(cfg, opt['attr'], False))
            is_child = opt['label'].startswith('   ')
            
            # Colores base
            if is_child:
                base = THEME['active'] if en else THEME['panel_2']
            else:
                base = THEME['btn_bg_on'] if en else THEME['btn_bg']
                
            self._fill_rect(painter, bx, by, bw, bh, base)
            self._box(painter, bx, by, bw, bh, THEME['divider'])
            
            if is_child:
                self._fill_rect(painter, bx, by, 3, bh, THEME['accent'] if en else THEME['divider'])
            
            draw_text(painter, bx + (14 if is_child else 8), by + 6, opt['label'].strip(), *THEME['text'])
            
            # Indicador de estado (LED)
            painter.setBrush(QtGui.QColor(*(THEME['accent'] if en else THEME['dim'])))
            painter.setPen(QtCore.Qt.NoPen)
            painter.drawEllipse(QtCore.QRect(int(bx+bw-16), int(by+bh//2-4), 8, 8))

    def _draw_configs(self, painter, draw_text, cx, cy, cw):
        ix, iy, iw = cx + 10, cy + 40, cw - 110
        self._fill_rect(painter, ix, iy, iw, 26, THEME['panel_2'])
        self._box(painter, ix, iy, iw, 26, THEME['accent'] if self.config_typing else THEME['divider'])
        cursor = "|" if self.config_typing and (time.time()*2)%2 < 1 else ""
        draw_text(painter, ix + 8, iy + 5, (self.config_input_text + cursor) or "Nombre config...", *THEME['text'])
        bx = cx + cw - 90
        self._fill_rect(painter, bx, iy, 80, 26, THEME['btn_bg_on'])
        self._box(painter, bx, iy, 80, 26, THEME['accent'])
        draw_text(painter, bx + 15, iy + 5, "CREAR", *THEME['text'])
        for i, cn in enumerate(self.config_list):
            iy_ = iy + 40 + i * 32
            self._fill_rect(painter, cx + 5, iy_, cw - 10, 28, THEME['panel_2'])
            draw_text(painter, cx + 12, iy_ + 6, cn, *THEME['text'])
            for b_idx, (lab, col, acc) in enumerate([("LOAD", THEME['btn_bg_on'], THEME['accent']), ("SAVE", THEME['btn_bg_on'], THEME['accent']), ("DEL", (130,30,30), (200,60,60))]):
                bx_ = cx + cw - 180 + b_idx * 60
                self._fill_rect(painter, bx_, iy_ + 3, 50, 22, col)
                self._box(painter, bx_, iy_ + 3, 50, 22, acc)
                draw_text(painter, bx_ + 10, iy_ + 3, lab, *THEME['text'])

    def _draw_aimbot_extras(self, painter, draw_text, cx, cy, cw, cards_bottom, cfg):
        by_bone = cards_bottom + 12
        bx_bone, bw_bone = cx + SIZES['margin'], cw - 2*SIZES['margin']
        self._fill_rect(painter, bx_bone, by_bone, bw_bone, 22, THEME['btn_bg'])
        self._box(painter, bx_bone, by_bone, bw_bone, 22, THEME['divider'])
        draw_text(painter, bx_bone+8, by_bone+5, 'Seleccionar Hueso', *THEME['text'])
        
        sel = [n for n, a in BONE_OPTIONS if getattr(cfg, a, False)]
        draw_text(painter, bx_bone+120, by_bone+5, ', '.join(sel) if sel else 'Ninguno', *THEME['muted'])
        
        if self.bone_dropdown_open:
            for i, (name, attr) in enumerate(BONE_OPTIONS):
                ey = by_bone + 26 + i * 20
                self._fill_rect(painter, bx_bone+4, ey, bw_bone-8, 18, THEME['panel'])
                if getattr(cfg, attr, False): self._fill_rect(painter, bx_bone+12, ey+5, 9, 9, THEME['accent'])
                draw_text(painter, bx_bone+28, ey+3, name, *THEME['text'])

        slider_y = by_bone + 22 + (len(BONE_OPTIONS)*20+16 if self.bone_dropdown_open else 16)
        for i, s in enumerate(AIMBOT_SLIDERS):
            v, sx, sy, sw = float(getattr(cfg, s['attr'], s['min'])), cx+14, slider_y+i*44, cw-28
            t = (v - s['min']) / (s['max'] - s['min'])
            draw_text(painter, sx, sy-12, s['label'], *THEME['text'])
            self._fill_rect(painter, sx, sy+7, sw, 4, (30,30,44))
            if t > 0: self._fill_rect(painter, sx, sy+7, int(sw*t), 4, THEME['accent'])
            painter.setBrush(QtGui.QColor(*(THEME['accent_2'] if self._slider_dragging==s['attr'] else (220,220,230))))
            painter.setPen(QtCore.Qt.NoPen)
            painter.drawEllipse(QtCore.QRect(int(sx+sw*t-6), int(sy+9-6), 12, 12))
            draw_text(painter, cx+cw-80, sy-10, f'{v:.2f}' if 'smooth' in s['attr'] else f'{int(v)}', *THEME['muted'])

    def _draw_items_extras(self, painter, draw_text, cx, cy, cw, cards_bottom, cfg):
        v = float(getattr(cfg, 'item_max_distance', 400.0))
        sy, sx, sw = cards_bottom + 28, cx + 14, cw - 28
        draw_text(painter, sx, sy-12, 'Distancia de Dibujo', *THEME['text'])
        self._fill_rect(painter, sx, sy+7, sw, 4, (30,30,44))
        if v / 2000.0 > 0: self._fill_rect(painter, sx, sy+7, int(sw*(v/2000.0)), 4, THEME['accent'])
        painter.setBrush(QtGui.QColor(*(THEME['accent_2'] if self._slider_dragging=='item_max_distance' else (220,220,230))))
        painter.setPen(QtCore.Qt.NoPen)
        painter.drawEllipse(QtCore.QRect(int(sx+sw*(v/2000.0)-6), int(sy+9-6), 12, 12))
        draw_text(painter, cx+cw-80, sy-10, f'{int(v)} m', *THEME['muted'])

    def _mouse_clicked(self) -> bool:
        down = InputManager.is_mouse_down()
        clicked = not down and self._prev_mouse_down
        self._prev_mouse_down = down
        return clicked

    def _fill_rect(self, p, x, y, w, h, rgb):
        key = rgb[0]<<16|rgb[1]<<8|rgb[2]
        if key not in self._brush_cache: 
            self._brush_cache[key] = QtGui.QBrush(QtGui.QColor(*rgb))
        p.fillRect(QtCore.QRect(int(x), int(y), int(w), int(h)), self._brush_cache[key])

    def _box(self, p, x, y, w, h, rgb):
        p.setPen(QtGui.QPen(QtGui.QColor(*rgb), 1))
        p.setBrush(QtCore.Qt.NoBrush)
        p.drawRect(int(x), int(y), int(w), int(h))

_MENU_INSTANCE = SpectreMenu()
def process_hotkeys(cfg: ESPConfig): _MENU_INSTANCE.process_input(cfg)
def draw_menu(painter: QtGui.QPainter, draw_text: Callable, x: int, y: int, cfg: ESPConfig): _MENU_INSTANCE.draw(painter, draw_text, cfg)
