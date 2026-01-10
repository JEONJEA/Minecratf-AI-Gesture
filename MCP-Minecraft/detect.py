import cv2
import mediapipe as mp
import time
import socket
import json

HOST = '127.0.0.1'
PORT = 3105
try:
    upload_client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    upload_client.connect((HOST, PORT))
    print("✅ IoT 서버 연결 성공")
except Exception as e:
    print(f"❌ 서버 연결 실패: {e}")

def send_cin(con, msg):
    try:
        with open("current_gesture.txt", "w") as f:
            f.write(msg)
        print(f"📡 [데모] 로컬 기록 완료: {msg}")
    except Exception as e:
        print(f"파일 저장 실패: {e}")
last_send_time = 0
SEND_COOLDOWN = 2  

BaseOptions = mp.tasks.BaseOptions
GestureRecognizer = mp.tasks.vision.GestureRecognizer
GestureRecognizerOptions = mp.tasks.vision.GestureRecognizerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

def result_callback(result, output_image, timestamp_ms):
    global last_send_time
    
    if result.gestures and len(result.gestures) > 0:
        gesture_name = result.gestures[0][0].category_name
        current_time = time.time()
        
        if gesture_name != "None" and (current_time - last_send_time > 1.5):
            send_cin("emotion", gesture_name) 
            last_send_time = current_time
    else:
        with open("current_gesture.txt", "w") as f:
            f.write("Neutral")

options = GestureRecognizerOptions(
    base_options=BaseOptions(model_asset_path='gesture_recognizer.task'),
    running_mode=VisionRunningMode.LIVE_STREAM,
    result_callback=result_callback
)

cap = cv2.VideoCapture(0)
with GestureRecognizer.create_from_options(options) as recognizer:
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret: break

        frame = cv2.flip(frame, 1) 
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame)
        recognizer.recognize_async(mp_image, int(time.time() * 1000))

        cv2.putText(frame, "REHAB MODE: Show Hand", (10, 50), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        
        cv2.imshow('Rehab Support Cam', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'): break

cap.release()
cv2.destroyAllWindows()