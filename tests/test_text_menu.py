import io
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from make_demo import make_demo
from text_menu import TextMenu


class TextMenuTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = make_demo(Path(temporary.name))
        self.source = root / 'Исходные'
        self.target = root / 'Результат'
        self.menu = TextMenu(str(self.source))

    def run_menu(self, *answers):
        output = io.StringIO()
        with patch('builtins.input', side_effect=answers), redirect_stdout(output):
            self.menu.run()
        return output.getvalue()

    def test_mask_then_single_file_with_previous_destination(self):
        output = self.run_menu('3', '*.CSV', '../Результат', '2', '4', '', '0')
        self.assertEqual({p.name for p in self.target.iterdir()},
                         {'data_2024.csv', 'data_2025.csv', 'readme.txt'})
        self.assertIn('Скопировано файлов: 2.', output)
        self.assertIn('Скопировано файлов: 1.', output)
        for path in self.target.iterdir():
            self.assertEqual(path.read_bytes(), (self.source / path.name).read_bytes())

    def test_numbers_and_mask_use_displayed_rows(self):
        output = self.run_menu('4', '*.csv', '3', '*.txt', '2', '1', '../Результат', '0')
        self.assertIn('нет совпадений', output)
        self.assertEqual([p.name for p in self.target.iterdir()], ['data_2024.csv'])

    def test_cancel_invalid_selection_and_conflict(self):
        existing = self.target / 'readme.txt'
        existing.write_bytes(b'original')
        output = self.run_menu('2', '4 5', '2', '1', '2', '99', '2', '4', ':назад',
                               '2', '4', '../Результат', '0')
        self.assertIn('Введите номер одного файла.', output)
        self.assertIn('Выбрана папка', output)
        self.assertIn('Нет такого номера', output)
        self.assertIn('Действие отменено', output)
        self.assertIn('уже есть', output)
        self.assertEqual(existing.read_bytes(), b'original')
        self.assertIsNone(self.menu.last_destination)

    def test_navigation_refresh_and_help(self):
        output = self.run_menu('4', '*.csv', '1', '..', '5', '6', '0')
        self.assertEqual(self.menu.directory, self.source.parent)
        self.assertEqual(self.menu.mask, '*')
        self.assertIn('Вопросы программы', output)


if __name__ == '__main__':
    unittest.main()
