import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path


PROJECT_FOLDER = Path(__file__).resolve().parent.parent
CSV_PATH = PROJECT_FOLDER / "calibration_data.csv"

data = pd.read_csv(CSV_PATH)

measurement_columns = [
    "browInnerUp",
    "browOuterUpLeft",
    "browOuterUpRight",
    "eyeBlinkLeft",
    "eyeBlinkRight",
    "eyeSquintLeft",
    "eyeSquintRight",
    "jawOpen",
    "mouthSmileLeft",
    "mouthSmileRight"
]

print("\nNumber of recorded frames:")
print(data["trial_label"].value_counts())

print("\nAverage measurements for each gesture:")
summary = data.groupby("trial_label")[measurement_columns].agg(
    ["mean", "std", "min", "max"]
)

print("\nDetailed measurement analysis:")
print(summary.to_string())

brow_measurements = [
    "browInnerUp",
    "browOuterUpLeft",
    "browOuterUpRight"
]

print("\nBrow measurement percentiles:")

percentiles = data.groupby("trial_label")[brow_measurements].quantile(
    [0.10, 0.25, 0.50, 0.75, 0.90]
)

print(percentiles.round(4).to_string())

print("\nTesting possible thresholds:")

relaxed = data[data["trial_label"] == "relaxed"]
eyebrow = data[data["trial_label"] == "eyebrow_raise"]

for threshold in [0.15, 0.20, 0.25, 0.30, 0.35]:

    false_positives = (
        relaxed["browOuterUpLeft"] >= threshold
    ).mean() * 100

    detected = (
        eyebrow["browOuterUpLeft"] >= threshold
    ).mean() * 100

    print(
        f"Threshold {threshold:.2f} | "
        f"Relaxed falsely detected: {false_positives:.1f}% | "
        f"Eyebrow raises detected: {detected:.1f}%"
    )
relaxed_values = relaxed["browOuterUpLeft"]
eyebrow_values = eyebrow["browOuterUpLeft"]

plt.hist(relaxed_values, bins=30)
plt.show()