import base64
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"ai"))
from media import vision

class VisionTests(unittest.TestCase):
    def test_invalid_responses(self):
        image=base64.b64encode(b"\x89PNG\r\n\x1a\nfixture").decode()
        model=Mock()
        for value in (None,[],{},{"message":[]},{"message":{"content":42}},{"message":{"content":" "}}):
            model.request.return_value=value
            with self.subTest(value=value),self.assertRaisesRegex(RuntimeError,"Invalid vision"):
                vision(model,"Describe",image)
        model.request.return_value={"message":{"content":"  image description  "}}
        self.assertEqual(vision(model,"Describe",image)["answer"],"image description")
