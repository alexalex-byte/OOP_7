import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import Dict, List, Tuple

from board_wrapper import BoardWrapper, BoardError


class BoardGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Этап 7: DLL + GUI + ошибки + умные указатели")
        self.root.geometry("1400x900")
        self.board = BoardWrapper()

        # Кэш для визуализации
        self.data_contacts_cache: Dict[int, Tuple[float, float, str]] = {}
        self.power_contacts_cache: Dict[int, Tuple[float, float, float]] = {}
        self.holes_cache: Dict[int, Tuple[float, float, float]] = {}
        self.connections: Dict[int, List[int]] = {}

        self._build_ui()
        self._populate_sample_data()

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Левая панель
        left_frame = ttk.LabelFrame(main_frame, text="Операции", padding="10")
        left_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)

        buttons = [
            ("Добавить контакт данных", self.add_dc),
            ("Добавить контакт питания", self.add_pc),
            ("Добавить отверстие", self.add_hole),
            ("Соединить контакты", self.conn),
            ("Разъединить контакты", self.disc),
            ("Ближайший к точке", self.nearest),
            ("Мин. расстояние", self.mind),
            ("Демо ошибки", self.demo_error),
        ]
        for i, (txt, cmd) in enumerate(buttons):
            ttk.Button(left_frame, text=txt, command=cmd).grid(row=i, column=0, sticky=tk.W, pady=2)

        # Центральная панель - визуализация с сеткой
        center_frame = ttk.LabelFrame(main_frame, text="Визуализация платы", padding="10")
        center_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)

        self.canvas = tk.Canvas(center_frame, width=700, height=700, bg='#006400')
        self.canvas.grid(row=0, column=0)

        # Правая панель - информация
        right_frame = ttk.LabelFrame(main_frame, text="Информация", padding="10")
        right_frame.grid(row=0, column=2, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)

        self.info_text = tk.Text(right_frame, width=40, height=35)
        self.info_text.grid(row=0, column=0)

        scrollbar = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=self.info_text.yview)
        scrollbar.grid(row=0, column=1, sticky=tk.NS)
        self.info_text['yscrollcommand'] = scrollbar.set

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(0, weight=1)

    def _safe(self, func):
        try:
            func()
        except BoardError as e:
            messagebox.showerror("Ошибка библиотеки", f"Код: {e.code}\n{e.message}")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def add_dc(self):
        def do():
            n = simpledialog.askinteger("№", "Номер:")
            if n is None: return
            l = simpledialog.askinteger("Слой", "Слой:")
            x = simpledialog.askfloat("X", "X:")
            y = simpledialog.askfloat("Y", "Y:")
            d = simpledialog.askstring("Устр", "Устройство:")
            if d is None: return
            self.board.add_data_contact(n, l, x, y, d)
            self.data_contacts_cache[n] = (x, y, d)
            self.connections[n] = []
            self.redraw()
        self._safe(do)

    def add_pc(self):
        def do():
            n = simpledialog.askinteger("№", "Номер:")
            if n is None: return
            l = simpledialog.askinteger("Слой", "Слой:")
            v = simpledialog.askfloat("V", "Напряжение:")
            x = simpledialog.askfloat("X", "X:")
            y = simpledialog.askfloat("Y", "Y:")
            self.board.add_power_contact(n, l, x, y, v)
            self.power_contacts_cache[n] = (x, y, v)
            self.redraw()
        self._safe(do)

    def add_hole(self):
        def do():
            n = simpledialog.askinteger("№", "Номер:")
            if n is None: return
            x = simpledialog.askfloat("X", "X:")
            y = simpledialog.askfloat("Y", "Y:")
            d = simpledialog.askfloat("D", "Диаметр:")
            self.board.add_mounting_hole(n, x, y, d)
            self.holes_cache[n] = (x, y, d)
            self.redraw()
        self._safe(do)

    def conn(self):
        def do():
            a = simpledialog.askinteger("1", "Контакт 1:")
            b = simpledialog.askinteger("2", "Контакт 2:")
            self.board.connect(a, b)
            if a not in self.connections:
                self.connections[a] = []
            if b not in self.connections:
                self.connections[b] = []
            if b not in self.connections[a]:
                self.connections[a].append(b)
            if a not in self.connections[b]:
                self.connections[b].append(a)
            messagebox.showinfo("OK", f"Соединены {a} и {b}")
            self.redraw()
        self._safe(do)

    def disc(self):
        def do():
            a = simpledialog.askinteger("1", "Контакт 1:")
            b = simpledialog.askinteger("2", "Контакт 2:")
            self.board.disconnect(a, b)
            if a in self.connections and b in self.connections[a]:
                self.connections[a].remove(b)
            if b in self.connections and a in self.connections[b]:
                self.connections[b].remove(a)
            messagebox.showinfo("OK", f"Разъединены {a} и {b}")
            self.redraw()
        self._safe(do)

    def nearest(self):
        def do():
            x = simpledialog.askfloat("X", "X:")
            y = simpledialog.askfloat("Y", "Y:")
            n = self.board.find_nearest(x, y)
            if n != -1:
                info = self.board.get_contact_info(n)
                messagebox.showinfo("Результат", info or f"#{n}")
            else:
                messagebox.showinfo("Результат", "Нет контактов")
        self._safe(do)

    def mind(self):
        def do():
            messagebox.showinfo("Результат", f"Мин. расстояние: {self.board.min_distance():.2f}")
        self._safe(do)

    def demo_error(self):
        def do():
            # Попытка добавить отверстие с отрицательным диаметром
            self.board.add_mounting_hole(999, 1.0, 1.0, -1.0)
        self._safe(do)

    def scale_coords(self, x: float, y: float) -> Tuple[float, float]:
        base_x = 50
        base_y = 650
        return x * 50 + base_x, base_y - y * 50

    def draw_axes(self):
        axis_color = 'white'
        grid_color = '#004d00'
        arrow_size = 10
        base_x = 50
        base_y = 650

        for x in range(0, 701, 50):
            self.canvas.create_line(x, 0, x, 700, fill=grid_color, dash=(2, 2))
        for y in range(0, 701, 50):
            self.canvas.create_line(0, y, 700, y, fill=grid_color, dash=(2, 2))

        self.canvas.create_line(30, base_y, 680, base_y, fill=axis_color, arrow=tk.LAST,
                                arrowshape=(arrow_size, arrow_size, arrow_size // 2))
        self.canvas.create_text(690, base_y, text="X", font=('Arial', 12, 'bold'), fill='white')

        self.canvas.create_line(base_x, base_y, base_x, 20, fill=axis_color, arrow=tk.LAST,
                                arrowshape=(arrow_size, arrow_size, arrow_size // 2))
        self.canvas.create_text(base_x, 10, text="Y", font=('Arial', 12, 'bold'), fill='white')

        for x_val in range(0, 13):
            pixel_x = x_val * 50 + base_x
            if pixel_x <= 680:
                self.canvas.create_line(pixel_x, base_y, pixel_x, base_y + 5, fill=axis_color)
                self.canvas.create_text(pixel_x, base_y + 15, text=str(x_val),
                                        font=('Arial', 9), fill='white')

        for y_val in range(0, 13):
            pixel_y = base_y - y_val * 50
            if pixel_y >= 20:
                self.canvas.create_line(base_x - 5, pixel_y, base_x, pixel_y, fill=axis_color)
                self.canvas.create_text(base_x - 15, pixel_y, text=str(y_val),
                                        font=('Arial', 9), fill='white')

    def redraw(self):
        self.canvas.delete("all")
        self.draw_axes()

        # Монтажные отверстия
        for num, (x, y, diameter) in self.holes_cache.items():
            px, py = self.scale_coords(x, y)
            r = diameter * 5
            self.canvas.create_oval(px - r, py - r, px + r, py + r,
                                    fill='#C0C0C0', outline='white', width=2)
            self.canvas.create_text(px, py, text=str(num), font=('Arial', 8, 'bold'), fill='black')

        # Контакты питания
        for num, (x, y, voltage) in self.power_contacts_cache.items():
            px, py = self.scale_coords(x, y)
            self.canvas.create_rectangle(px - 10, py - 10, px + 10, py + 10,
                                         fill='#FF8C00', outline='white', width=2)
            self.canvas.create_text(px, py - 15, text=str(num),
                                    font=('Arial', 9, 'bold'), fill='white')

        # Контакты данных
        for num, (x, y, device) in self.data_contacts_cache.items():
            px, py = self.scale_coords(x, y)
            self.canvas.create_oval(px - 10, py - 10, px + 10, py + 10,
                                    fill='#00BFFF', outline='white', width=2)
            self.canvas.create_text(px, py - 15, text=str(num),
                                    font=('Arial', 9, 'bold'), fill='white')

        # Соединения
        for num1, connected in self.connections.items():
            if num1 in self.data_contacts_cache:
                x1, y1, _ = self.data_contacts_cache[num1]
                px1, py1 = self.scale_coords(x1, y1)
                for num2 in connected:
                    if num2 in self.data_contacts_cache:
                        x2, y2, _ = self.data_contacts_cache[num2]
                        px2, py2 = self.scale_coords(x2, y2)
                        self.canvas.create_line(px1, py1, px2, py2,
                                                fill='#FFD700', width=2, dash=(5, 3))

        self._update_info()

    def _update_info(self):
        self.info_text.delete(1.0, tk.END)
        dc, pc, holes = self.board.counts()

        info = "=== ПЕЧАТНАЯ ПЛАТА ===\n\n"
        info += f"Контакты данных: {dc}\n"
        for num, (x, y, dev) in sorted(self.data_contacts_cache.items()):
            info += f"  #{num}: ({x}, {y}), {dev}\n"
            if num in self.connections:
                info += f"    Соединён с: {self.connections[num]}\n"

        info += f"\nКонтакты питания: {pc}\n"
        for num, (x, y, volt) in sorted(self.power_contacts_cache.items()):
            info += f"  #{num}: ({x}, {y}), {volt}V\n"

        info += f"\nМонтажные отверстия: {holes}\n"
        for num, (x, y, diam) in sorted(self.holes_cache.items()):
            info += f"  #{num}: ({x}, {y}), d={diam}\n"

        self.info_text.insert(1.0, info)

    def _populate_sample_data(self):
        self.board.add_mounting_hole(1, 0.0, 0.0, 1.0)
        self.board.add_mounting_hole(2, 10.0, 10.0, 1.0)
        self.holes_cache[1] = (0.0, 0.0, 1.0)
        self.holes_cache[2] = (10.0, 10.0, 1.0)

        contacts = [
            (1, 1, 2.0, 2.0, "CPU"),
            (2, 1, 4.0, 2.0, "CPU"),
            (3, 1, 2.0, 4.0, "RAM"),
            (4, 1, 4.0, 4.0, "RAM"),
            (5, 2, 6.0, 3.0, "GPU"),
        ]
        for num, layer, x, y, dev in contacts:
            self.board.add_data_contact(num, layer, x, y, dev)
            self.data_contacts_cache[num] = (x, y, dev)
            self.connections[num] = []

        self.board.add_power_contact(101, 1, 1.0, 1.0, 5.0)
        self.board.add_power_contact(102, 1, 5.0, 5.0, 3.3)
        self.power_contacts_cache[101] = (1.0, 1.0, 5.0)
        self.power_contacts_cache[102] = (5.0, 5.0, 3.3)

        self.board.connect(1, 3)
        self.board.connect(2, 4)
        self.connections[1].append(3)
        self.connections[3].append(1)
        self.connections[2].append(4)
        self.connections[4].append(2)

        self.redraw()


if __name__ == "__main__":
    root = tk.Tk()
    BoardGUI(root)
    root.mainloop()