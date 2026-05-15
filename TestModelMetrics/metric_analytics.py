from model_test import DetectorModelTest
from Levenshtein import distance as levenstein
import pandas as pd
import matplotlib.pyplot as plt
import os

if not os.path.exists('metrics.json'):
    detector = DetectorModelTest()
    detector.process_folder('meter_photos')

df = pd.read_json('metrics.json')

df['y_true'] = df['y_true'].astype(str).str[:3]
df['y_pred'] = df['y_pred'].astype(str).str[:3]

df['distance'] = list(map(levenstein, df['y_true'], df['y_pred']))

distance_counts = df['distance'].value_counts()
total = len(df)
percentages = (distance_counts / total * 100).round(1)

ax = distance_counts.plot(kind='bar', colormap='viridis', figsize=(10, 6))
plt.xlabel('Расстояние')
plt.ylabel('Количество')

for i, (distance, count) in enumerate(distance_counts.items()):
    pct = percentages[distance]
    ax.text(i, count + 0.5, f'{count}\n({pct}%)',
            ha='center', va='bottom', fontsize=10)

plt.show()
