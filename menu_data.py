"""
Este módulo contiene únicamente los datos del menú: colores, tamaños y lista de opciones.
Separar estos datos de la lógica permite añadir nuevas funciones sin tocar el código principal.
"""

# Colores de la interfaz (RGB)
THEME = {
    'bg': (12, 12, 16),
    'panel': (18, 18, 24),
    'panel_2': (22, 22, 30),
    'header': (26, 26, 36),
    'footer': (16, 16, 22),
    'border': (70, 70, 95),
    'divider': (28, 28, 40),
    'accent': (40, 180, 40),
    'accent_2': (70, 200, 70),
    'hover': (50, 70, 50),
    'active': (62, 92, 62),
    'text': (245, 245, 245),
    'muted': (175, 190, 175),
    'dim': (140, 155, 140),
    'btn_bg': (24, 32, 24),
    'btn_bg_hover': (40, 58, 40),
    'btn_bg_on': (40, 70, 40)
}

# Dimensiones de los elementos de la interfaz
SIZES = {
    'header_h': 24,
    'sidebar_w': 145,
    'footer_h': 32,
    'menu_w': 540,
    'menu_h': 560,
    'btn_h': 26,
    'btn_spacing_v': 4,
    'btn_spacing_h': 10,
    'margin': 8
}

# Orden de las pestañas laterales
TABS_ORDER = ['Aimbot', 'ESP', 'Items', 'Configs']

# Definición de todas las opciones del menú
# label: Texto mostrado, attr: Variable en config, group: Pestaña donde aparece
MENU_OPTIONS = [
    # --- PESTAÑA ESP ---
    {'label': 'ESP MASTER', 'attr': 'esp_enabled', 'group': 'ESP'},
    {'label': 'Player ESP', 'attr': 'draw_players', 'group': 'ESP'},
    {'label': '   Player Name', 'attr': 'draw_player_text', 'group': 'ESP'},
    {'label': '   Player Box', 'attr': 'draw_player_box', 'group': 'ESP'},
    {'label': '   Player Skeleton', 'attr': 'draw_player_skeleton', 'group': 'ESP'},
    {'label': '   Player Head Cross', 'attr': 'draw_player_head_cross', 'group': 'ESP'},
    {'label': '   Player Distance', 'attr': 'draw_player_distance', 'group': 'ESP'},
    {'label': '   Player Hands', 'attr': 'draw_player_equipped', 'group': 'ESP'},
    {'label': '   Player Corpses', 'attr': 'draw_player_corpses', 'group': 'ESP'},
    {'label': 'Zombie ESP', 'attr': 'draw_zombies', 'group': 'ESP'},
    {'label': '   Zombie Name', 'attr': 'draw_zombie_text', 'group': 'ESP'},
    {'label': '   Zombie Box', 'attr': 'draw_zombie_box', 'group': 'ESP'},
    {'label': '   Zombie Skeleton', 'attr': 'draw_zombie_skeleton', 'group': 'ESP'},
    {'label': '   Zombie Head Cross', 'attr': 'draw_zombie_head_cross', 'group': 'ESP'},
    {'label': '   Zombie Distance', 'attr': 'draw_zombie_distance', 'group': 'ESP'},
    {'label': '   Zombie Corpses', 'attr': 'draw_zombie_corpses', 'group': 'ESP'},
    {'label': 'Vehicle ESP', 'attr': 'draw_vehicles', 'group': 'ESP'},
    {'label': 'Crosshair', 'attr': 'crosshair_enabled', 'group': 'ESP'},

    # --- PESTAÑA AIMBOT ---
    {'label': 'Mouse Aimbot', 'attr': 'aimbot_enabled', 'group': 'Aimbot'},
    {'label': 'Magic Bullet', 'attr': 'silent_aim_enabled', 'group': 'Aimbot'},
    {'label': 'Aim at Players', 'attr': 'aimbot_players', 'group': 'Aimbot'},
    {'label': 'Aim at Zombies', 'attr': 'aimbot_zombies', 'group': 'Aimbot'},
    {'label': 'Draw FOV Circle', 'attr': 'aimbot_draw_fov', 'group': 'Aimbot'},
    {'label': 'Aim Key Listener', 'attr': 'aimbot_key_listen', 'group': 'Aimbot'},

    # --- PESTAÑA ITEMS ---
    {'label': 'Item ESP (All)', 'attr': 'draw_items', 'group': 'Items'},
    {'label': 'Item Distance ESP', 'attr': 'draw_item_distance', 'group': 'Items'},
    {'label': 'Weapons', 'attr': 'draw_items_weapon', 'group': 'Items'},
    {'label': 'Ammo', 'attr': 'draw_items_ammo', 'group': 'Items'},
    {'label': 'Magazines', 'attr': 'draw_items_magazine', 'group': 'Items'},
    {'label': 'Food', 'attr': 'draw_items_food', 'group': 'Items'},
    {'label': 'Drink', 'attr': 'draw_items_drink', 'group': 'Items'},
    {'label': 'Medical', 'attr': 'draw_items_medical', 'group': 'Items'},
    {'label': 'Tools', 'attr': 'draw_items_tool', 'group': 'Items'},
    {'label': 'Crafting / Base', 'attr': 'draw_items_crafting', 'group': 'Items'},
    {'label': 'Clothing', 'attr': 'draw_items_clothing', 'group': 'Items'},
    {'label': 'Backpacks', 'attr': 'draw_items_backpack', 'group': 'Items'},
    {'label': 'Attachments', 'attr': 'draw_items_attachment', 'group': 'Items'},
    {'label': 'Explosives', 'attr': 'draw_items_explosive', 'group': 'Items'},
    {'label': 'Vehicle Parts', 'attr': 'draw_items_vehicle', 'group': 'Items'},
    {'label': 'Containers', 'attr': 'draw_items_container', 'group': 'Items'},
    {'label': 'Misc Items', 'attr': 'draw_items_misc', 'group': 'Items'}
]

# Configuración de los deslizadores (Sliders)
AIMBOT_SLIDERS = [
    {'label': 'Aimbot FOV', 'attr': 'aimbot_fov', 'min': 50.0, 'max': 800.0, 'step': 10.0},
    {'label': 'Aimbot Smooth', 'attr': 'aimbot_smooth', 'min': 5.0, 'max': 10.0, 'step': 0.01},
    {'label': 'Mouse Aim Max Dist (m)', 'attr': 'mouse_aim_max_distance', 'min': 50.0, 'max': 1000.0, 'step': 10.0},
    {'label': 'Magic Bullet Max Dist (m)', 'attr': 'magic_bullet_max_distance', 'min': 50.0, 'max': 1000.0, 'step': 10.0},
]

# Opciones de huesos para el Aimbot
BONE_OPTIONS = [
    ('Head', 'aimbot_bone_head'), 
    ('Neck', 'aimbot_bone_neck'), 
    ('Chest', 'aimbot_bone_chest'), 
    ('Spine', 'aimbot_bone_spine'), 
    ('Pelvis', 'aimbot_bone_pelvis')
]
