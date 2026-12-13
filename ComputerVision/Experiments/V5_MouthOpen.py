
import cv2
import mediapipe as mp
import time
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parent.parent / "face_landmarker.task"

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
camera = cv2.VideoCapture(0)
start_time = time.time()

print("MIVO V5 - Mouth Movement Analysis")
print("Press Q to quit")

try:
    while True:
        success, frame = camera.read()
        if not success:
            break

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb
        )

        timestamp = int((time.time() - start_time) * 1000)
        results = landmarker.detect_for_video(mp_image, timestamp)

        if results.face_landmarks and results.face_blendshapes:
            h, w, _ = frame.shape

            for point in results.face_landmarks[0]:
                cv2.circle(
                    frame,
                    (int(point.x * w), int(point.y * h)),
                    1, (0, 255, 0), -1
                )

            values = {
                item.category_name: item.score
                for item in results.face_blendshapes[0]
            }

            jaw = values.get("jawOpen", 0)
            smile_left = values.get("mouthSmileLeft", 0)
            smile_right = values.get("mouthSmileRight", 0)

            cv2.putText(
                frame, f"Jaw Open: {jaw:.2f}",
                (15, 40), cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (255, 255, 0), 2
            )

            cv2.putText(
                frame, f"Smile Left: {smile_left:.2f}",
                (15, 80), cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (255, 255, 0), 2
            )

            cv2.putText(
                frame, f"Smile Right: {smile_right:.2f}",
                (15, 120), cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (255, 255, 0), 2
            )

        cv2.imshow("MIVO V5 - Mouth Analysis", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    camera.release()
    landmarker.close()
    cv2.destroyAllWindows()
