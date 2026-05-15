import requests
import os
from datetime import datetime


def send_photo_to_server(image_path, server_url="http://192.168.1.34:5000/upload"):
    if not os.path.exists(image_path):
        print(f"Ошибка: Файл {image_path} не найден")
        return False

    with open(image_path, 'rb') as f:
        image_data = f.read()

    original_filename = os.path.basename(image_path)

    headers = {
        'Content-Type': 'image/jpeg',
        'X-Original-Filename': original_filename
    }

    try:
        print(f"Отправка файла {original_filename} на сервер...")
        response = requests.post(server_url, data=image_data, headers=headers, timeout=10)

        if response.status_code == 200:
            print(f"Успешно отправлено")
            print(f"Ответ сервера: {response.json()}")
            return True
        else:
            print(f"Ошибка: HTTP {response.status_code}")
            print(f"Ответ: {response.text}")
            return False

    except requests.exceptions.ConnectionError:
        print("Ошибка подключения: Сервер недоступен")
        return False
    except requests.exceptions.Timeout:
        print("Ошибка: Таймаут подключения")
        return False
    except Exception as e:
        print(f"Ошибка: {e}")
        return False


if __name__ == "__main__":
    # test_image_path = "counters/c2-2.jpg"
    test_image_path = "capture.jpg"
    send_photo_to_server(test_image_path)
