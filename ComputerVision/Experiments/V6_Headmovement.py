
import cv2
import mediapipe as mp
import time
import numpy as np
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parent.parent / "face_landmarker.task"

BaseOptions = mp.tasks.BaseOptions
FaceLandmarker = mp.tasks.vision.FaceLandmarker
FaceLandmarkerOptions = mp.tasks.vision.FaceLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

options = FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
    running_mode=VisionRunningMode.VIDEO,
    num_faces=1
)

landmarker = FaceLandmarker.create_from_options(options)
camera = cv2.VideoCapture(0)
start_time = time.time()

# Approximate 3D face reference points
model_points = np.array([
    (0.0, 0.0, 0.0),
    (0.0, -330.0, -65.0),
    (-225.0, 170.0, -135.0),
    (225.0, 170.0, -135.0),
    (-150.0, -150.0, -125.0),
    (150.0, -150.0, -125.0)
], dtype=np.float64)

# Corresponding face landmark indices
landmark_indices = [1, 152, 263, 33, 287, 57]

print("MIVO V6 - Head Movement Analysis")
print("Press Q to quit")

try:
    while True:
        success, frame = camera.read()
        if not success:
            break

        h, w, _ = frame.shape

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb
        )

        timestamp = int((time.time() - start_time) * 1000)
        results = landmarker.detect_for_video(mp_image, timestamp)

        if results.face_landmarks:
            face = results.face_landmarks[0]

            image_points = np.array([
                (face[i].x * w, face[i].y * h)
                for i in landmark_indices
            ], dtype=np.float64)

            focal_length = w
            center = (w / 2, h / 2)

            camera_matrix = np.array([
                [focal_length, 0, center[0]],
                [0, focal_length, center[1]],
                [0, 0, 1]
            ], dtype=np.float64)

            distortion = np.zeros((4, 1))

            success, rotation_vector, translation_vector = (
                cv2.solvePnP(
                    model_points,
                    image_points,
                    camera_matrix,
                    distortion,
                    flags=cv2.SOLVEPNP_ITERATIVE
                )
            )

            if success:
                rotation_matrix, _ = cv2.Rodrigues(rotation_vector)

                angles = cv2.RQDecomp3x3(rotation_matrix)[0]

                pitch, yaw, roll = angles

                cv2.putText(
                    frame, f"Pitch: {pitch:.1f}",
                    (15, 40), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (255, 255, 0), 2
                )

                cv2.putText(
                    frame, f"Yaw: {yaw:.1f}",
                    (15, 80), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (255, 255, 0), 2
                )

                cv2.putText(
                    frame, f"Roll: {roll:.1f}",
                    (15, 120), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (255, 255, 0), 2
                )

                for x, y in image_points.astype(int):
                    cv2.circle(frame, (x, y), 4, (0, 255, 0), -1)

        cv2.imshow("MIVO V6 - Head Movement", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    camera.release()
    landmarker.close()
    cv2.destroyAllWindows()
