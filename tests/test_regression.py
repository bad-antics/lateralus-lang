import unittest
from lateralus_lang.notebook import Notebook

class TestNotebookModifiedAt(unittest.TestCase):
    def test_modified_at_preserved(self):
        saved = {'created_at': '2024-02-01T08:00:00+00:00', 'modified_at': '2024-02-02T17:25:00+00:00'}
        reopened = Notebook.from_dict(saved)
        self.assertEqual(reopened.created_at, saved['created_at'])
        self.assertEqual(reopened.modified_at, saved['modified_at'])

if __name__ == '__main__':
    unittest.main()