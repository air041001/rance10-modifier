import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
import engine


class SaveRefreshTests(unittest.TestCase):
    def test_game_numbers_follow_save_time_and_surviving_manual_saves(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            times = {'LocalSave03.asd': '2026/11/23 20:00:00',
                     'LocalSave64.asd': '2026/11/23 18:00:00',
                     'LocalSave5005.asd': '2026/11/23 21:00:00'}
            for name in times:
                (folder / name).touch()
            os.utime(folder / 'LocalSave64.asd', (1800000000, 1800000000))

            def metadata(filename):
                name = Path(filename).name
                return dict(time=times[name], comment='保存进度')

            with patch.object(engine, 'parse', side_effect=lambda data, filename: filename), \
                    patch.object(engine, 'metadata', side_effect=metadata), \
                    patch.object(engine, 'collection', return_value=(None, None, {})):
                saves = engine.list_saves(folder)
                self.assertEqual([(row['slot'], row['game_number']) for row in saves],
                                 [(5005, None), (3, 2), (64, 1)])
                self.assertTrue(engine.save_options(saves)[1].startswith('2号存档 | '))
                (folder / 'LocalSave64.asd').unlink()
                saves = engine.list_saves(folder)
                self.assertEqual([(row['slot'], row['game_number']) for row in saves],
                                 [(5005, None), (3, 1)])
                times['LocalSave64.asd'] = '2026/11/23 22:00:00'
                (folder / 'LocalSave64.asd').touch()
                saves = engine.list_saves(folder)
                self.assertEqual([(row['slot'], row['game_number']) for row in saves],
                                 [(64, 2), (5005, None), (3, 1)])

    def test_unreadable_collection_keeps_save_number_and_visible_error(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'LocalSave17.asd'
            path.touch()
            with patch.object(engine, 'parse', return_value={}), \
                    patch.object(engine, 'metadata', return_value=dict(time='2026/11/23 20:00:00', comment='')), \
                    patch.object(engine, 'collection', side_effect=ValueError('存档缺少卡牌集合')):
                saves = engine.list_saves(temp)
            self.assertEqual(saves[0]['game_number'], 1)
            self.assertEqual(engine.save_options(saves), ['1号存档 | 2026/11/23 20:00:00 | 无法读取'])
            with self.assertRaisesRegex(ValueError, '存档缺少卡牌集合'):
                engine.inspect_listed_save(saves[0], self.fail)

    def test_file_removed_during_refresh_does_not_hide_other_saves(self):
        with tempfile.TemporaryDirectory() as temp:
            disappearing = Path(temp) / 'LocalSave1.asd'
            remaining = Path(temp) / 'LocalSave2.asd'
            disappearing.write_bytes(b'old')
            remaining.write_bytes(b'new')
            original = Path.read_bytes
            def read(path):
                if path == disappearing:
                    path.unlink()
                    raise FileNotFoundError(str(path))
                return original(path)
            with patch.object(Path, 'read_bytes', read), patch.object(engine, 'parse', return_value={}), \
                    patch.object(engine, 'metadata', return_value=dict(slot=2, time='now', comment='')), \
                    patch.object(engine, 'collection', return_value=(None, None, {})):
                rows = engine.list_saves(temp)
            self.assertEqual([r['slot'] for r in rows], [2])
            self.assertTrue(remaining.is_file())


if __name__ == '__main__':
    unittest.main()
