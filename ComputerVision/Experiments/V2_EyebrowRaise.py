import cv2
import mediapipe as mp
import time
from pathlib import Path

# Find the face model
MODEL_PATH = Path(__file__).resolve().parent.parent / "face_landmarker.task"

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

camera = cv2.VideoCapture(0)
start_time = time.time()

print("MIVO V2 - Eyebrow Raise Detection")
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

        if results.face_landmarks:
            h, w, _ = frame.shape

            for point in results.face_landmarks[0]:
                x = int(point.x * w)
                y = int(point.y * h)
                cv2.circle(frame, (x, y), 1, (0, 255, 0), -1)

            if results.face_blendshapes:
                values = {
                    item.category_name: item.score
                    for item in results.face_blendshapes[0]
                }

                inner = values.get("browInnerUp", 0)
                left = values.get("browOuterUpLeft", 0)
                right = values.get("browOuterUpRight", 0)

                cv2.putText(frame, f"Inner: {inner:.2f}",
                            (15, 35), cv2.FONT_HERSHEY_SIMPLEX,
                            0.7, (0, 0, 128), 2)

                cv2.putText(frame, f"Outer L: {left:.2f}",
                            (15, 70), cv2.FONT_HERSHEY_SIMPLEX,
                            0.7, (0, 0, 128), 2)

                cv2.putText(frame, f"Outer R: {right:.2f}",
                            (15, 105), cv2.FONT_HERSHEY_SIMPLEX,
                            0.7, (0, 0, 128), 2)

        cv2.imshow("MIVO V2 - Eyebrow Analysis", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    camera.release()
    landmarker.close()
    cv2.destroyAllWindows()