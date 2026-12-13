import cv2
import mediapipe as mp
import time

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
    exit()

start_time = time.time()

print("MIVO Facial Analysis Started")
print("Press Q to quit")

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

    results = landmarker.detect_for_video(
        mp_image,
        timestamp
    )

    if results.face_landmarks:

        # Draw facial landmarks
        for face in results.face_landmarks:
            h, w, _ = frame.shape

            for point in face:
                x = int(point.x * w)
                y = int(point.y * h)

                cv2.circle(frame, (x, y), 1, (255, 171, 217), -1) #for pink color write (255, 0, 255) instead of (0, 255, 0)

        # Extract blendshape scores
        if results.face_blendshapes:

            blendshapes = results.face_blendshapes[0]

            values = {
                item.category_name: item.score
                for item in blendshapes
            }

            # Display selected measurements
            measurements = [
                "browInnerUp",
                "browOuterUpLeft",
                "browOuterUpRight",
                "eyeBlinkLeft",
                "eyeBlinkRight",
                "jawOpen",
                "mouthSmileLeft",
                "mouthSmileRight"
            ]

            y_position = 35

            for name in measurements:

                score = values.get(name, 0)

                text = f"{name}: {score:.2f}"

                cv2.putText(
                    frame,
                    text,
                    (15, y_position),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (15, 1, 38), #this is a dark blue color
                    2
                )

                y_position += 30

    cv2.imshow("MIVO - Facial Analysis", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

camera.release()
landmarker.close()
cv2.destroyAllWindows()
