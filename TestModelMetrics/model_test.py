import json
import os
import re
from paddleocr import PaddleOCR
from Levenshtein import distance as levenstein


class DetectorModelTest:
    def __init__(self):
        self.model = PaddleOCR(
            lang='ru',
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
        )

        # self.uploads_path = 'image_folders/uploads'
        # self.archive_path = 'image_folders/archive'

    def _extract_preds(self, merged):
        texts = merged['rec_texts']
        # counter_name = texts[1] if len(texts) > 1 else None

        # raw_digits = texts[2] if len(texts) > 2 else ''
        # only_digits = re.sub(r'\D+', '', raw_digits)
        # counter_value = only_digits[:5] if only_digits else None

        texts_only_numbers = list(map(
            lambda x: re.sub(r'\D+', '', x),
            texts
        ))

        return texts_only_numbers

    def _extract_true_values(self, filepath):
        # print(f'filepath: {filepath}')
        _, file_id, _, predec, postdec = filepath.split('\\')[-1].split('.')[0].split('_')
        y_true = max(0, 5 - len(predec)) * '0' + predec + postdec

        return file_id, y_true

    def process_file(self, filepath):
        results = self.model.predict(filepath)
        file_id, y_true = self._extract_true_values(filepath)

        if results is None or len(results) == 0:
            return {'y_pred': '', 'y_true': y_true, 'distance': 1_000_000_000}

        res = results[0]

        numbers = self._extract_preds(res)

        mn_dist, y_pred = 1_000_000_000, ''
        for i, y_cur in enumerate(numbers):
            if len(y_cur) > 0:
                cur_dist = levenstein(y_cur, y_true)

                if cur_dist < mn_dist:
                    mn_dist = cur_dist
                    y_pred = y_cur

        return {'filepath': filepath,'y_pred': y_pred, 'y_true': y_true, 'distance': mn_dist}


    def process_folder(self, folder, save_result=True):
        # folder = '/content/meter_photos'
        ans = []
        n = len(os.listdir(folder))
        for i, name in enumerate(os.listdir(folder)):
            src = os.path.join(folder, name)
            if i % 10 == 0:
                print(f'Processing file {src}, i = {i} out of {n}')
            if not os.path.isfile(src):
                continue

            res = self.process_file(src)
            ans.append(res)

        if save_result:
            with open('metrics.json', 'w') as file:
                json.dump(ans, file)

        return ans
