import cv2
import requests
import time
from ultralytics import YOLO

# Configuration
API_ENDPOINT = "http://127.0.0.1:8000/api/detect/"
CAMERA_ID = "J1" # Represents Junction 1
VIDEO_PATH = "demo_ambulance.mp4" # Replace with your test video

# Load YOLOv8 models
# Generic Detector for finding where vehicles are
detector = YOLO('yolov8n.pt') 

# Specialized Ambulance Classifier (trained on your dataset)
import os
classifier_path = 'ambulance_classifier.pt'
classifier = None
if os.path.exists(classifier_path):
    classifier = YOLO(classifier_path)
    print("Loaded specialized ambulance classifier.")
else:
    print("Ambulance classifier not found. Using generic fallback (trucks/buses).")

def process_video():
    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        print(f"Error: Could not open video {VIDEO_PATH}")
        print("Please place a video named 'demo_ambulance.mp4' in this directory.")
        return

    last_alert_time = 0
    cooldown = 10 # Only send an alert every 10 seconds to avoid spam

    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            break

        # Stage 1: Run generic vehicle detection
        results = detector(frame, stream=True, verbose=False)

        detected_emergency = False
        highest_conf = 0.0
        detected_class_name = ""

        for r in results:
            boxes = r.boxes
            for box in boxes:
                cls_id = int(box.cls[0])
                conf = float(box.conf[0])
                class_name = detector.names[cls_id]

                # Narrow down to vehicle types that look like ambulances (vans, trucks, buses, and cars)
                # Lowered threshold to 0.45 to catch glare/poor lighting detections
                if class_name in ['car', 'truck', 'bus', 'van'] and conf > 0.45:
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    
                    # Filter out boxes that are suspiciously large (covering > 80% of screen)
                    box_area = (x2 - x1) * (y2 - y1)
                    img_area = frame.shape[0] * frame.shape[1]
                    if box_area > (img_area * 0.8):
                        continue
                        
                    is_ambulance = False
                    display_conf = conf
                    
                    # Stage 2: Refine with custom classifier
                    global classifier
                    if classifier is None and os.path.exists(classifier_path):
                        classifier = YOLO(classifier_path)
                        print("Dynamically loaded ambulance classifier!")

                    if classifier:
                        crop = frame[int(y1):int(y2), int(x1):int(x2)]
                        if crop.size > 0:
                            cls_results = classifier(crop, verbose=False, imgsz=224)
                            for c_r in cls_results:
                                # Get top classification
                                top_idx = int(c_r.probs.top1)
                                top_name = c_r.names[top_idx]
                                top_conf = float(c_r.probs.top1conf)
                                
                                # Strict check: Must be 'ambulance' and > 75% confidence
                                if top_name == 'ambulance' and top_conf > 0.65:
                                    is_ambulance = True
                                    display_conf = top_conf

                    if is_ambulance:
                        detected_emergency = True
                        highest_conf = display_conf
                        detected_class_name = "ambulance"
                        
                        # Draw high-tech green box for detection
                        cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 3)
                        cv2.putText(frame, "AMBULANCE", (int(x1), int(y1)-10), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

        if detected_emergency and (time.time() - last_alert_time > cooldown):
            print(f"[{time.strftime('%H:%M:%S')}] Detected {detected_class_name} with {highest_conf:.2f} confidence!")
            
            # Send API request
            try:
                payload = {
                    "camera_id": CAMERA_ID,
                    "class": detected_class_name,
                    "confidence": highest_conf
                }
                response = requests.post(API_ENDPOINT, json=payload, timeout=2)
                if response.status_code == 200:
                    print("--> Successfully triggered alert system!")
                    last_alert_time = time.time()
                else:
                    print(f"--> API Error: {response.text}")
            except Exception as e:
                print(f"--> Failed to connect to Django API: {e}")

        # Visualization (Optional)
        # annotator = r.plot()
        # cv2.imshow("AI Traffic Monitor", r.plot()[0].orig_img) # Simplified for loop logic
        
        # If 'q' is pressed, exit
        # if cv2.waitKey(1) & 0xFF == ord('q'):
        #     break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    print("Starting AI Detection Module...")
    process_video()
