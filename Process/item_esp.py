from __future__ import annotations
import os, sys
sys.dont_write_bytecode = True
os.environ.setdefault('PYTHONDONTWRITEBYTECODE', '1')
from typing import Dict, List, Tuple
import os
import re
import time
from functools import lru_cache
from Process.esp_config import ESPConfig
from Process.item_db import ALL_ITEMS, ITEM_ESP_CATEGORY

try:
    _ITEM_ESP_CATEGORY = dict(ITEM_ESP_CATEGORY)
    _ITEM_ESP_CATEGORY_LOWER = {k.lower(): v for k, v in _ITEM_ESP_CATEGORY.items()}
except Exception:
    _ITEM_ESP_CATEGORY = {}
    _ITEM_ESP_CATEGORY_LOWER = {}

ITEM_NAME_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'dayz_item_names.txt')
_ESP_LOG_PATH = os.path.join(os.environ.get('TEMP', '.'), 'gscript_esp_debug.log')

def esp_log(msg: str) -> None:
    try:
        ts = time.strftime('%Y-%m-%d %H:%M:%S')
        with open(_ESP_LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(f'[{ts}] {msg}\n')
    except Exception:
        pass

def load_item_names() -> set[str]:
    try:
        return set(ALL_ITEMS)
    except Exception:
        return set()

def save_item_names(names: set[str]) -> None:
    return

MAX_ITEM_ESPS_PER_TICK = 256
ITEM_SEARCH_REFRESH_INTERVAL = 0.75
ITEM_WORLD_REFRESH_INTERVAL = 0.5

ITEM_CATEGORY_COLORS: Dict[str, Tuple[int, int, int]] = {
    'Weapon': (255, 120, 70), 'Ammo': (255, 220, 90), 'Magazine': (255, 190, 70), 
    'Food': (120, 230, 120), 'Drink': (80, 200, 255), 'Medical': (255, 120, 160), 
    'Tool': (255, 180, 110), 'Crafting': (210, 210, 120), 'Clothing': (190, 140, 255), 
    'Backpack': (120, 170, 255), 'Attachment': (255, 200, 130), 'Explosive': (255, 80, 80), 
    'Vehicle': (150, 220, 100), 'Container': (210, 180, 130), 'Misc': (130, 230, 230)
}

ITEM_CATEGORY_CONFIG_ATTR: Dict[str, str] = {
    'Weapon': 'draw_items_weapon', 'Ammo': 'draw_items_ammo', 'Magazine': 'draw_items_magazine', 
    'Food': 'draw_items_food', 'Drink': 'draw_items_drink', 'Medical': 'draw_items_medical', 
    'Tool': 'draw_items_tool', 'Crafting': 'draw_items_crafting', 'Clothing': 'draw_items_clothing', 
    'Backpack': 'draw_items_backpack', 'Attachment': 'draw_items_attachment', 
    'Explosive': 'draw_items_explosive', 'Vehicle': 'draw_items_vehicle', 
    'Container': 'draw_items_container', 'Misc': 'draw_items_misc'
}

_STRIP_PREFIXES = ('AmmoBox_', 'Ammo_', 'Mag_', 'Weapon_', 'Item_')
_COLOR_SUFFIXES = ('black', 'blue', 'brown', 'green', 'grey', 'gray', 'orange', 'pink', 'purple', 'red', 'white', 'yellow', 'olive', 'tan', 'camo', 'beige', 'violet')

_ITEM_NAME_ALIASES: Dict[str, str] = {
    # Rifles de Asalto
    'M4A1': 'M4A1', 'AKM': 'AKM', 'AK74': 'AK74', 'AK101': 'AK101', 'AKS74U': 'AKS74U',
    'FAL': 'LAR', 'AUG': 'AUR A1', 'AUGA3': 'AUR AX', 'FAMAS': 'LE-MAS', 
    'M16A2': 'M16-A2', 'ASVAL': 'AS VAL', 'VSS': 'VSS Vintorez',
    
    # Rifles de Precisión / Caza
    'Winchester70': 'Tundra', 'Mosin9130': 'Mosin', 'SVD': 'VSD', 'CZ527': 'CR-527',
    'CZ550': 'CZ 550', 'SSG82': 'SSG 82', 'SKS': 'SKS', 'CR550': 'Savanna',
    'B95': 'Blaze', 'Winchester1873': 'Repeater',
    
    # Subfusiles (SMGs)
    'MP5K': 'SG5-K', 'UMP45': 'USG-45', 'Scorpion': 'Skorpion', 'CZ61': 'Skorpion',
    'PP19': 'Bizon', 'PM73Rak': 'RAK-73',
    
    # Escopetas
    'Mp133Shotgun': 'BK-133', 'Izh18Shotgun': 'BK-18', 'Izh43Shotgun': 'BK-43',
    'Saiga': 'Vaiga', 'AA12': 'AA-12',
    
    # Pistolas
    'Colt1911': '1911', 'Glock19': 'Mlock-91', 'FNX45': 'FX-45', 'CZ75': 'CR-75',
    'Makarychev': 'IJ-70', 'Magnum': 'Magnum', 'Deagle': 'Deagle', 'P1': 'P1',
    'MKII': 'MK II', 'Derringer': 'Derringer', 'Flaregun': 'Flaregun',
    
    # Otros comunes
    'Crossbow': 'Ballesta', 'Machete': 'Machete', 'HuntingKnife': 'Cuchillo Caza',
    'KitchenKnife': 'Cuchillo Cocina', 'CombatKnife': 'Cuchillo Combate',
    'PistolSuppressor': 'Supresor Pistola', 'ItemSuppressor': 'Supresor Fusil',
    'Flashlight': 'Linterna', 'NVGoggles': 'Vision Nocturna'
}

def simplify_item_name(raw_name: str) -> str:
    if not raw_name:
        return ''
    
    clean_name = str(raw_name).strip()
    
    # 1. First, try an exact match for performance
    if clean_name in _ITEM_NAME_ALIASES:
        return _ITEM_NAME_ALIASES[clean_name]
        
    # 2. Strip all technical prefixes
    for prefix in ('Weapon_', 'Mag_', 'Ammo_', 'Item_', 'SurvivorM_', 'SurvivorF_'):
        if clean_name.startswith(prefix):
            clean_name = clean_name[len(prefix):]
            break # Assume only one prefix
            
    # 3. Strip all color/variant suffixes
    for suffix in ('_Black', '_Green', '_Camo', '_Tan', '_Orange', '_Blue', '_Red', '_Grey', '_Green_Black', '_beige', '_brown', '_olive', '_pink', '_purple', '_violet', '_white', '_yellow'):
        if clean_name.endswith(suffix):
            clean_name = clean_name[:-len(suffix)]
            break # Assume only one color
            
    # 4. After cleaning, check aliases again
    if clean_name in _ITEM_NAME_ALIASES:
        return _ITEM_NAME_ALIASES[clean_name]
        
    # 5. Return the cleaned name if no alias was found
    return clean_name

@lru_cache(maxsize=4096)
def categorize_item(raw_name: str) -> str:
    if not raw_name:
        return 'Misc'
    name = str(raw_name).strip()
    if not name:
        return 'Misc'
    n = name.lower()
    override_by_name: Dict[str, str] = {'vitamin bottle': 'Medical', 'multivitamin pills': 'Medical', 'multivitamin': 'Medical', 'rak37': 'Weapon'}
    cat = override_by_name.get(n)
    if cat:
        return cat
    cat = _ITEM_ESP_CATEGORY.get(name)
    if cat:
        return cat
    cat = _ITEM_ESP_CATEGORY_LOWER.get(n)
    if cat:
        return cat
    if any((k in n for k in ('grenade', 'mine', 'explosive', 'flashbang', 'ied', 'satchel'))):
        return 'Explosive'
    if any((k in n for k in ('ammobox', 'ammo_', ' ammo', '12ga', 'buckshot', 'slug', '9x19', '9x39', '762x39', '762x54', '545x39', '556x45', '308win', '308_win', '380acp', '45acp', '357', '22lr', 'huntingbolt', 'hunting_bolt'))):
        return 'Ammo'
    if 'mag_' in n or '_mag_' in n or 'magazine' in n:
        return 'Magazine'
    if any((k in n for k in ('sedan', 'hatchback', 'offroad', 'off-road', 'truck', 'bus', 'door_', 'hood_', 'trunk_', 'wheel', 'radiator', 'sparkplug', 'glowplug', 'truckbattery', 'carbattery', 'headlight'))):
        return 'Vehicle'
    if any((k in n for k in ('rifle', 'shotgun', 'pistol', 'revolver', 'smg', 'repeater', 'akm', 'ak74', 'ak101', 'ak74u', 'm4a1', 'mosin', 'cz75', 'cz527', 'fx45', 'fnx45', 'colt1911', 'ij70', 'bk18', 'bk43', 'b95', 'magnum', 'mk ii', 'mkii', 'pm73', 'ruger1022', 'ssg82', 'vss', 'svd', 'scorpion', 'mp5', 'izh18', 'izh43', 'derringer', 'deagle', 'glock19', 'p1', 'flaregun', 'baseballbat', 'machete', 'sword', 'crowbar', 'pickaxe', 'firefighteraxe', 'rak'))):
        return 'Weapon'
    if any((k in n for k in ('backpack', 'drybag', 'mountainbag', 'assaultbag', 'tortillabag', 'huntingbag', 'waterproofbag', 'alicebag', 'slingbag', 'bergen', 'childbag', 'hippack', 'hip_pack', 'hipbag'))):
        return 'Backpack'
    if any((k in n for k in ('knife', 'hatchet', 'axe', 'sickle', 'hoe', 'shovel', 'pitchfork', 'crowbar', 'hammer', 'screwdriver', 'wrench', 'lugwrench', 'pliers', 'saw', 'meattenderizer', 'whetstone', 'sewingkit', 'sewing_kit', 'leathersewingkit', 'lockpick', 'electronicrepairkit', 'tirepairkit', 'tirerepairkit', 'rope', 'fishingrod', 'fryingpan', 'cookingpot', 'canopener', 'broom', 'ducttape', 'epoxyputty', 'pipe', 'pipewrench', 'chemlight', 'alarmclock', 'combinationlock', 'flashlight', 'nailbox', 'rangefinder', 'spotlight', 'tripod', 'generator', 'fireplace', 'oven', 'gardenplot', 'fence', 'watchtower', 'handcuff', 'gascanister', 'gas_canister', 'seeds', 'seedspack', 'firewood', 'woodenstick', 'woodenlog', 'longwoodenstick', 'gasmask_filter'))):
        return 'Tool'
    if any((k in n for k in ('jacket', 'shirt', 'hoodie', 'sweater', 'coat', 'trenchcoat', 'pants', 'trousers', 'breeches', 'slacks', 'skirt', 'dress', 'boots', 'shoes', 'sneakers', 'wellies', 'helmet', 'hat', 'cap', 'balaclava', 'mask', 'gasmask', 'gloves', 'mittens', 'vest', 'platecarrier', 'coif', 'labcoat', 'scrub', 'tracksuit', 'jeans', 'jumpsuit', 'blouse', 'mansuit', 'womansuit', 'ushanka', 'glasses'))):
        if 'gasmask_filter' in n or n.endswith('_filter'):
            return 'Tool'
        return 'Clothing'
    if any((k in n for k in ('cereal', 'rice', 'powderedmilk', 'brisket', 'lunchmeat', 'pork', 'unknownfoodcan', 'unknown_food_can', 'beans', 'tuna', 'sardines', 'spaghetti', 'meat', 'steak', 'zucchini', 'apple', 'pear', 'plum', 'pumpkin', 'mushroom', 'salty', 'crackers', 'salmon', 'mackerel', 'pate', 'fruit', 'chips', 'dogfood', 'honey', 'marmalade', 'pepper', 'bellpepper', 'bell_pepper', 'peach', 'peaches', 'pajka', 'lard'))):
        return 'Food'
    if any((k in n for k in ('waterbottle', 'water bottle', 'canteen', 'sodacan', 'soda can', 'cola', 'kvass', 'drink', 'lemonade', 'energy drink'))):
        return 'Drink'
    if any((k in n for k in ('bandage', 'firstaid', 'first_aid', 'saline', 'bloodtest', 'blood test', 'defibrillator', 'epinephrine', 'morphine', 'tetracycline', 'vitamin', 'painkiller', 'charcoal', 'antibiotics', 'startkitiv', 'ivstartkit', 'thermometer', 'bloodbag', 'disinfectant', 'iodine', 'heatpack'))):
        return 'Medical'
    if any((k in n for k in ('optic', 'scope', 'kashtan', 'm68', 'bayonet', 'compensator', 'suppressor', 'pistolgrip', 'buttstock', 'handguard', 'railguard', 'ghillie', 'wrap'))):
        return 'Attachment'
    if any((k in n for k in ('barrel', 'tent', 'case', 'protectorcase', 'chest', 'crate', 'burlapsack', 'burlap_sack', 'glassbottle'))):
        return 'Container'
    return 'Misc'

def get_item_display(raw_name: str, cfg: ESPConfig) -> Tuple[str, Tuple[int, int, int]]:
    if not raw_name:
        base_color = ITEM_CATEGORY_COLORS['Misc']
        if hasattr(cfg, 'get_item_category_color'):
            try:
                base_color = cfg.get_item_category_color('Misc')
            except Exception:
                pass
        return ('<item>', base_color)
    simple = simplify_item_name(raw_name)
    category = categorize_item(raw_name)
    label = simple if simple else '<item>'
    try:
        if category == 'Clothing' and (not getattr(cfg, 'item_show_clothing_colors', True)):
            label = re.sub('\\s*\\([^)]*\\)$', '', label)
    except Exception:
        pass
    color = ITEM_CATEGORY_COLORS.get(category, ITEM_CATEGORY_COLORS['Misc'])
    if hasattr(cfg, 'get_item_category_color'):
        try:
            color = cfg.get_item_category_color(category)
        except Exception:
            color = ITEM_CATEGORY_COLORS.get(category, ITEM_CATEGORY_COLORS['Misc'])
    return (label, color)

def build_item_scene(helper, cfg: ESPConfig, game, cam_state, screen_w: int, screen_h: int, item_ptrs: List[int], *, scene, now: float):
    if not (cfg.esp_enabled and getattr(cfg, 'draw_items', False) and item_ptrs):
        try:
            labels = list(helper._item_search_labels_cache)
        except Exception:
            labels = []
        return (scene, labels)
    try:
        cam_pos = cam_state[0]
    except Exception:
        cam_pos = None
    try:
        max_dist = float(getattr(cfg, 'item_max_distance', 0.0) or 0.0)
    except Exception:
        max_dist = 0.0
    max_dist2 = max_dist * max_dist if max_dist > 0.0 else 0.0
    name_cache: Dict[int, str] = {}
    helper._item_name_cache = name_cache
    pos_cache: Dict[int, Tuple[float, float, float]] = {}
    helper._cached_item_positions = pos_cache
    for ent in item_ptrs:
        pos = pos_cache.get(ent)
        if pos is None:
            pos = game.get_entity_position(ent)
            if not pos:
                continue
            pos_cache[ent] = pos
        dist_m: float = 0.0
        if cam_pos is not None:
            try:
                dx = float(pos[0]) - float(cam_pos[0])
                dy = float(pos[1]) - float(cam_pos[1])
                dz = float(pos[2]) - float(cam_pos[2])
                dist2 = dx * dx + dy * dy + dz * dz
                if max_dist2 > 0.0 and dist2 > max_dist2:
                    continue
                dist_m = dist2 ** 0.5
            except Exception:
                dist_m = 0.0
        w2s = game.world_to_screen_state(pos, cam_state)
        if not w2s:
            continue
        sx_raw, sy_raw, depth = w2s
        if depth <= 0.1:
            continue
        sx = int(max(0, min(screen_w - 1, sx_raw)))
        sy = int(max(0, min(screen_h - 1, sy_raw)))
        name = name_cache.get(ent)
        if name is None:
            try:
                name = game.get_entity_name(ent)
            except Exception:
                name = None
            if name:
                name_cache[ent] = name
                helper._item_name_cache[ent] = name
        if name:
            if name not in helper.item_name_set:
                helper.item_name_set.add(name)
                helper.item_names_dirty = True
            category = categorize_item(name)
            attr_name = ITEM_CATEGORY_CONFIG_ATTR.get(category)
            if attr_name and hasattr(cfg, attr_name) and (not getattr(cfg, attr_name)):
                continue
            label, (ir, ig, ib) = get_item_display(name, cfg)
            selected_label = getattr(cfg, 'item_search_filter', '') or ''
            if selected_label and label != selected_label:
                continue
        else:
            if hasattr(cfg, 'draw_items_misc') and (not getattr(cfg, 'draw_items_misc')):
                continue
            base_color = ITEM_CATEGORY_COLORS['Misc']
            if hasattr(cfg, 'get_item_category_color'):
                try:
                    base_color = cfg.get_item_category_color('Misc')
                except Exception:
                    pass
            label, (ir, ig, ib) = ('<item>', base_color)
            selected_label = getattr(cfg, 'item_search_filter', '') or ''
            if selected_label:
                continue
        scene.item_labels.append((sx + 5, sy - 10, label, (ir, ig, ib)))
        if bool(getattr(cfg, 'draw_item_distance', True)) and dist_m > 0.0:
            try:
                dist_text = f'{int(dist_m)}m'
            except Exception:
                dist_text = ''
            if dist_text:
                scene.item_labels.append((sx + 5, sy + 2, dist_text, (ir, ig, ib)))
    item_search_labels: List[Tuple[str, str]] = []
    try:
        refresh = False
        last = getattr(helper, '_last_item_search_refresh', 0.0)
        if now - last >= ITEM_SEARCH_REFRESH_INTERVAL:
            refresh = True
        if refresh:
            full_labels: List[Tuple[str, str]] = []
            if cfg.esp_enabled and getattr(cfg, 'draw_items', False) and item_ptrs:
                for ent in item_ptrs:
                    name = name_cache.get(ent)
                    if name is None:
                        name = game.get_entity_name(ent)
                        if not name:
                            continue
                        name_cache[ent] = name
                    category = categorize_item(name)
                    attr_name = ITEM_CATEGORY_CONFIG_ATTR.get(category)
                    if attr_name and hasattr(cfg, attr_name) and (not getattr(cfg, attr_name)):
                        continue
                    label, _ = get_item_display(name, cfg)
                    if not label or label == '<item>':
                        continue
                    full_labels.append((label, category))
            item_search_labels = full_labels
            helper._item_search_labels_cache = full_labels
            helper._last_item_search_refresh = now
        else:
            item_search_labels = list(getattr(helper, '_item_search_labels_cache', []))
    except Exception:
        pass
    return (scene, item_search_labels)

__all__ = ['ITEM_NAME_FILE', 'esp_log', 'load_item_names', 'save_item_names', 'MAX_ITEM_ESPS_PER_TICK', 'ITEM_SEARCH_REFRESH_INTERVAL', 'ITEM_WORLD_REFRESH_INTERVAL', 'ITEM_CATEGORY_COLORS', 'ITEM_CATEGORY_CONFIG_ATTR', 'simplify_item_name', 'categorize_item', 'get_item_display', 'build_item_scene']
