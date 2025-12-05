# BJJ Timer - Документація коду

## Архітектура

Програма складається з одного класу `BJJTimer` та використовує 2 потоки:
- **GUI thread** - tkinter event loop, обробка кліків, малювання
- **Worker thread** - відлік часу в `run_timer()`

## Структура класу

### Змінні стану
```python
self.is_running = False      # Чи запущений таймер
self.is_paused = False       # Чи на паузі
self.is_rest = False         # True=відпочинок, False=спаринг
self.current_round = 0       # Поточний раунд (0 = не почато)
self.remaining_seconds = 0   # Залишок часу в секундах
```

### Налаштування
```python
self.round_duration = 5      # Тривалість раунду (хвилини)
self.rest_duration = 1       # Тривалість відпочинку (хвилини)
self.num_rounds = 5          # Кількість раундів
```

## Ключові методи

### `__init__(self, root)`
Ініціалізація:
1. Встановлює початкові значення змінних
2. Викликає `load_settings()` - читає збережені налаштування з `~/.bjj_timer_config.json`
3. Викликає `create_widgets()` - будує GUI

### `create_widgets(self)`
Створює інтерфейс:
- 3 поля вводу (`ttk.Entry`) для налаштувань
- Великий дисплей (`tk.Label`) з часом
- 3 кнопки: Start, Pause, Reset
- Прив'язує кнопки до методів через `command=self.method_name`

### `start_timer(self)`
Запуск таймера:
```python
# 1. Читає значення з полів вводу
self.round_duration = int(self.round_entry.get())

# 2. Зберігає налаштування
self.save_settings()

# 3. Ініціалізує стан
self.is_running = True
self.current_round = 1
self.is_rest = False
self.remaining_seconds = self.round_duration * 60  # Хвилини → секунди

# 4. Запускає worker thread
self.timer_thread = threading.Thread(target=self.run_timer, daemon=True)
self.timer_thread.start()
```

**daemon=True** означає що потік автоматично завершиться при закритті програми.

### `run_timer(self)`
Головний цикл таймера (працює в окремому потоці):
```python
while self.is_running and self.current_round <= self.num_rounds:
    if not self.is_paused:
        if self.remaining_seconds > 0:
            # Відлік секунд
            self.root.after(0, self.update_display)  # Оновити GUI
            threading.Event().wait(1)                # Чекати 1 секунду
            self.remaining_seconds -= 1
        else:
            # Час вийшов - перемикаємо стани
            if not self.is_rest:
                # Закінчився спаринг
                self.play_beep(500, 800)
                if self.current_round < self.num_rounds:
                    self.is_rest = True
                    self.remaining_seconds = self.rest_duration * 60
                else:
                    # Останній раунд
                    self.is_running = False
                    self.training_complete()
            else:
                # Закінчився відпочинок
                self.play_beep(200, 1000)
                self.is_rest = False
                self.current_round += 1
                self.remaining_seconds = self.round_duration * 60
```

**Логіка:** Спаринг → Відпочинок → Спаринг → Відпочинок → ... → Завершення

### `update_display(self)`
Оновлює GUI:
```python
# Конвертує секунди в MM:SS
minutes = self.remaining_seconds // 60  # Ціла частина
seconds = self.remaining_seconds % 60   # Залишок

# Оновлює текст (02d = 2 цифри з нулем)
self.timer_label.config(text=f"{minutes:02d}:{seconds:02d}")

# Міняє колір фону
if self.is_rest:
    self.display_frame.config(bg='#2ecc71')  # Зелений
else:
    self.display_frame.config(bg='#e74c3c')  # Червоний
```

### `pause_timer(self)` та `reset_timer(self)`
```python
# Пауза - перемикає прапорець
self.is_paused = not self.is_paused

# Скидання - зупиняє таймер і обнуляє стан
self.is_running = False
self.current_round = 0
```

### `play_beep(self, duration, frequency)`
Кросплатформенний звук:
```python
if platform.system() == 'Darwin':     # macOS
    subprocess.run(['afplay', '/System/Library/Sounds/Ping.aiff'])
elif platform.system() == 'Windows':  # Windows
    winsound.Beep(frequency, duration)
else:                                  # Linux
    os.system('echo -e "\\a"')
```

## Thread Safety

**Проблема:** tkinter не можна викликати з worker thread напряму.

**Рішення:** використовувати `root.after(0, callback)` для планування виклику в GUI thread:
```python
# ❌ Небезпечно з worker thread:
self.timer_label.config(text="03:05")

# ✅ Безпечно:
self.root.after(0, self.update_display)
```

## Збереження налаштувань

Файл: `~/.bjj_timer_config.json`
```json
{
    "round_duration": 5,
    "rest_duration": 1,
    "num_rounds": 5
}
```

- `load_settings()` - читає при старті (або використовує дефолтні)
- `save_settings()` - записує при натисканні Start

## Потік виконання

```
1. __init__() → load_settings() → create_widgets()
2. Користувач натискає Start
3. start_timer() → запускає threading.Thread(run_timer)
4. run_timer() в циклі:
   - Віднімає секунди
   - Викликає root.after(0, update_display)
   - update_display() оновлює GUI в головному потоці
5. При remaining_seconds = 0 перемикає стани
6. При is_running = False цикл завершується
```

## Основні принципи

1. **Розділення потоків** - GUI і таймер працюють паралельно
2. **State machine** - стан описується `is_running`, `is_paused`, `is_rest`, `current_round`
3. **Thread-safe GUI** - оновлення тільки через `root.after()`
4. **Daemon thread** - автоматичне завершення з програмою