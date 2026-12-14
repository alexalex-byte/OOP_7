import ctypes
import os
from typing import Optional, Tuple


class BoardWrapper:

    def __init__(self):
        # Загрузка DLL
        dll_path = os.path.join(os.path.dirname(__file__), 'board_lib.dll')
        if not os.path.exists(dll_path):
            raise FileNotFoundError(f"Библиотека {dll_path} не найдена!")

        self.lib = ctypes.CDLL(dll_path)

        # Настройка типов функций (Python типы → C типы)
        self.lib.board_create.restype = ctypes.c_void_p
        self.lib.board_destroy.argtypes = [ctypes.c_void_p]

        self.lib.board_add_data_contact.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
            ctypes.c_double, ctypes.c_double, ctypes.c_char_p
        ]
        self.lib.board_add_data_contact.restype = ctypes.c_int

        self.lib.board_add_power_contact.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
            ctypes.c_double, ctypes.c_double, ctypes.c_double
        ]
        self.lib.board_add_power_contact.restype = ctypes.c_int

        self.lib.board_add_mounting_hole.argtypes = [
            ctypes.c_void_p, ctypes.c_int,
            ctypes.c_double, ctypes.c_double, ctypes.c_double
        ]
        self.lib.board_add_mounting_hole.restype = ctypes.c_int

        self.lib.board_find_nearest.argtypes = [
            ctypes.c_void_p, ctypes.c_double, ctypes.c_double
        ]
        self.lib.board_find_nearest.restype = ctypes.c_int

        self.lib.board_find_min_distance.argtypes = [ctypes.c_void_p]
        self.lib.board_find_min_distance.restype = ctypes.c_double

        self.lib.board_connect_contacts.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_int
        ]
        self.lib.board_connect_contacts.restype = ctypes.c_int

        self.lib.board_disconnect_contacts.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_int
        ]
        self.lib.board_disconnect_contacts.restype = ctypes.c_int

        self.lib.board_get_contact_info.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self.lib.board_get_contact_info.restype = ctypes.c_char_p

        self.lib.board_get_contact_coords.argtypes = [
            ctypes.c_void_p, ctypes.c_int,
            ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double)
        ]
        self.lib.board_get_contact_coords.restype = ctypes.c_int

        self.lib.board_get_data_contacts_count.argtypes = [ctypes.c_void_p]
        self.lib.board_get_data_contacts_count.restype = ctypes.c_int

        self.lib.board_get_power_contacts_count.argtypes = [ctypes.c_void_p]
        self.lib.board_get_power_contacts_count.restype = ctypes.c_int

        self.lib.board_get_holes_count.argtypes = [ctypes.c_void_p]
        self.lib.board_get_holes_count.restype = ctypes.c_int

        # Создание платы (opaque pointer)
        self.board_ptr = self.lib.board_create()

    def __del__(self):
        if hasattr(self, 'board_ptr') and self.board_ptr:
            self.lib.board_destroy(self.board_ptr)

    def add_data_contact(self, num: int, layer: int, x: float, y: float, device: str) -> bool:
        dev_bytes = device.encode('utf-8')
        return bool(self.lib.board_add_data_contact(
            self.board_ptr, num, layer, x, y, dev_bytes
        ))

    def add_power_contact(self, num: int, layer: int, x: float, y: float, voltage: float) -> bool:
        return bool(self.lib.board_add_power_contact(
            self.board_ptr, num, layer, x, y, voltage
        ))

    def add_mounting_hole(self, num: int, x: float, y: float, diameter: float) -> bool:
        return bool(self.lib.board_add_mounting_hole(
            self.board_ptr, num, x, y, diameter
        ))

    def find_nearest(self, x: float, y: float) -> int:
        return self.lib.board_find_nearest(self.board_ptr, x, y)

    def find_min_distance(self) -> float:
        return self.lib.board_find_min_distance(self.board_ptr)

    def connect_contacts(self, num1: int, num2: int) -> bool:
        return bool(self.lib.board_connect_contacts(self.board_ptr, num1, num2))

    def disconnect_contacts(self, num1: int, num2: int) -> bool:
        return bool(self.lib.board_disconnect_contacts(self.board_ptr, num1, num2))

    def get_contact_info(self, num: int) -> Optional[str]:
        result = self.lib.board_get_contact_info(self.board_ptr, num)
        if result:
            return result.decode('utf-8')
        return None

    def get_contact_coords(self, num: int) -> Optional[Tuple[float, float]]:
        x = ctypes.c_double()
        y = ctypes.c_double()
        if self.lib.board_get_contact_coords(self.board_ptr, num, ctypes.byref(x), ctypes.byref(y)):
            return (x.value, y.value)
        return None

    def get_data_contacts_count(self) -> int:
        return self.lib.board_get_data_contacts_count(self.board_ptr)

    def get_power_contacts_count(self) -> int:
        return self.lib.board_get_power_contacts_count(self.board_ptr)

    def get_holes_count(self) -> int:
        return self.lib.board_get_holes_count(self.board_ptr)