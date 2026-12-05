"""Файловый менеджер с нумерованным меню. Запуск: python text_menu.py [каталог]."""
import argparse
from pathlib import Path

from fileops import (
    DirectoryEntry, FileError, copy_files, list_directory, matches_mask, resolve_directory,
)


MENU = """1  Сменить каталог       2  Копировать один файл      3  Копировать группу по маске
4  Фильтр списка         5  Обновить список           6  Справка       0  Выход"""

HELP = """Введите номер пункта и нажмите Enter. Вопросы программы появляются по одному.
1 — укажите путь к папке. Для перехода на уровень выше введите две точки.
2 — для копирования одного файла введите номер его строки.
3 — задайте маску имён. Звёздочка означает любое число символов, ? — один.
4 — задайте фильтр отображения. Пустая строка вернёт полный список.
Оба способа копирования работают с видимыми файлами. Папки копировать нельзя.
Путь назначения вводите без кавычек, даже если в нём есть пробелы.
Enter принимает предложенную папку назначения после первого успешного копирования.
В любом запросе введите :назад для отмены. Существующие файлы сохраняются."""


class Cancelled(Exception):
    """Пользователь вернулся из подменю без выполнения операции."""


def ask(prompt: str) -> str:
    value = input(prompt).strip()
    if value == ':назад':
        raise Cancelled
    return value


def file_by_number(entries: list[DirectoryEntry], answer: str) -> str:
    if not answer.isdecimal():
        raise FileError('Введите номер одного файла.')
    for number, entry in enumerate(entries, 1):
        if str(number) == answer:
            if entry.is_dir:
                raise FileError(f'Выбрана папка «{entry.name}». Укажите номер файла.')
            return entry.name
    raise FileError(f'Нет такого номера в списке: {answer}')


class TextMenu:
    def __init__(self, directory: str):
        self.directory = resolve_directory(Path.cwd(), directory)
        self.mask = '*'
        self.last_destination = None

    def show(self, entries: list[DirectoryEntry]) -> None:
        print(f'\nКаталог: {self.directory}\nФильтр: {self.mask}')
        print('  №  Изменён             Размер, байт  Имя')
        for number, entry in enumerate(entries, 1):
            size = 'папка' if entry.is_dir else str(entry.size)
            print(f'{number:>3}  {entry.formatted_modified_time}  {size:>12}  {entry.name}')
        if not entries:
            print('Список пуст.')
        print('\n' + MENU)

    def copy(self, names: list[str]) -> str:
        default = f' [Enter — {self.last_destination}]' if self.last_destination else ''
        value = ask(f'Выбрано файлов: {len(names)}. Каталог назначения{default}: ')
        if not value and self.last_destination is None:
            raise FileError('Укажите существующую папку назначения.')
        destination = resolve_directory(self.directory, value or str(self.last_destination))
        copied = copy_files(self.directory, names, destination)
        self.last_destination = destination
        return f'Скопировано файлов: {len(copied)}. Каталог: {destination}'

    def dispatch(self, choice: str, entries: list[DirectoryEntry]) -> str:
        if choice == '1':
            path = ask('Новый каталог (.. — на уровень выше): ')
            if not path:
                raise FileError('Введите путь к каталогу.')
            directory = resolve_directory(self.directory, path)
            list_directory(directory)
            self.directory = directory
            self.mask = '*'
        elif choice == '2':
            name = file_by_number(entries, ask('Номер файла: '))
            return self.copy([name])
        elif choice == '3':
            mask = ask('Маска файлов: ')
            names = [entry.name for entry in entries if not entry.is_dir and matches_mask(entry.name, mask)]
            if not names:
                raise FileError('Среди показанных файлов нет совпадений.')
            return self.copy(names)
        elif choice == '4':
            self.mask = ask('Фильтр (Enter — показать всё): ') or '*'
        elif choice == '6':
            return HELP
        elif choice != '5':
            raise FileError('Введите номер пункта от 0 до 6.')
        return ''

    def run(self) -> None:
        message = ''
        while True:
            try:
                entries = list_directory(self.directory, self.mask)
            except FileError as error:
                entries = []
                print(error)
            self.show(entries)
            if message:
                print('\n' + message)
            choice = input('\nПункт меню: ').strip()
            if choice == '0':
                return
            try:
                message = self.dispatch(choice, entries)
            except Cancelled:
                message = 'Действие отменено.'
            except FileError as error:
                message = f'Ошибка: {error}'


def main() -> None:
    parser = argparse.ArgumentParser(description='Копирование файлов — текстовое меню')
    parser.add_argument('directory', nargs='?', default='.')
    args = parser.parse_args()
    try:
        TextMenu(args.directory).run()
    except FileError as error:
        parser.exit(1, f'{error}\n')
    except (EOFError, KeyboardInterrupt):
        print('\nВыход.')


if __name__ == '__main__':
    main()
