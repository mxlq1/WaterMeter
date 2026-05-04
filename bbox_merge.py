def _y_overlap_ratio(a, b):
    ay1, ay2 = a[1], a[3]
    by1, by2 = b[1], b[3]
    inter = max(0, min(ay2, by2) - max(ay1, by1))
    ha = max(1, ay2 - ay1)
    hb = max(1, by2 - by1)
    return inter / float(min(ha, hb))


def merge_bboxes(ocr_json, max_gap_px=15, y_overlap_thresh=0.6, y_center_tol_factor=0.5):
    input_path = ocr_json['input_path']

    rec_boxes = ocr_json['rec_boxes']
    rec_texts = ocr_json['rec_texts']

    if rec_boxes is None or rec_texts is None or len(rec_boxes) == 0 or len(rec_texts) == 0:
        return {'input_path': input_path, 'bboxes': [], 'texts': []}

    items = []
    heights = []
    for b, t in zip(rec_boxes, rec_texts):
        x1, y1, x2, y2 = int(b[0]), int(b[1]), int(b[2]), int(b[3])
        h = max(0, y2 - y1)
        cy = (y1 + y2) / 2.0
        items.append({'box': [x1, y1, x2, y2], 'text': str(t), 'cy': cy, 'h': h})
        if h > 0:
            heights.append(h)

    if len(items) == 0:
        return {'input_path': input_path, 'bboxes': [], 'texts': []}

    heights.sort()
    median_h = heights[len(heights) // 2] if heights else 1
    y_tol = max(1, int(median_h * y_center_tol_factor))

    lines = []

    for it in items:
        placed = False
        for line in lines:
            if abs(it['cy'] - line['cy']) <= y_tol:
                line['items'].append(it)

                n = len(line['items'])
                line['cy'] = (line['cy'] * (n - 1) + it['cy']) / float(n)
                placed = True
                break
        if not placed:
            lines.append({'cy': it['cy'], 'items': [it]})

    merged_boxes = []
    merged_texts = []

    for line in lines:
        row = line['items']
        if len(row) == 0:
            continue

        row.sort(key=lambda x: x['box'][0])

        cur_box = row[0]['box']
        cur_text = [row[0]['text']]

        for nxt in row[1:]:
            nb = nxt['box']
            gap = nb[0] - cur_box[2]
            y_ov = _y_overlap_ratio(cur_box, nb)

            if gap <= max_gap_px and y_ov >= y_overlap_thresh:
                cur_box = [min(cur_box[0], nb[0]), min(cur_box[1], nb[1]), max(cur_box[2], nb[2]), max(cur_box[3], nb[3])]
                cur_text.append(nxt['text'])
            else:
                merged_boxes.append(cur_box)
                merged_texts.append("".join(cur_text))
                cur_box = nb
                cur_text = [nxt['text']]

        merged_boxes.append(cur_box)
        merged_texts.append("".join(cur_text))

    return {'input_path': input_path, 'bboxes': merged_boxes, 'texts': merged_texts}

