
import cv2
import mediapipe as mp
import time
import csv
from pathlib import Path
from datetime import datetime

# Find the face model in the main project folder
MODEL_PATH = Path(__file__).resolve().parent.parent / "face_landmarker.task"

# CSV output goes into the main project folder
CSV_PATH = Path(__file__).resolve().parent.parent / "calibration_data.csv"

# Measurements we want to collect
MEASUREMENTS = [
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

# Keyboard labels
TRIAL_TYPES = {
    ord("1"): "relaxed",
    ord("2"): "eyebrow_raise",
    ord("3"): "normal_blink",
    ord("4"): "talking",
    ord("5"): "head_movement"
}

# MediaPipe setup
BaseOptions = mp.tasks.BaseOptions
FaceLandmarker = mp.tasks.vision.FaceLandmarker
FaceLandmarkerOptions = mp.tasks.vision.FaceLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

options = FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
    running_mode=VisionRunningMode.VIDEO,
    num_faces=1,
    output_face_blendshapes=True
)

landmarker = FaceLandmarker.create_from_options(options)

# Start webcam
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Could not access webcam.")
    landmarker.close()
    raise SystemExit

# CSV columns
headers = [
    "trial_id",
    "trial_label",
    "timestamp_ms",
    "recorded_at",
    "face_detected"
] + MEASUREMENTS

# Create CSV and write headers if it doesn't exist
file_exists = CSV_PATH.exists() and CSV_PATH.stat().st_size > 0

csv_file = open(CSV_PATH, "a", newline="", encoding="utf-8")
writer = csv.DictWriter(csv_file, fieldnames=headers)

if not file_exists:
    writer.writeheader()

print("MIVO V7 - Calibration Data Collector")
print("1: Relaxed face")
print("2: Eyebrow raise")
print("3: Normal blinking")
print("4: Talking")
print("5: Head movement")
print("0: Pause recording")
print("Q: Quit")

start_time = time.time()
active_label = None
trial_id = 0

try:
    while True:
        success, frame = camera.read()

        if not success:
            print("Could not read camera frame.")
            break

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb
        )

        timestamp_ms = int((time.time() - start_time) * 1000)

        results = landmarker.detect_for_video(
            mp_image,
            timestamp_ms
        )

        values = {}
        face_detected = bool(results.face_landmarks)

        if face_detected and results.face_blendshapes:
            values = {
                item.category_name: item.score
                for item in results.face_blendshapes[0]
            }

            # Draw facial landmarks
            h, w, _ = frame.shape

            for point in results.face_landmarks[0]:
                x = int(point.x * w)
                y = int(point.y * h)
                cv2.circle(frame, (x, y), 1, (0, 255, 0), -1)

            # Save measurements only when a trial is active
            if active_label is not None:
                row = {
                    "trial_id": trial_id,
                    "trial_label": active_label,
                    "timestamp_ms": timestamp_ms,
                    "recorded_at": datetime.now().isoformat(
                        timespec="milliseconds"
                    ),
                    "face_detected": True
                }

                for name in MEASUREMENTS:
                    row[name] = values.get(name, 0)

                writer.writerow(row)
                csv_file.flush()

        elif active_label is not None:
            # Record missing face frames too
            row = {
                "trial_id": trial_id,
                "trial_label": active_label,
                "timestamp_ms": timestamp_ms,
                "recorded_at": datetime.now().isoformat(
                    timespec="milliseconds"
                ),
                "face_detected": False
            }

            for name in MEASUREMENTS:
                row[name] = ""

            writer.writerow(row)
            csv_file.flush()

        # Display recording status
        status = active_label if active_label else "PAUSED"

        cv2.putText(
            frame,
            f"Recording: {status}",
            (15, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255),
            2
        )

        cv2.imshow("MIVO V7 - Calibration", frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):
            break

        elif key == ord("0"):
            active_label = None
            print("Recording paused.")

        elif key in TRIAL_TYPES:
            active_label = TRIAL_TYPES[key]
            trial_id += 1
            print(f"Started trial {trial_id}: {active_label}")

finally:
    camera.release()
    landmarker.close()
    csv_file.close()
    cv2.destroyAllWindows()

print(f"Calibration data saved to: {CSV_PATH}")
