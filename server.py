from flask import Flask, request, jsonify
import os
import re
import json
import sqlite3
import shutil
from datetime import datetime
from model import DetectorModel

app = Flask(__name__)
UPLOAD_FOLDER = 'image_folders/uploads'
DB_PATH = 'detector_results.db'

detector_model = DetectorModel()


def sanitize_filename(filename):
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    if len(filename) > 255:
        name, ext = os.path.splitext(filename)
        filename = name[:250] + ext
    return filename


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS image_results (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              processed_date TEXT NOT NULL,
              processed_at TEXT NOT NULL,
              original_filename TEXT NOT NULL,
              saved_filename TEXT NOT NULL,
              counter_name TEXT,
              counter_value TEXT,
              status TEXT NOT NULL,
              error TEXT,
              model_output_json TEXT
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


init_db()


def save_result_to_db(
    *,
    processed_date: str,
    processed_at: str,
    original_filename: str,
    saved_filename: str,
    counter_name: str | None,
    counter_value: str | None,
    status: str,
    error: str | None,
    model_output: dict | None,
) -> int:
    conn = get_db_connection()
    try:
        cur = conn.execute(
            """
            INSERT INTO image_results
              (processed_date, processed_at, original_filename, saved_filename,
               counter_name, counter_value, status, error, model_output_json)
            VALUES
              (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                processed_date,
                processed_at,
                original_filename,
                saved_filename,
                counter_name,
                counter_value,
                status,
                error,
                json.dumps(model_output, ensure_ascii=False) if model_output is not None else None,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


@app.route("/")
def home():
    return "<h1>Главная страница</h1><p>Д</p>"


@app.route('/upload', methods=['POST'])
def upload_image():
    try:
        if not request.data:
            return jsonify({'error': 'No data received'}), 400

        if request.content_type != 'image/jpeg':
            return jsonify({'error': 'Invalid content type. Expected image/jpeg'}), 400

        original_filename = request.headers.get('X-Original-Filename', 'unknown.jpg')
        original_filename = sanitize_filename(original_filename)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        name_without_ext, ext = os.path.splitext(original_filename)
        if not ext:
            ext = '.jpg'
        saved_filename = f"{timestamp}_{name_without_ext}{ext}"

        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        filepath = os.path.join(UPLOAD_FOLDER, saved_filename)

        with open(filepath, 'wb') as f:
            f.write(request.data)

        print(f"Получено изображение: {len(request.data)} байт")
        print(f"Сохранено как: {saved_filename}")

        processed_at_dt = datetime.now()
        processed_at = processed_at_dt.isoformat(timespec='seconds')
        processed_date = processed_at_dt.strftime('%d.%m.%Y')

        record_id = None
        try:
            full, short = detector_model.process_file(filepath)

            record_id = save_result_to_db(
                processed_date=processed_date,
                processed_at=processed_at,
                original_filename=original_filename,
                saved_filename=saved_filename,
                counter_name=short['counter_name'],
                counter_value=short['counter_value'],
                status='processed',
                error=None,
                model_output={
                    'full': full,
                    'short': short,
                },
            )

            os.makedirs('image_folders/archive', exist_ok=True)
            dst = os.path.join('image_folders/archive', saved_filename)
            shutil.move(filepath, dst)

        except Exception as e:
            record_id = save_result_to_db(
                processed_date=processed_date,
                processed_at=processed_at,
                original_filename=original_filename,
                saved_filename=saved_filename,
                counter_name=None,
                counter_value=None,
                status='error',
                error=str(e),
                model_output=None,
            )
            raise

        return jsonify({
            'status': 'received',
            'record_id': record_id,
            'message': 'Image received. Result saved to database.'
        })

    except Exception as e:
        print(f"Ошибка при загрузке: {str(e)}")
        return jsonify({'error': str(e)}), 500



if __name__ == '__main__':
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs('image_folders/archive', exist_ok=True)
    init_db()

    try:
        app.run(host='0.0.0.0', port=5000, debug=False)
    except KeyboardInterrupt:
        print()