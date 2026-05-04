import json
from Battery.battery_detector import get_battery_values, draw_battery

if __name__ == "__main__":
    try:
        with open('battery_values.json', 'r') as f:
            data = json.load(f)
    except FileNotFoundError:
        data = get_battery_values("battery photos/uploads")

    draw_battery(data, step=1)
