import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import Dict, List, Tuple

from board_wrapper import BoardWrapper


class BoardGUI:

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Печатная плата - Python GUI + C++ Library")
        self.root.geometry("1400x900")

        try:
            self.board = BoardWrapper()
        except FileNotFoundError as e:
            messagebox.showerror("Ошибка", str(e))
            root.destroy()
            return

        self.data_contacts_cache: Dict[int, Tuple[float, float, str]] = {}
        self.power_contacts_cache: Dict[int, Tuple[float, float, float]] = {}
        self.holes_cache: Dict[int, Tuple[float, float, float]] = {}
        self.connections: Dict[int, List[int]] = {}

        self.create_widgets()
        self.populate_sample_data()

    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        left_frame = ttk.LabelFrame(main_frame, text="Управление", padding="10")
        left_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)

        ttk.Button(left_frame, text="Добавить контакт данных",
                   command=self.add_data_contact).grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Button(left_frame, text="Добавить контакт питания",
                   command=self.add_power_contact).grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Button(left_frame, text="Добавить монтажное отверстие",
                   command=self.add_mounting_hole).grid(row=2, column=0, sticky=tk.W, pady=2)

        ttk.Separator(left_frame, orient=tk.HORIZONTAL).grid(row=3, column=0, sticky=tk.EW, pady=5)

        ttk.Button(left_frame, text="Соединить контакты",
                   command=self.connect_contacts).grid(row=4, column=0, sticky=tk.W, pady=2)
        ttk.Button(left_frame, text="Разъединить контакты",
                   command=self.disconnect_contacts).grid(row=5, column=0, sticky=tk.W, pady=2)

        ttk.Separator(left_frame, orient=tk.HORIZONTAL).grid(row=6, column=0, sticky=tk.EW, pady=5)

        ttk.Button(left_frame, text="Найти ближайший контакт",
                   command=self.find_nearest).grid(row=7, column=0, sticky=tk.W, pady=2)
        ttk.Button(left_frame, text="Минимальное расстояние",
                   command=self.show_min_distance).grid(row=8, column=0, sticky=tk.W, pady=2)

        center_frame = ttk.LabelFrame(main_frame, text="Визуализация платы", padding="10")
        center_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)

        self.canvas = tk.Canvas(center_frame, width=700, height=700, bg='#006400')
        self.canvas.grid(row=0, column=0)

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

    def add_data_contact(self):
        num = simpledialog.askinteger("Номер контакта", "Введите номер:")
        if num is None: return
        layer = simpledialog.askinteger("Номер слоя", "Введите номер слоя:")
        if layer is None: return
        x = simpledialog.askfloat("Координата X", "Введите координату X:")
        if x is None: return
        y = simpledialog.askfloat("Координата Y", "Введите координату Y:")
        if y is None: return
        device = simpledialog.askstring("Устройство", "Введите название устройства:")
        if device is None: return

        if self.board.add_data_contact(num, layer, x, y, device):
            self.data_contacts_cache[num] = (x, y, device)
            self.connections[num] = []
            self.update_display()
        else:
            messagebox.showerror("Ошибка", "Не удалось добавить контакт")

    def add_power_contact(self):
        num = simpledialog.askinteger("Номер контакта", "Введите номер:")
        if num is None: return
        layer = simpledialog.askinteger("Номер слоя", "Введите номер слоя:")
        if layer is None: return
        voltage = simpledialog.askfloat("Напряжение", "Введите напряжение:")
        if voltage is None: return
        x = simpledialog.askfloat("Координата X", "Введите координату X:")
        if x is None: return
        y = simpledialog.askfloat("Координата Y", "Введите координату Y:")
        if y is None: return

        if self.board.add_power_contact(num, layer, x, y, voltage):
            self.power_contacts_cache[num] = (x, y, voltage)
            self.update_display()
        else:
            messagebox.showerror("Ошибка", "Не удалось добавить контакт питания")

    def add_mounting_hole(self):
        num = simpledialog.askinteger("Номер отверстия", "Введите номер:")
        if num is None: return
        x = simpledialog.askfloat("Координата X", "Введите координату X:")
        if x is None: return
        y = simpledialog.askfloat("Координата Y", "Введите координату Y:")
        if y is None: return
        diameter = simpledialog.askfloat("Диаметр", "Введите диаметр:")
        if diameter is None: return

        if self.board.add_mounting_hole(num, x, y, diameter):
            self.holes_cache[num] = (x, y, diameter)
            self.update_display()
        else:
            messagebox.showerror("Ошибка", "Не удалось добавить отверстие")

    def connect_contacts(self):
        num1 = simpledialog.askinteger("Первый контакт", "Введите номер первого контакта:")
        if num1 is None: return
        num2 = simpledialog.askinteger("Второй контакт", "Введите номер второго контакта:")
        if num2 is None: return

        if self.board.connect_contacts(num1, num2):
            if num1 not in self.connections:
                self.connections[num1] = []
            if num2 not in self.connections:
                self.connections[num2] = []
            if num2 not in self.connections[num1]:
                self.connections[num1].append(num2)
            if num1 not in self.connections[num2]:
                self.connections[num2].append(num1)
            messagebox.showinfo("Успех", f"Контакты {num1} и {num2} соединены")
            self.update_display()
        else:
            messagebox.showerror("Ошибка", "Не удалось соединить контакты")

    def disconnect_contacts(self):
        num1 = simpledialog.askinteger("Первый контакт", "Введите номер первого контакта:")
        if num1 is None: return
        num2 = simpledialog.askinteger("Второй контакт", "Введите номер второго контакта:")
        if num2 is None: return

        if self.board.disconnect_contacts(num1, num2):
            if num1 in self.connections and num2 in self.connections[num1]:
                self.connections[num1].remove(num2)
            if num2 in self.connections and num1 in self.connections[num2]:
                self.connections[num2].remove(num1)
            messagebox.showinfo("Успех", f"Контакты {num1} и {num2} разъединены")
            self.update_display()
        else:
            messagebox.showerror("Ошибка", "Не удалось разъединить контакты")

    def find_nearest(self):
        x = simpledialog.askfloat("Координата X", "Введите координату X:")
        if x is None: return
        y = simpledialog.askfloat("Координата Y", "Введите координату Y:")
        if y is None: return

        nearest_num = self.board.find_nearest(x, y)
        if nearest_num != -1:
            info = self.board.get_contact_info(nearest_num)
            if info:
                messagebox.showinfo("Результат", f"Ближайший контакт:\n{info}")
            else:
                messagebox.showinfo("Результат", f"Ближайший контакт: #{nearest_num}")
        else:
            messagebox.showinfo("Результат", "Контакты не найдены")

    def show_min_distance(self):
        min_dist = self.board.find_min_distance()
        messagebox.showinfo("Минимальное расстояние", f"Минимальное расстояние: {min_dist:.2f}")

    def update_display(self):
        self.canvas.delete("all")
        self.draw_axes()

        for num, (x, y, diameter) in self.holes_cache.items():
            px, py = self.scale_coords(x, y)
            r = diameter * 5
            self.canvas.create_oval(px - r, py - r, px + r, py + r, fill='gray', outline='black', width=2)
            self.canvas.create_text(px, py, text=str(num), font=('Arial', 8, 'bold'))

        # Рисуем контакты питания
        for num, (x, y, voltage) in self.power_contacts_cache.items():
            px, py = self.scale_coords(x, y)
            self.canvas.create_rectangle(px - 10, py - 10, px + 10, py + 10, fill='red', outline='black', width=2)
            self.canvas.create_text(px, py - 15, text=str(num), font=('Arial', 9, 'bold'))

        # Рисуем контакты данных
        for num, (x, y, device) in self.data_contacts_cache.items():
            px, py = self.scale_coords(x, y)
            self.canvas.create_oval(px - 10, py - 10, px + 10, py + 10, fill='blue', outline='black', width=2)
            self.canvas.create_text(px, py - 15, text=str(num), font=('Arial', 9, 'bold'))

        # Рисуем соединения
        for num1, connected in self.connections.items():
            if num1 in self.data_contacts_cache:
                x1, y1, _ = self.data_contacts_cache[num1]
                px1, py1 = self.scale_coords(x1, y1)
                for num2 in connected:
                    if num2 in self.data_contacts_cache:
                        x2, y2, _ = self.data_contacts_cache[num2]
                        px2, py2 = self.scale_coords(x2, y2)
                        self.canvas.create_line(px1, py1, px2, py2, fill='yellow', width=2, dash=(5, 3))

        self.update_info()

    def draw_axes(self):
        axis_color = 'black'
        grid_color = '#e0e0e0'
        arrow_size = 10
        base_x = 50
        base_y = 650

        for x in range(0, 701, 50):
            self.canvas.create_line(x, 0, x, 700, fill=grid_color, dash=(2, 2))
        for y in range(0, 701, 50):
            self.canvas.create_line(0, y, 700, y, fill=grid_color, dash=(2, 2))

        self.canvas.create_line(30, base_y, 680, base_y, fill=axis_color, arrow=tk.LAST,
                                arrowshape=(arrow_size, arrow_size, arrow_size // 2))
        self.canvas.create_text(690, base_y, text="X", font=('Arial', 12, 'bold'))

        self.canvas.create_line(base_x, base_y, base_x, 20, fill=axis_color, arrow=tk.LAST,
                                arrowshape=(arrow_size, arrow_size, arrow_size // 2))
        self.canvas.create_text(base_x, 10, text="Y", font=('Arial', 12, 'bold'))

        for x_val in range(0, 13):
            pixel_x = x_val * 50 + base_x
            if pixel_x <= 680:
                self.canvas.create_line(pixel_x, base_y, pixel_x, base_y + 5, fill=axis_color)
                self.canvas.create_text(pixel_x, base_y + 15, text=str(x_val), font=('Arial', 9))

        for y_val in range(0, 13):
            pixel_y = base_y - y_val * 50
            if pixel_y >= 20:
                self.canvas.create_line(base_x - 5, pixel_y, base_x, pixel_y, fill=axis_color)
                self.canvas.create_text(base_x - 15, pixel_y, text=str(y_val), font=('Arial', 9))

    def scale_coords(self, x: float, y: float) -> Tuple[float, float]:
        base_x = 50
        base_y = 650
        return x * 50 + base_x, base_y - y * 50

    def update_info(self):
        self.info_text.delete(1.0, tk.END)

        info = "=== ПЕЧАТНАЯ ПЛАТА ===\n\n"
        info += f"Контакты данных: {self.board.get_data_contacts_count()}\n"
        for num, (x, y, dev) in sorted(self.data_contacts_cache.items()):
            info += f"  #{num}: ({x}, {y}), {dev}\n"
            if num in self.connections:
                info += f"    Соединён с: {self.connections[num]}\n"

        info += f"\nКонтакты питания: {self.board.get_power_contacts_count()}\n"
        for num, (x, y, volt) in sorted(self.power_contacts_cache.items()):
            info += f"  #{num}: ({x}, {y}), {volt}V\n"

        info += f"\nМонтажные отверстия: {self.board.get_holes_count()}\n"
        for num, (x, y, diam) in sorted(self.holes_cache.items()):
            info += f"  #{num}: ({x}, {y}), d={diam}\n"

        self.info_text.insert(1.0, info)

    def populate_sample_data(self):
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

        self.board.connect_contacts(1, 3)
        self.board.connect_contacts(2, 4)
        self.connections[1].append(3)
        self.connections[3].append(1)
        self.connections[2].append(4)
        self.connections[4].append(2)

        self.update_display()


if __name__ == "__main__":
    root = tk.Tk()
    app = BoardGUI(root)
    root.mainloop()
