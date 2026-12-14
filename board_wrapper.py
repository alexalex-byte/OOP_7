import ctypes
import os


class BoardError(Exception):
    def __init__(self, code, message):
        self.code = code
        self.message = message
        super().__init__(f"[код {code}] {message}")


class BoardWrapper:
    def __init__(self):
        dll_path = os.path.join(os.path.dirname(__file__), 'board_lib.dll')
        if not os.path.exists(dll_path):
            raise FileNotFoundError(f"Не найден {dll_path}")
        self.lib = ctypes.CDLL(dll_path)
        self._setup_signatures()
        self.ptr = self.lib.board_create()

    def _setup_signatures(self):
        L = self.lib
        L.board_create.restype = ctypes.c_void_p
        L.board_destroy.argtypes = [ctypes.c_void_p]

        L.board_add_data_contact.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
            ctypes.c_double, ctypes.c_double, ctypes.c_char_p
        ]
        L.board_add_data_contact.restype = ctypes.c_int

        L.board_add_power_contact.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
            ctypes.c_double, ctypes.c_double, ctypes.c_double
        ]
        L.board_add_power_contact.restype = ctypes.c_int

        L.board_add_mounting_hole.argtypes = [
            ctypes.c_void_p, ctypes.c_int,
            ctypes.c_double, ctypes.c_double, ctypes.c_double
        ]
        L.board_add_mounting_hole.restype = ctypes.c_int

        L.board_connect_contacts.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        L.board_connect_contacts.restype = ctypes.c_int

        L.board_disconnect_contacts.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        L.board_disconnect_contacts.restype = ctypes.c_int

        L.board_find_nearest.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_double]
        L.board_find_nearest.restype = ctypes.c_int

        L.board_find_min_distance.argtypes = [ctypes.c_void_p]
        L.board_find_min_distance.restype = ctypes.c_double

        L.board_get_contact_info.argtypes = [ctypes.c_void_p, ctypes.c_int]
        L.board_get_contact_info.restype = ctypes.c_char_p

        L.board_get_contact_coords.argtypes = [
            ctypes.c_void_p, ctypes.c_int,
            ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double)
        ]
        L.board_get_contact_coords.restype = ctypes.c_int

        L.board_get_data_contacts_count.argtypes = [ctypes.c_void_p]
        L.board_get_data_contacts_count.restype = ctypes.c_int

        L.board_get_power_contacts_count.argtypes = [ctypes.c_void_p]
        L.board_get_power_contacts_count.restype = ctypes.c_int

        L.board_get_holes_count.argtypes = [ctypes.c_void_p]
        L.board_get_holes_count.restype = ctypes.c_int

    def add_data_contact(self, num, layer, x, y, device):
        code = self.lib.board_add_data_contact(
            self.ptr, num, layer, x, y, device.encode('utf-8'))
        if code != 1:
            raise BoardError(1, f"Контакт #{num} не добавлен")

    def add_power_contact(self, num, layer, x, y, voltage):
        code = self.lib.board_add_power_contact(self.ptr, num, layer, x, y, voltage)
        if code != 1:
            raise BoardError(1, f"Контакт питания #{num} не добавлен")

    def add_mounting_hole(self, num, x, y, diameter):
        code = self.lib.board_add_mounting_hole(self.ptr, num, x, y, diameter)
        if code != 1:
            raise BoardError(4, "Некорректный диаметр отверстия")

    def connect(self, n1, n2):
        code = self.lib.board_connect_contacts(self.ptr, n1, n2)
        if code != 1:
            raise BoardError(3, f"Контакты {n1} или {n2} не найдены")

    def disconnect(self, n1, n2):
        code = self.lib.board_disconnect_contacts(self.ptr, n1, n2)
        if code != 1:
            raise BoardError(3, f"Контакты {n1} или {n2} не найдены")

    def find_nearest(self, x, y):
        return self.lib.board_find_nearest(self.ptr, x, y)

    def min_distance(self):
        return self.lib.board_find_min_distance(self.ptr)

    def get_contact_info(self, num):
        r = self.lib.board_get_contact_info(self.ptr, num)
        return r.decode('utf-8') if r else None

    def get_coords(self, num):
        x, y = ctypes.c_double(), ctypes.c_double()
        if self.lib.board_get_contact_coords(self.ptr, num, ctypes.byref(x), ctypes.byref(y)):
            return x.value, y.value
        return None

    def counts(self):
        return (self.lib.board_get_data_contacts_count(self.ptr),
                self.lib.board_get_power_contacts_count(self.ptr),
                self.lib.board_get_holes_count(self.ptr))

    def __del__(self):
        if getattr(self, 'ptr', None):
            self.lib.board_destroy(self.ptr)