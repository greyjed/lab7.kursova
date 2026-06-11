import time
import pickle
import csv
import json
import sys
from enum import Enum
from dataclasses import dataclass
from typing import List, Generator

# --- ENUM ТА DATACLASS З МИНУЛИХ ЛАБОРАТОРНИХ ---

class HealthStatus(Enum):
    HEALTHY = "Здоровий (а)"
    SICK = "Хворий (а)"
    QUARANTINE = "На карантині"


@dataclass
class ShelterConfig:
    shelter_name: str
    location: str
    max_capacity: int


# --- ФУНКТОР (БІЗНЕС-ЛОГІКА ЗІ СТАНОМ) ---

class ExpenseCalculator:
    """Функтор, що розраховує вартість утримання тварини та зберігає внутрішній стан викликів."""
    
    def __init__(self, base_rate: float):
        self.base_rate = base_rate
        self.calculations_made = 0  # Зберігаємо лічильник викликів між запитами

    def __call__(self, animal, days: int) -> float:
        self.calculations_made += 1
        
        # Додатковий коефіцієнт залежно від стану здоров'я тварини
        multiplier = 1.5 if animal._status == HealthStatus.SICK else 1.0
        return self.base_rate * days * multiplier


# --- БАЗОВИЙ ТА ДОЧІРНІ КЛАСИ ТВАРИН ---

class Animal:
    def __init__(self, name: str, age: int, status: HealthStatus = HealthStatus.HEALTHY):
        self._name = name
        self._age = age
        self._status = status
        self._is_adoptable = True if status == HealthStatus.HEALTHY else False

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str):
        if not value or not value.strip():
            raise ValueError("Ім'я не може бути порожнім!")
        self._name = value.strip()

    @property
    def age(self) -> int:
        return self._age

    @age.setter
    def age(self, value: int):
        if not isinstance(value, int) or value < 0 or value > 30:
            raise ValueError("Вік повинен бути цілим числом від 0 до 30 років!")
        self._age = value

    def __str__(self) -> str:
        adopt_status = "доступно" if self._is_adoptable else "недоступно"
        return f"Ім'я: {self._name}, Вік: {self._age}, Стан: {self._status.value} ({adopt_status})"

    def get_info(self) -> str:
        return self.__str__()

    def __add__(self, years: int) -> "Animal":
        if not isinstance(years, int):
            raise TypeError("Можна додавати лише ціле число років!")
        new_obj = self.__class__.__new__(self.__class__)
        new_obj.__dict__ = self.__dict__.copy()
        new_obj._age = min(self._age + years, 30)
        return new_obj


class Dog(Animal):
    def __init__(self, name: str, age: int, breed: str, status: HealthStatus = HealthStatus.HEALTHY):
        super().__init__(name, age, status)
        self._breed = breed

    @property
    def breed(self) -> str:
        return self._breed
    
    @breed.setter
    def breed(self, value: str):
        if not value or not value.strip():
            raise ValueError("Порода не може бути порожньою!")
        self._breed = value.strip()

    def get_info(self) -> str:
        return f"[СОБАКА] {super().get_info()}, Порода: {self._breed}"


class Cat(Animal):
    def __init__(self, name: str, age: int, is_indoor: bool, status: HealthStatus = HealthStatus.HEALTHY):
        super().__init__(name, age, status)
        self._is_indoor = is_indoor

    @property
    def is_indoor(self) -> bool:
        return self._is_indoor
    
    @is_indoor.setter
    def is_indoor(self, value: bool):
        if not isinstance(value, bool):
            raise ValueError("Тип проживання має бути логічного (True/False)!")
        self._is_indoor = value

    def get_info(self) -> str:
        type_str = "Домашній" if self._is_indoor else "Вуличний"
        return f"[КІТ] {super().get_info()}, Тип: {type_str}"


class Exotic(Animal):
    def __init__(self, name: str, age: int, origin: str, status: HealthStatus = HealthStatus.HEALTHY):
        super().__init__(name, age, status)
        self._origin = origin

    @property
    def origin(self) -> str:
        return self._origin
    
    @origin.setter
    def origin(self, value: str):
        if not value or not value.strip():
            raise ValueError("Країна походження не може бути порожньою!")
        self._origin = value.strip()

    def get_info(self) -> str:
        return f"[ЕКЗОТ] {super().get_info()}, Країна: {self._origin}"


# --- КАСТОМНИЙ ІТЕРАТОР ---

class QuarantineFilterIterator:
    """Окремий клас-ітератор, який перебирає колекцію притулку та повертає лише тварин на карантині."""
    
    def __init__(self, animals: List[Animal]):
        self.animals = animals
        self.index = 0

    def __iter__(self):
        return self

    def __next__(self) -> Animal:
        while self.index < len(self.animals):
            animal = self.animals[self.index]
            self.index += 1
            if animal._status == HealthStatus.QUARANTINE:
                return animal
        raise StopIteration


# --- КЛАС-МЕНЕДЖЕР (ПРИТУЛОК) ---

class Shelter:
    def __init__(self, config: ShelterConfig, base_rate: float = 50.0):
        self._animals: List[Animal] = []
        self.config = config
        self.cost_calculator = ExpenseCalculator(base_rate)

    def add_animal(self, animal: Animal):
        if len(self._animals) >= self.config.max_capacity:
            print(f"[Помилка] Притулок заповнений! Не вдалося додати {animal.name}")
            return False
        self._animals.append(animal)
        print(f"Успішно додано: {animal.name}")
        return True

    def __len__(self) -> int:
        return len(self._animals)

    def get_quarantine_animals(self) -> QuarantineFilterIterator:
        return QuarantineFilterIterator(self._animals)

    def generate_animals_by_pages(self, page_size: int) -> Generator[List[Animal], None, None]:
        for i in range(0, len(self._animals), page_size):
            yield self._animals[i:i + page_size]

    def __getitem__(self, idx: int) -> Animal:
        """Магічний метод для пошуку об'єкта за індексом."""
        return self._animals[idx]

    def search_by_name(self, query: str) -> List[Animal]:
        """Пошук тварин за підрядком в імені."""
        return [a for a in self._animals if query.lower() in a.name.lower()]

    def sort_animals(self, by_field: str, reverse: bool = False) -> None:
        """Сортування тварин за віком або ім'ям."""
        if by_field == "age":
            self._animals.sort(key=lambda a: a.age, reverse=reverse)
        elif by_field == "name":
            self._animals.sort(key=lambda a: a.name.lower(), reverse=reverse)

    def filter_by_status(self, status: HealthStatus) -> List[Animal]:
        """Фільтрація за статусом здоров'я."""
        return [a for a in self._animals if a._status == status]

    def save_to_pickle(self, filename: str) -> None:
        with open(filename, 'wb') as f:
            pickle.dump(self, f)
        print(f"[Pickle] Стан притулку успішно збережено у файл '{filename}'")

    @staticmethod
    def load_from_pickle(filename: str) -> "Shelter":
        with open(filename, 'rb') as f:
            shelter_obj = pickle.load(f)
        print(f"[Pickle] Стан притулку успішно відновлено")
        return shelter_obj

    def export_to_csv(self, filename: str) -> None:
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['name', 'age', 'status', 'breed_or_type'])
            for animal in self._animals:
                if isinstance(animal, Dog):
                    specific_info = animal._breed
                elif isinstance(animal, Cat):
                    specific_info = "Домашній" if animal._is_indoor else "Вуличний"
                elif isinstance(animal, Exotic):
                    specific_info = animal._origin
                else:
                    specific_info = "Не вказано"
                writer.writerow([animal.name, animal.age, animal._status.name, specific_info])
        print(f"[CSV] Звіт про тварин успішно експортовано у файл '{filename}'")

    def load_config_from_json(self, filename: str) -> None:
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
            self.config.shelter_name = data.get("shelter_name", self.config.shelter_name)
            self.config.max_capacity = data.get("max_capacity", self.config.max_capacity)
            if "base_rate" in data:
                self.cost_calculator.base_rate = data["base_rate"]
        print(f"[JSON] Нову конфігурацію успішно завантажено")

class AnimalEditor:
    """Контекстний менеджер для безпечного редагування тварини (Fault Tolerance/Rollback)."""
    def __init__(self, animal: Animal):
        self.animal = animal
        self._backup_dict = {}

    def __enter__(self):
        self._backup_dict = self.animal.__dict__.copy()
        return self.animal

    def __exit__(self, exc_type, exc_val, traceback):
        if exc_type is not None:
            self.animal.__dict__.update(self._backup_dict)
            print(f"\n[Rollback] Редагування скасовано через помилку: {exc_val}")
            return True  # Перехоплюємо виняток для стійкості програми
        else:
            print("\n[Commit] Зміни успішно застосовано до об'єкта.")
            return False
        
# --- КОНТЕКСТНИЙ МЕНЕДЖЕР ---

class QuarantineSession:
    def __init__(self, animal: Animal, timeout_seconds: int):
        self._animal = animal
        self._timeout_seconds = timeout_seconds
        self._start_time = 0.0

    def __enter__(self) -> "QuarantineSession":
        self._start_time = time.time()
        self._animal._status = HealthStatus.QUARANTINE
        self._animal._is_adoptable = False
        print(f"\n -> [ENTER] Карантин розпочато для {self._animal.name}...")
        return self

    def __exit__(self, exc_type, exc_val, traceback) -> bool:
        elapsed = time.time() - self._start_time
        if elapsed > self._timeout_seconds:
            print(f" <- [EXIT] Час вийшов (elapsed: {elapsed:.1f} сек). Статус тварини: {self._animal._status.value}.")
        else:
            self._animal._status = HealthStatus.HEALTHY
            self._animal._is_adoptable = True
            print(f" <- [EXIT] Карантин завершено вчасно (elapsed: {elapsed:.1f} сек). Статус: {self._animal._status.value}.")
        return False


# === 1. НОВИЙ КЛАС ДЛЯ КОНСОЛЬНОГО ІНТЕРФЕЙСУ (CLI) ===

class ShelterCLI:
    """Клас, що забезпечує стійкий до помилок текстовий інтерфейс користувача (Fault Tolerance)."""
    
    def __init__(self, shelter: Shelter):
        self.shelter = shelter

    def display_menu(self) -> None:
        """Виведення доступних команд."""
        print(f"\n===== МЕНЮ УПРАВЛІННЯ ПРИТУЛКОМ: '{self.shelter.config.shelter_name}' =====")
        print("1. Додати нову тварину (Собака, Кіт, Екзот)")
        print("2. Показати всіх тварин у притулку (Пагінація за допомогою генератора)")
        print("3. Показати тварин на карантині (Фільтрація кастомним ітератором)")
        print("4. Пошук тварин за іменем 🔍")
        print("5. Сортування тварин (за віком / за ім'ям) 📊")
        print("6. Фільтрація за статусом здоров'я 🩺")
        print("7. Пошук та РЕДАГУВАННЯ даних тварини (через 'with') 🛠️")
        print("8. Розрахувати витрати на утримання (Виклик функтора зі станом)")
        print("9. Запустити тестову сесію карантину (Контекстний менеджер)")
        print("10. Зберегти повний стан притулку (Pickle-серіалізація)")
        print("11. Завантажити повний стан притулку (Pickle-десеріалізація)")
        print("12. Експортувати звіт про тварин у табличний файл CSV")
        print("13. Оновити ліміти та налаштування із зовнішнього JSON")
        print("0. Вихід із програми")
        print("======================================================================")

    def run(self) -> None:
        """Головний керований нескінченний цикл інтерфейсу користувача."""
        while True:
            self.display_menu()
            choice = input("Оберіть пункт меню: ").strip()

            # Обробка винятків навколо логіки диспетчеризації команд
            try:
               match choice:
                    case "1": self._menu_add_animal()
                    case "2": self._menu_show_all_pages()
                    case "3": self._menu_show_quarantine()
                    case "4": self._menu_search_animals()    # Нове
                    case "5": self._menu_sort_animals()      # Нове
                    case "6": self._menu_filter_animals()    # Нове
                    case "7": self._menu_edit_animal()       # Нове
                    case "8": self._menu_calculate_expenses()
                    case "9": self._menu_trigger_quarantine_session()
                    case "10": self.shelter.save_to_pickle("database.pkl")
                    case "11": self.shelter = Shelter.load_from_pickle("database.pkl")
                    case "12": self.shelter.export_to_csv("animals_report.csv")
                    case "13": self.shelter.load_config_from_json("config.json")
                    case "0":
                        print("Дякуємо за використання системи. Завершення роботи...")
                        sys.exit(0)
                    case _:
                        print("[Попередження] Некоректний вибір!")
            
            except ValueError as e:
                print(f"[Помилка введення даних]: {e}. Спробуйте ще раз!")
            except FileNotFoundError:
                print("[Помилка системи]: Цільовий файл не знайдено на диску! Спочатку виконайте збереження/створення файлу.")
            except Exception as e:
                print(f"[Непередбачувана критична помилка]: {e}")

    # Внутрішні стійкі методи з валідацією введення (Fault Tolerance)
    def _menu_add_animal(self) -> None:
        print("\nТипи тварин: 1 - Собака, 2 - Кіт, 3 - Екзот")
        animal_type = input("Оберіть тип: ").strip()
        if animal_type not in ["1", "2", "3"]:
            raise ValueError("Неіснуючий тип тварини")

        name = input("Введіть ім'я тварини: ").strip()
        if not name:
            raise ValueError("Ім'я тварини не може бути порожнім")

        # Надійний внутрішній цикл для валідації числового поля (віку)
        try:
            age = int(input("Введіть вік тварини (ціле число): ").strip())
            if age < 0 or age > 30:
                raise ValueError("Вік повинен бути в межах від 0 до 30 років")
        except ValueError:
            raise ValueError("Введено некоректний вік! Очікується ціле число")

        match animal_type:
            case "1":
                breed = input("Введіть породу собаки: ").strip()
                if not breed: breed = "Метис"
                self.shelter.add_animal(Dog(name, age, breed))
            case "2":
                indoor_input = input("Кіт проживає в приміщенні? (y/n): ").strip().lower()
                is_indoor = True if indoor_input == 'y' else False
                self.shelter.add_animal(Cat(name, age, is_indoor))
            case "3":
                origin = input("Введіть країну походження екзотичної тварини: ").strip()
                if not origin: origin = "Тропіки"
                self.shelter.add_animal(Exotic(name, age, origin))

    def _menu_show_all_pages(self) -> None:
        if len(self.shelter) == 0:
            print("Притулок порожній!")
            return
        
        try:
            size = int(input("Введіть розмір сторінки пагінації (наприклад, 2): ").strip())
            if size <= 0: raise ValueError
        except ValueError:
            print("[Помилка] Розмір сторінки має бути додатним цілим числом! Встановлено за замовчуванням: 2")
            size = 2

        print(f"\n--- Вивід тварин сторінками (Генератор yield) ---")
        pages = self.shelter.generate_animals_by_pages(size)
        for num, page in enumerate(pages, 1):
            print(f"Сторінка {num}:")
            for animal in page:
                print(f"  * {animal.get_info()}")

    def _menu_show_quarantine(self) -> None:
        print("\n--- Тварини в зоні ізоляції (Кастомний ітератор) ---")
        has_items = False
        for animal in self.shelter.get_quarantine_animals():
            print(f"  [ІЗОЛЬОВАНО] {animal.get_info()}")
            has_items = True
        if not has_items:
            print("На даний момент жодна тварина не перебуває на карантині.")

    def _menu_calculate_expenses(self) -> None:
        if len(self.shelter) == 0:
            print("У притулку немає тварин для фінансового прорахунку!")
            return
        
        print("\nДоступні підопічні:")
        for idx, animal in enumerate(self.shelter._animals):
            print(f" {idx} -> {animal.name}")
            
        try:
            animal_idx = int(input("Оберіть індекс тварини: ").strip())
            if animal_idx < 0 or animal_idx >= len(self.shelter):
                raise ValueError("Некоректний індекс тварини")
            
            days = int(input("Введіть кількість днів утримання: ").strip())
            if days <= 0: raise ValueError("Кількість днів має бути більшою за 0")
        except ValueError as err:
            raise ValueError(f"Помилка введення числових значень калькулятора ({err})")

        target_animal = self.shelter._animals[animal_idx]
        cost = self.shelter.cost_calculator(target_animal, days)
        print(f"\n[Вартість]: Орієнтовна вартість утримання {target_animal.name} на {days} днів становить: {cost} грн.")
        print(f"[Стан функтора]: Усього розрахунків виконано за сесію: {self.shelter.cost_calculator.calculations_made}")

    def _menu_trigger_quarantine_session(self) -> None:
        if len(self.shelter) == 0:
            print("Немає тварин для запуску сесії карантину!")
            return
        
        print("\nОберіть тварину для тестування контекстного менеджера:")
        for idx, animal in enumerate(self.shelter._animals):
            print(f" {idx} -> {animal.name} (поточний стан: {animal._status.value})")

        try:
            animal_idx = int(input("Індекс тварини: ").strip())
            if animal_idx < 0 or animal_idx >= len(self.shelter): raise ValueError("Некоректний індекс")
            timeout = int(input("Введіть таймаут сесії в секундах (наприклад, 2): ").strip())
            duration = float(input("Введіть реальну тривалість операції огляду в сек (наприклад, 1.5): ").strip())
        except ValueError:
            raise ValueError("Всі параметри сесії мають бути числовими!")

        target_animal = self.shelter._animals[animal_idx]
        
        # Виклик збереженого контекстного менеджера з Лаб 4 всередині CLI
        with QuarantineSession(target_animal, timeout_seconds=timeout):
            print(f"  [Процес] Ветеринар проводить обстеження {target_animal.name}...")
            time.sleep(duration)

    def _menu_search_animals(self) -> None:
        query = input("\nВведіть ім'я для пошуку: ").strip()
        results = self.shelter.search_by_name(query)
        print(f"Знайдено тварин: {len(results)}")
        for animal in results:
            print(f"  -> {animal.get_info()}")

    def _menu_sort_animals(self) -> None:
        crit = input("Сортувати за: 1 - Віком, 2 - Ім'ям: ").strip()
        rev = input("За спаданням? (y/n): ").strip().lower() == 'y'
        if crit == "1":
            self.shelter.sort_animals("age", rev)
        elif crit == "2":
            self.shelter.sort_animals("name", rev)
        print("[Успішно] Список відсортовано.")

    def _menu_filter_animals(self) -> None:
        ch = input("Статус: 1-Healthy, 2-Sick, 3-Quarantine: ").strip()
        status_map = {"1": HealthStatus.HEALTHY, "2": HealthStatus.SICK, "3": HealthStatus.QUARANTINE}
        if ch in status_map:
            for animal in self.shelter.filter_by_status(status_map[ch]):
                print(f"  * {animal.get_info()}")
        else:
            print("[Помилка] Некоректний вибір.")

    def _menu_edit_animal(self) -> None:
        if len(self.shelter) == 0:
            print("У притулку немає тварин для редагування!")
            return

        for idx in range(len(self.shelter)):
            print(f" [{idx}] -> {self.shelter[idx].get_info()}")

        try:
            idx = int(input("\nВведіть індекс тварини для редагування: ").strip())
            target_animal = self.shelter[idx]  # Використовує магічний __getitem__
        except (ValueError, IndexError):
            print("[Помилка] Некоректний індекс!")
            return

        print(f"\nРедагуємо: {target_animal.name}")
        # Використання нового AnimalEditor
        with AnimalEditor(target_animal) as animal:
            new_name = input(f"Нове ім'я (поточне [{animal.name}]): ").strip()
            if new_name:
                animal.name = new_name

            new_age = input(f"Новий вік (поточний [{animal.age}]): ").strip()
            if new_age:
                animal.age = int(new_age)

# === 2. АРХІТЕКТУРНИЙ ПАТЕРН "ТОЧКА ВХОДУ" (ENTRY POINT) ===

def main():
    """Глобальна точка входу, яка ініціалізує базові об'єкти та запускає CLI."""
    # Емуляція наявності дефолтної конфігурації
    config = ShelterConfig(shelter_name="Базовий Притулок ВНТУ", location="Вінниця", max_capacity=10)
    shelter_manager = Shelter(config, base_rate=60.0)
    
    # Створення та запуск консольного додатка
    app = ShelterCLI(shelter_manager)
    app.run()


if __name__ == "__main__":
    main()