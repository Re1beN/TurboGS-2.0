import tkinter as tk
from tkinter import ttk, scrolledtext
import speech_recognition as sr
import pyttsx3
from datetime import datetime
import threading
import wikipedia
import random
import os
import subprocess
import platform
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
import webbrowser
import requests
import json
import time
import urllib.parse

# Настройка Википедии
wikipedia.set_lang("ru")


class TurboAssistant:
    def __init__(self, root):
        self.root = root
        self.root.title("Turbo Assistant")
        self.root.geometry("700x600")
        self.root.configure(bg='#1a1a2e')
        self.root.resizable(False, False)

        # Настройка мужского голоса
        self.engine = pyttsx3.init()
        voices = self.engine.getProperty('voices')

        # мужской голос
        for voice in voices:
            if 'male' in voice.name.lower():
                self.engine.setProperty('voice', voice.id)
                break

        self.engine.setProperty('rate', 160)  # Скорость речи

        # Инициализация распознавания речи
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()

        # Инициализация управления звуком
        self.setup_audio_control()

        # API ключи (можно получить бесплатно)
        self.weather_api_key = "your_weather_api_key"  # Получить на openweathermap.org

        # Создание интерфейса
        self.create_widgets()

        # Стартовое сообщение
        self.add_message("Турбо: Привет! Я ваш голосовой помощник. Скажите 'помощь' для списка команд.", "assistant")

    def setup_audio_control(self):
        """Настройка управления громкостью"""
        try:
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            self.volume = cast(interface, POINTER(IAudioEndpointVolume))
            self.volume_control_available = True
        except Exception as e:
            print(f"Ошибка инициализации управления звуком: {e}")
            self.volume_control_available = False

    def create_widgets(self):
        # Стили
        style = ttk.Style()
        style.theme_use('clam')

        # Настройка цветов
        bg_color = '#1a1a2e'
        text_color = '#e6e6e6'
        accent_color = '#4cc9f0'
        button_color = '#4361ee'

        style.configure('TFrame', background=bg_color)
        style.configure('TLabel', background=bg_color, foreground=text_color, font=('Helvetica', 11))
        style.configure('TButton', background=button_color, foreground=text_color,
                        font=('Helvetica', 10, 'bold'), borderwidth=0)
        style.map('TButton', background=[('active', '#3a56e5')])

        # Главный контейнер
        main_frame = ttk.Frame(self.root, padding=(20, 15))
        main_frame.pack(fill='both', expand=True)

        # Заголовок
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill='x', pady=(0, 15))

        ttk.Label(title_frame, text="TURBO", font=('Helvetica', 24, 'bold'),
                  foreground=accent_color).pack(side='left')

        # Аватар
        self.avatar_label = ttk.Label(title_frame, text="🤖", font=('Helvetica', 48),
                                      foreground=accent_color)
        self.avatar_label.pack(side='right')

        # Лог диалога
        self.dialog_log = scrolledtext.ScrolledText(
            main_frame,
            wrap=tk.WORD,
            width=65,
            height=18,
            font=('Helvetica', 10),
            bg='#16213e',
            fg=text_color,
            insertbackground=text_color,
            padx=10,
            pady=10,
            relief='flat'
        )
        self.dialog_log.pack(fill='both', expand=True)
        self.dialog_log.tag_config('assistant', foreground=accent_color)
        self.dialog_log.tag_config('user', foreground='#f72585')
        self.dialog_log.configure(state='disabled')

        # Панель кнопок
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x', pady=(15, 0))

        buttons = [
            ("🎤 Слушать", self.start_listening),
            ("🔊 Повторить", self.repeat_last),
            ("🧹 Очистить", self.clear_chat),
            ("ℹ️ Помощь", self.show_help)
        ]

        for text, cmd in buttons:
            btn = ttk.Button(button_frame, text=text, command=cmd, style='TButton')
            btn.pack(side='left', padx=5, ipadx=8, ipady=4)

        # Статус бар
        self.status_label = ttk.Label(main_frame, text="✓ Готов к работе",
                                      font=('Helvetica', 9), foreground='#4cc9f0')
        self.status_label.pack(pady=(10, 0))

    def start_listening(self):
        """Запускает поток для прослушивания"""
        thread = threading.Thread(target=self.listen_command)
        thread.daemon = True
        thread.start()

    def listen_command(self):
        """Слушает и обрабатывает команды"""
        self.update_status("🔍 Слушаю...", "#f72585")
        self.avatar_label.config(text="🎤")

        try:
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source)
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=5)

            self.update_status("⚙️ Обработка...", "#7209b7")
            self.avatar_label.config(text="🤔")

            text = self.recognizer.recognize_google(audio, language="ru-RU").lower()
            self.add_message(f"Вы: {text}", "user")
            self.process_command(text)

        except sr.UnknownValueError:
            self.add_message("Турбо: Не расслышал команду", "assistant")
            self.speak("Не расслышал команду")
        except sr.RequestError:
            self.add_message("Турбо: Ошибка соединения", "assistant")
            self.speak("Проблемы с интернетом")
        except Exception as e:
            self.add_message(f"Турбо: Ошибка ({str(e)})", "assistant")

        self.update_status("✓ Готов", "#4cc9f0")
        self.avatar_label.config(text="🤖")

    def process_command(self, command):
        """Обрабатывает команды пользователя"""
        response = ""

        # Время
        if any(x in command for x in ["время", "час"]):
            now = datetime.now()
            response = f"Сейчас {now.hour} часов {now.minute} минут"

        # Создатель
        elif any(x in command for x in ["создатель", "разработал"]):
            response = "Меня создал Арсен (Рейбен)"

        # Приветствие
        elif any(x in command for x in ["привет", "здравствуй", 'барев', "ку"]):
            response = random.choice(["Приветствую!", "Здравствуйте!", "Привет!"])

        # Управление звуком
        elif any(x in command for x in ["громче", "увеличь громкость", "прибавь звук"]):
            response = self.increase_volume()

        elif any(x in command for x in ["тише", "уменьши громкость", "убавь звук"]):
            response = self.decrease_volume()

        elif any(x in command for x in ["звук на максимум", "максимальная громкость"]):
            response = self.set_volume_max()

        elif any(x in command for x in ["выключи звук", "без звука", "ноль громкости"]):
            response = self.set_volume_mute()

        # Открытие приложений
        elif any(x in command for x in ["открой хром", "запусти хром", "открой браузер", "открой google chrome"]):
            response = self.open_chrome()

        # Поиск в интернете
        elif any(x in command for x in ["найди в интернете", "поиск в интернете", "найди в google"]):
            query = command.replace("найди в интернете", "").replace("поиск в интернете", "").replace("найди в google",
                                                                                                      "").strip()
            response = self.search_web(query)

        # Погода
        elif any(x in command for x in ["погода", "погоду", "температура"]):
            # По умолчанию Москва, можно добавить распознавание города
            city = self.extract_city(command)
            response = self.get_weather(city)

        # Новости
        elif any(x in command for x in ["новости", "последние новости", "что нового", "важные новости"]):
            response = self.open_news()

        # Пасхалки
        elif any(x in command for x in ["баран"]):
            response = random.choice(["ухади"])

        elif any(x in command for x in ["скажи что-ниюбудь на армянском", "скажи на армянском", "на армянском"]):
            response = random.choice(["вай мама джан", "бэранэт паки, "])

        elif any(x in command for x in ["скачай вирусы"]):
            response = random.choice(["Задание принято! Загрузка пошла"])

        elif any(x in command for x in ["кто такая гаянчик", 'кто такая гаян', 'кто такая гая']):
            response = random.choice(["она малакош"])

        # Математика
        elif "+" in command:
            try:
                a, b = map(float, command.split("+"))
                response = f"{a} плюс {b} равно {a + b}"
            except:
                response = "Ошибка в вычислениях"

        # Википедия
        elif command.startswith(("вики ", "википедия ")):
            query = command.split(" ", 1)[1]
            try:
                summary = wikipedia.summary(query, sentences=2)
                response = f"По запросу '{query}':\n{summary}"
            except wikipedia.exceptions.DisambiguationError as e:
                response = f"Уточните запрос. Возможные варианты: {', '.join(e.options[:3])}"
            except:
                response = "Не нашёл информацию в Википедии"

        # Неизвестная команда
        else:
            response = "Не понял команду. Скажите 'помощь' для списка команд"

        self.add_message(f"Турбо: {response}", "assistant")
        self.speak(response)

    def extract_city(self, command):
        """Извлекает название города из команды"""
        cities = ["москва", "санкт-петербург", "новосибирск", "екатеринбург", "казань",
                  "нижний новгород", "челябинск", "самара", "омск", "ростов", "уфа",
                  "красноярск", "пермь", "воронеж", "волгоград"]

        for city in cities:
            if city in command:
                return city
        return "Москва"  # город по умолчанию

    def search_web(self, query):
        """Поиск в интернете"""
        if not query:
            return "Что именно найти в интернете?"

        try:
            url = f"https://www.google.com/search?q={urllib.parse.quote(query)}"
            webbrowser.open(url)
            return f"Ищу '{query}' в Google"
        except Exception as e:
            return f"Ошибка поиска: {str(e)}"

    def get_weather(self, city="Москва"):
        """Получение погоды"""
        try:
            # Бесплатный API от OpenWeatherMap (нужно зарегистрироваться)
            # Для демонстрации используем заглушку
            if self.weather_api_key == "your_weather_api_key":
                # Заглушка с случайной погодой
                temperatures = [-5, 0, 5, 10, 15, 20, 25]
                conditions = ["солнечно", "облачно", "пасмурно", "дождь", "снег"]
                temp = random.choice(temperatures)
                condition = random.choice(conditions)

                return f"В {city} {temp}°C, {condition}. Для реальных данных установите API ключ с openweathermap.org"
            else:
                # Реальный запрос к API
                url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={self.weather_api_key}&units=metric&lang=ru"
                response = requests.get(url)
                data = response.json()

                if response.status_code == 200:
                    temp = data['main']['temp']
                    description = data['weather'][0]['description']
                    return f"В {city} {temp}°C, {description}"
                else:
                    return "Не удалось получить данные о погоде"

        except Exception as e:
            return f"Ошибка получения погоды: {str(e)}"

    def open_news(self):
        """Открывает Chrome с важными новостями"""
        try:
            # Открываем Chrome
            self.open_chrome()

            # Ждем немного для загрузки браузера
            time.sleep(2)

            # Открываем несколько вкладок с важными новостными сайтами
            news_sites = [
                "https://news.google.com",
                "https://www.rbc.ru",
                "https://www.vedomosti.ru",
                "https://lenta.ru",
                "https://tass.ru"
            ]

            # Открываем первую вкладку с Google News (основную)
            webbrowser.open(news_sites[0])

            # Открываем остальные сайты в новых вкладках
            for site in news_sites[1:3]:  # Открываем только 2 дополнительных сайта
                webbrowser.open_new_tab(site)

            return "Открываю самые важные новости в Chrome. Смотрю Google News, РБК и Ведомости"

        except Exception as e:
            return f"Ошибка открытия новостей: {str(e)}"

    def increase_volume(self):
        """Увеличивает громкость"""
        if not self.volume_control_available:
            return "Управление звуком недоступно"

        try:
            current_volume = self.volume.GetMasterVolumeLevelScalar()
            new_volume = min(1.0, current_volume + 0.2)  # Увеличиваем на 20%
            self.volume.SetMasterVolumeLevelScalar(new_volume, None)
            return f"Громкость увеличена до {int(new_volume * 100)}%"
        except Exception as e:
            return f"Ошибка изменения громкости: {str(e)}"

    def decrease_volume(self):
        """Уменьшает громкость"""
        if not self.volume_control_available:
            return "Управление звуком недоступно"

        try:
            current_volume = self.volume.GetMasterVolumeLevelScalar()
            new_volume = max(0.0, current_volume - 0.2)  # Уменьшаем на 20%
            self.volume.SetMasterVolumeLevelScalar(new_volume, None)
            return f"Громкость уменьшена до {int(new_volume * 100)}%"
        except Exception as e:
            return f"Ошибка изменения громкости: {str(e)}"

    def set_volume_max(self):
        """Устанавливает максимальную громкость"""
        if not self.volume_control_available:
            return "Управление звуком недоступно"

        try:
            self.volume.SetMasterVolumeLevelScalar(1.0, None)
            return "Громкость установлена на максимум"
        except Exception as e:
            return f"Ошибка изменения громкости: {str(e)}"

    def set_volume_mute(self):
        """Выключает звук"""
        if not self.volume_control_available:
            return "Управление звуком недоступно"

        try:
            self.volume.SetMasterVolumeLevelScalar(0.0, None)
            return "Звук выключен"
        except Exception as e:
            return f"Ошибка изменения громкости: {str(e)}"

    def open_chrome(self):
        """Открывает Google Chrome"""
        try:
            system = platform.system()

            if system == "Windows":
                # Для Windows
                subprocess.Popen(['start', 'chrome'], shell=True)
            elif system == "Darwin":
                # Для macOS
                subprocess.Popen(['open', '-a', 'Google Chrome'])
            else:
                # Для Linux
                subprocess.Popen(['google-chrome'])

            return "Открываю Google Chrome"
        except Exception as e:
            return f"Не удалось открыть Chrome: {str(e)}"

    def speak(self, text):
        """Озвучивает текст мужским голосом"""
        self.engine.say(text)
        self.engine.runAndWait()

    def add_message(self, text, sender):
        """Добавляет сообщение в чат"""
        self.dialog_log.configure(state='normal')
        self.dialog_log.insert(tk.END, text + "\n", sender)
        self.dialog_log.see(tk.END)
        self.dialog_log.configure(state='disabled')

    def repeat_last(self):
        """Повторяет последний ответ"""
        last_msg = self.dialog_log.get("end-2l linestart", "end-1c")
        if "Турбо:" in last_msg:
            self.speak(last_msg.replace("Турбо:", "").strip())

    def clear_chat(self):
        """Очищает историю чата"""
        self.dialog_log.configure(state='normal')
        self.dialog_log.delete(1.0, tk.END)
        self.dialog_log.insert(tk.END, "Турбо: Чем могу помочь?\n", "assistant")
        self.dialog_log.configure(state='disabled')

    def show_help(self):
        """Показывает справку по командам"""
        help_text = """
        Доступные команды:
          НА РУССКОМ
        • Привет / Здравствуй
        • Сколько времени / Который час
        • Кто тебя создал
        • Вики [запрос] - поиск в Википедии
        • [число] + [число] - сложение

        УПРАВЛЕНИЕ КОМПЬЮТЕРОМ:
        • Громче / Увеличь громкость
        • Тише / Уменьши громкость
        • Звук на максимум
        • Выключи звук
        • Открой Хром / Запусти браузер

        ИНТЕРНЕТ И НОВОСТИ:
        • Найди в интернете [запрос]
        • Погода [город] / Какая погода
        • Новости / Последние новости / Важные новости

        // НА АРМЯНСКОМ//
        * в разработке
        • /// ПАСХАЛКИ САМИ ИЩИТЕ///
        """
        self.add_message(f"Турбо: {help_text}", "assistant")
        self.speak("Вот список доступных команд")

    def update_status(self, text, color):
        """Обновляет статус бар"""
        self.status_label.config(text=text, foreground=color)


if __name__ == "__main__":
    root = tk.Tk()
    app = TurboAssistant(root)
    root.mainloop()