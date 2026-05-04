import os
import json
import numpy as np
import torchvision.transforms as transforms
import matplotlib.pyplot as plt
from PIL import Image


X_LINES = [
    [254, 255],
    [254, 255],
    [273, 283],
    [300, 301],
    [273, 283],
    [300, 301],
    [273, 283],
]

Y_LINES = [
    [252, 262],
    [307, 317],
    [333, 334],
    [307, 317],
    [283, 284],
    [252, 262],
    [233, 234]
]


def lines2digit(digit_lines) -> str:
  digit = ""

  if sum(digit_lines) == 7:
    digit = "8"
  elif sum(digit_lines) == 2:
    digit = "1"
  elif sum(digit_lines) == 3:
    digit = "7"
  elif sum(digit_lines) == 4:
    digit = "4"
  elif sum(digit_lines) == 6:
    if digit_lines[1] == 0:
      digit = "9"
    elif digit_lines[5] == 0:
      digit = "6"
    elif digit_lines[4] == 0:
      digit = "0"
  elif sum(digit_lines) == 5:
    if digit_lines[0] == 0 and digit_lines[3] == 0:
      digit = "2"
    elif digit_lines[1] == 0 and digit_lines[5] == 0:
      digit = "5"
    elif digit_lines[0] == 0 and digit_lines[1] == 0:
      digit = "3"

  if len(digit) == 0:
    raise Exception("Digit not classified!")

  return digit



def extract_value(img, threshold=120):
  img = (img[0] > 120).int()

  first_digit_lines = []
  second_digit_lines = []
  for i in range(7):
    x1, x2 = X_LINES[i]
    y1, y2 = Y_LINES[i]

    z1, z2 = x1 + 80, x2 + 80

    val_first = int(img[y1:y2, x1:x2].sum() >= 8)
    first_digit_lines.append(val_first)

    val_second = int(img[y1:y2, z1:z2].sum() >= 8)
    second_digit_lines.append(val_second)


  first_digit = lines2digit(first_digit_lines)
  second_digit = lines2digit(second_digit_lines)

  return int(first_digit + second_digit)


def convert_date(dt: str):
    ymd = dt.split('_')[0]
    year, month, day = ymd[:4], ymd[4:6], ymd[6:]

    return day + "." + month


def get_battery_values(folder_name: str):
    transform = transforms.Compose([
        transforms.PILToTensor(),
        transforms.RandomRotation(degrees=[90, 90])
    ])

    date2val = dict()
    for filename in sorted(os.listdir(folder_name)):
        if len(filename) < 4 or filename[-4:] != '.jpg':
          continue
        im = transform(Image.open(f'{folder_name}/{filename}'))
        value = extract_value(im)
        date2val[convert_date(filename)] = value

    with open('battery_values.json', 'w') as f:
        json.dump(date2val, f)

    return date2val


def draw_battery(data, step=1, show_values=True, value_offset=2):
    x_labels = list(data.keys())
    y_values = list(data.values())
    x_indices = np.arange(len(x_labels))

    fig, ax = plt.subplots(figsize=(14, 7))

    ax.plot(x_indices, y_values,
            marker='o',
            markersize=4,
            markerfacecolor='steelblue',
            markeredgecolor='green',
            markeredgewidth=1.5,
            linewidth=2.5,
            color='blue',
            alpha=0.9)

    if show_values:
        for i, (x, y) in enumerate(zip(x_indices, y_values)):
            if i % step == 0:
                ax.text(x, y + value_offset,
                        f'{y:.1f}%' if isinstance(y, float) else f'{y}%',
                        ha='center',
                        va='bottom',
                        fontsize=8,
                        color='darkred',
                        bbox=dict(boxstyle='round,pad=0.3',
                                  facecolor='white',
                                  edgecolor='gray',
                                  alpha=0.7))

    ax.set_ylim(0, 100)
    visible_indices = x_indices[::step]
    visible_labels = x_labels[::step]

    ax.set_xticks(visible_indices)
    ax.set_xticklabels(visible_labels, rotation=45, ha='right', fontsize=10)

    ax.set_ylabel('% батареи', fontsize=12, labelpad=10)
    ax.set_xlabel('Время', fontsize=12, labelpad=10)
    ax.grid(True, alpha=0.2, linestyle='--')

    plt.tight_layout()
    plt.show()
