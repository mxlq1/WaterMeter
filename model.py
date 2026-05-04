import os
import re
import shutil
from datetime import datetime
from paddleocr import PaddleOCR
from bbox_merge import merge_bboxes


class DetectorModel:
    def __init__(self):
        self.model = PaddleOCR(
            lang='ru',
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
        )

        self.uploads_path = 'image_folders/uploads'
        self.archive_path = 'image_folders/archive'

    def _extract_name_and_value(self, merged):
        texts = merged['texts']
        counter_name = texts[1] if len(texts) > 1 else None

        raw_digits = texts[2] if len(texts) > 2 else ''
        only_digits = re.sub(r'\D+', '', raw_digits)
        counter_value = only_digits[:5] if only_digits else None

        return counter_name, counter_value

    def process_file(self, filepath):
        results = self.model.predict(filepath)
        if results is None or len(results) == 0:
            full = {'input_path': filepath, 'bboxes': [], 'texts': [], 'all_text': ''}
            short = {'counter_name': None, 'counter_value': None}
            return full, short

        res = results[0]

        os.makedirs('image_folders/archive', exist_ok=True)
        res.save_to_img('image_folders/archive')
        os.remove(filepath)

        merged = merge_bboxes(res)
        counter_name, counter_value = self._extract_name_and_value(merged)

        full = {
            'input_path': merged['input_path'],
            'bboxes': merged['bboxes'],
            'texts': merged['texts'],
            'all_text': '\n'.join(merged['texts']),
        }
        short = {'counter_name': counter_name, 'counter_value': counter_value}
        return full, short

    def process_uploads(self):
        os.makedirs(self.uploads_path, exist_ok=True)
        os.makedirs(self.archive_path, exist_ok=True)

        out = []
        for name in os.listdir(self.uploads_path):
            src = os.path.join(self.uploads_path, name)
            if not os.path.isfile(src):
                continue

            full, short = self.process_file(src)
            out.append((full, short))

            ts = datetime.now().strftime('%Y%m%d_%H%M%S')
            dst = os.path.join(self.archive_path, f'{ts}_{name}')
            shutil.move(src, dst)

        return out
