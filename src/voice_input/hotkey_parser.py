"""
熱鍵配置解析器

負責將配置檔案中的按鍵字串轉換為 pynput.keyboard 對象。
支援多種按鍵表示格式：
- 單一按鍵: 'f12', 'ctrl_r', 'space'
- 組合鍵: 'ctrl+c', 'alt+tab', 'ctrl+alt+del'
- 尖括號格式: '<ctrl>+<alt>+h'
"""

from pynput import keyboard
from typing import Union, List, Optional, Set
import logging
import re

class HotkeyParser:
    """熱鍵配置解析器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 按鍵字串到 keyboard.Key 的映射
        self.key_mapping = {
            # 修飾鍵
            'ctrl': keyboard.Key.ctrl,
            'ctrl_l': keyboard.Key.ctrl_l,
            'ctrl_r': keyboard.Key.ctrl_r,
            'alt': keyboard.Key.alt,
            'alt_l': keyboard.Key.alt_l,
            'alt_r': keyboard.Key.alt_r,
            'shift': keyboard.Key.shift,
            'shift_r': keyboard.Key.shift_r,
            'cmd': keyboard.Key.cmd,
            'cmd_r': keyboard.Key.cmd_r,
            'alt_gr': keyboard.Key.alt_gr,
            
            # 功能鍵
            'f1': keyboard.Key.f1, 'f2': keyboard.Key.f2, 'f3': keyboard.Key.f3,
            'f4': keyboard.Key.f4, 'f5': keyboard.Key.f5, 'f6': keyboard.Key.f6,
            'f7': keyboard.Key.f7, 'f8': keyboard.Key.f8, 'f9': keyboard.Key.f9,
            'f10': keyboard.Key.f10, 'f11': keyboard.Key.f11, 'f12': keyboard.Key.f12,
            'f13': keyboard.Key.f13, 'f14': keyboard.Key.f14, 'f15': keyboard.Key.f15,
            'f16': keyboard.Key.f16, 'f17': keyboard.Key.f17, 'f18': keyboard.Key.f18,
            'f19': keyboard.Key.f19, 'f20': keyboard.Key.f20, 'f21': keyboard.Key.f21,
            'f22': keyboard.Key.f22, 'f23': keyboard.Key.f23, 'f24': keyboard.Key.f24,
            
            # 導航鍵
            'up': keyboard.Key.up, 'down': keyboard.Key.down,
            'left': keyboard.Key.left, 'right': keyboard.Key.right,
            'home': keyboard.Key.home, 'end': keyboard.Key.end,
            'page_up': keyboard.Key.page_up, 'page_down': keyboard.Key.page_down,
            
            # 編輯鍵
            'enter': keyboard.Key.enter, 'backspace': keyboard.Key.backspace,
            'delete': keyboard.Key.delete, 'del': keyboard.Key.delete, 'tab': keyboard.Key.tab,
            'space': keyboard.Key.space, 'esc': keyboard.Key.esc,
            'insert': keyboard.Key.insert,
            
            # 鎖定鍵
            'caps_lock': keyboard.Key.caps_lock, 'num_lock': keyboard.Key.num_lock,
            'scroll_lock': keyboard.Key.scroll_lock,
            
            # 系統鍵
            'print_screen': keyboard.Key.print_screen, 'pause': keyboard.Key.pause,
            'menu': keyboard.Key.menu,
            
            # 媒體鍵
            'media_play_pause': keyboard.Key.media_play_pause,
            'media_next': keyboard.Key.media_next,
            'media_previous': keyboard.Key.media_previous,
            'media_stop': keyboard.Key.media_stop,
            'media_volume_up': keyboard.Key.media_volume_up,
            'media_volume_down': keyboard.Key.media_volume_down,
            'media_volume_mute': keyboard.Key.media_volume_mute,
        }
    
    def parse_key(self, key_string: str) -> Optional[Union[keyboard.Key, keyboard.KeyCode]]:
        """
        解析單一按鍵字串
        
        Args:
            key_string: 按鍵字串，如 'ctrl_r', 'f12', 'a'
            
        Returns:
            對應的 keyboard.Key 或 keyboard.KeyCode 對象，解析失敗返回 None
        """
        if not key_string:
            return None
            
        key_string = key_string.lower().strip()
        
        # 檢查是否為已知的特殊鍵
        if key_string in self.key_mapping:
            return self.key_mapping[key_string]
        
        # 檢查是否為單一字符
        if len(key_string) == 1 and key_string.isalnum():
            return keyboard.KeyCode.from_char(key_string)
        
        # 檢查是否為其他可列印字符
        if len(key_string) == 1:
            try:
                return keyboard.KeyCode.from_char(key_string)
            except Exception:
                pass
        
        self.logger.warning(f"無法解析按鍵字串: {key_string}")
        return None
    
    def parse_combination(self, combo_string: str) -> Optional[Set[Union[keyboard.Key, keyboard.KeyCode]]]:
        """
        解析組合鍵字串
        
        Args:
            combo_string: 組合鍵字串，如 'ctrl+c', 'alt+tab', 'ctrl+alt+del'
            
        Returns:
            按鍵對象的集合，解析失敗返回 None
        """
        if not combo_string:
            return None
            
        # 移除尖括號格式 <ctrl>+<alt>+h -> ctrl+alt+h
        combo_string = re.sub(r'[<>]', '', combo_string)
        
        # 分割組合鍵
        key_parts = [part.strip() for part in combo_string.split('+')]
        
        keys = set()
        for part in key_parts:
            key = self.parse_key(part)
            if key is None:
                self.logger.warning(f"組合鍵中無法解析的按鍵: {part} (完整組合: {combo_string})")
                return None
            keys.add(key)
        
        return keys if keys else None
    
    def parse_hotkey_config(self, hotkey_config: Union[str, List[str]]) -> List[Union[keyboard.Key, Set[Union[keyboard.Key, keyboard.KeyCode]]]]:
        """
        解析熱鍵配置
        
        Args:
            hotkey_config: 單一按鍵字串或按鍵字串列表
            
        Returns:
            解析後的按鍵對象列表
        """
        if isinstance(hotkey_config, str):
            hotkey_config = [hotkey_config]
        
        parsed_hotkeys = []
        
        for hotkey_str in hotkey_config:
            if '+' in hotkey_str:
                # 組合鍵
                combo = self.parse_combination(hotkey_str)
                if combo:
                    parsed_hotkeys.append(combo)
            else:
                # 單一按鍵
                key = self.parse_key(hotkey_str)
                if key:
                    parsed_hotkeys.append(key)
        
        return parsed_hotkeys
    
    def create_hotkey_listener(self, hotkey_string: str, callback_func):
        """
        創建熱鍵監聽器
        
        Args:
            hotkey_string: 熱鍵字串
            callback_func: 回調函數
            
        Returns:
            keyboard.HotKey 對象或 None
        """
        try:
            if '+' in hotkey_string:
                # 組合鍵使用 HotKey.parse
                hotkey_format = re.sub(r'(\w+)', r'<\1>', hotkey_string)
                return keyboard.HotKey(
                    keyboard.HotKey.parse(hotkey_format),
                    callback_func
                )
            else:
                # 單一按鍵需要自己實現監聽邏輯
                self.logger.info(f"單一按鍵 {hotkey_string} 需要使用 Listener 監聽")
                return None
        except Exception as e:
            self.logger.error(f"創建熱鍵監聽器失敗: {hotkey_string}, 錯誤: {e}")
            return None
    
    def validate_key_string(self, key_string: str) -> bool:
        """
        驗證按鍵字串是否有效
        
        Args:
            key_string: 要驗證的按鍵字串
            
        Returns:
            是否為有效的按鍵字串
        """
        if '+' in key_string:
            combo = self.parse_combination(key_string)
            return combo is not None
        else:
            key = self.parse_key(key_string)
            return key is not None
    
    def get_available_keys(self) -> List[str]:
        """
        獲取所有可用的按鍵字串
        
        Returns:
            可用按鍵字串列表
        """
        return sorted(self.key_mapping.keys())
    
    def get_key_info(self, key_string: str) -> Optional[dict]:
        """
        獲取按鍵詳細資訊
        
        Args:
            key_string: 按鍵字串
            
        Returns:
            包含按鍵資訊的字典
        """
        key = self.parse_key(key_string)
        if key is None:
            return None
        
        info = {
            'key_string': key_string,
            'key_object': key,
            'key_type': type(key).__name__,
        }
        
        if isinstance(key, keyboard.Key):
            info['key_name'] = key.name
            info['is_special_key'] = True
        elif isinstance(key, keyboard.KeyCode):
            info['char'] = getattr(key, 'char', None)
            info['vk'] = getattr(key, 'vk', None)
            info['is_special_key'] = False
        
        return info


# 全域解析器實例
hotkey_parser = HotkeyParser()


def parse_hotkey(hotkey_string: str):
    """便利函數：解析熱鍵字串"""
    return hotkey_parser.parse_hotkey_config(hotkey_string)


def validate_hotkey(hotkey_string: str) -> bool:
    """便利函數：驗證熱鍵字串"""
    return hotkey_parser.validate_key_string(hotkey_string)


if __name__ == "__main__":
    # 測試代碼
    parser = HotkeyParser()
    
    test_keys = [
        'ctrl_r',
        'f12', 
        'ctrl+c',
        'alt+tab',
        'ctrl+alt+del',
        '<ctrl>+<alt>+h',
        'media_play_pause',
        'invalid_key'
    ]
    
    print("Testing key parsing:")
    for key_str in test_keys:
        valid = parser.validate_key_string(key_str)
        status = "OK" if valid else "FAIL"
        print(f"{status}: {key_str}")
        
        if valid:
            info = parser.get_key_info(key_str) if '+' not in key_str else None
            if info:
                print(f"   Type: {info['key_type']}, Object: {info['key_object']}")
    
    print(f"\nAvailable keys count: {len(parser.get_available_keys())}")
