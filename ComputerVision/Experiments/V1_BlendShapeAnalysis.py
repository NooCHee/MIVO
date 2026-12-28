
import cv2
import mediapipe as mp
import time
from websockets.sync.client import connect

# Connect to MIVO Gesture Server
gesture_connection = connect("ws://localhost:8765")
gesture_connection.send("PYTHON")
print("Connected to MIVO AAC")

# MediaPipe setup
BaseOptions = mp.tasks.BaseOptions
FaceLandmarker = mp.tasks.vision.FaceLandmarker
FaceLandmarkerOptions = mp.tasks.vision.FaceLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

options = FaceLandmarkerOptions(
    base_options=BaseOptions(
        model_asset_path="face_landmarker.task"
    ),
    running_mode=VisionRunningMode.VIDEO,
    num_faces=1,
    output_face_blendshapes=True
)

# Load AI
landmarker = FaceLandmarker.create_from_options(options)

# Webcam
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Camera unavailable")
    landmarker.close()
    gesture_connection.close()
    exit()

start_time = time.time()

print("MIVO Facial Analysis Started")
print("Press Q to quit")

# Gesture control settings
last_sent_gesture = "NEUTRAL"
last_trigger_time = 0
GESTURE_COOLDOWN = 1.0

while True:

    success, frame = camera.read()

    if not success:
        break

    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    mp_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,   
        data=rgb_frame
    )

    timestamp = int((time.time() - start_time) * 1000)

    results = landmarker.detect_for_video(mp_image, timestamp)

    if results.face_landmarks:

        # Draw facial landmarks
        for face in results.face_landmarks:
            h, w, _ = frame.shape

            for point in face:
                x = int(point.x * w)
                y = int(point.y * h)
                cv2.circle(frame, (x, y), 1, (255, 171, 217), -1)

        # Extract blendshape scores
        if results.face_blendshapes:

            blendshapes = results.face_blendshapes[0]

            values = {
                item.category_name: item.score
                for item in blendshapes
            }

            # Display measurements
            measurements = [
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

            y_position = 35

            for name in measurements:
                score = values.get(name, 0)
                text = f"{name}: {score:.2f}"

                cv2.putText(
                    frame, text, (15, y_position),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (15, 1, 38), 2
                )

                y_position += 30

            # Gesture detection
            eyebrow = (
                values.get("browInnerUp", 0) > 0.35 or
                (
                    values.get("browOuterUpLeft", 0) > 0.35 and
                    values.get("browOuterUpRight", 0) > 0.35
                )
            )

            squint = (
                values.get("eyeSquintLeft", 0) > 0.45 and
                values.get("eyeSquintRight", 0) > 0.45
            )

            # blink = (
            #     values.get("eyeBlinkLeft", 0) > 0.65 and
            #     values.get("eyeBlinkRight", 0) > 0.65
            # )

            smile = (
                values.get("mouthSmileLeft", 0) > 0.45 and
                values.get("mouthSmileRight", 0) > 0.45
            )

            gesture = "NEUTRAL"

            if eyebrow:
                gesture = "EYEBROWS RAISED"
            elif squint:
                gesture = "SQUINT"
            # elif blink:
            #     gesture = "BLINK"
            elif smile:
                gesture = "SMILE"

            # Send each gesture once until neutral returns
            current_time = time.time()

            if (
                gesture != "NEUTRAL"
                and last_sent_gesture == "NEUTRAL"
                and current_time - last_trigger_time >= GESTURE_COOLDOWN
            ):
                gesture_connection.send(gesture)
                last_sent_gesture = gesture
                last_trigger_time = current_time

            elif gesture == "NEUTRAL":
                last_sent_gesture = "NEUTRAL"

            # Display detected gesture
            cv2.putText(
                frame, f"GESTURE: {gesture}",
                (15, frame.shape[0] - 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                (255, 0, 255), 2
            )

    cv2.imshow("MIVO - Facial Analysis", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

camera.release()
landmarker.close()
gesture_connection.close()
cv2.destroyAllWindows()
