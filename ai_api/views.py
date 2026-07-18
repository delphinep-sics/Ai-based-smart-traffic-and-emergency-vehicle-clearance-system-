from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from core.models import VehicleDetection, Junction, Alert
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from django.utils import timezone
from rest_framework.permissions import AllowAny

import base64
import cv2
import numpy as np
import threading
import time
import requests
import random
import math
import logging
import os
import traceback

logger = logging.getLogger(__name__)

# Preload models globally
yolo_model = None
classifier_model = None
tf_net = None
DETECTION_HISTORY = {} # { camera_id: [recently_detected_frames] }

# Global state to keep track of revert logic for ghost ambulance
# This is a simplification; in production, you might use Redis or a model
active_junctions = {} 
junction_map = {j.id: j for j in Junction.objects.all()}

try:
    from ultralytics import YOLO
    # Preload the nano model to ensure fast inference
    yolo_model = YOLO('yolov8n.pt') 
    
    # Preload the custom ambulance classifier if it exists
    if os.path.exists('ambulance_classifier.pt'):
        classifier_model = YOLO('ambulance_classifier.pt')
    
    # Preload TensorFlow frozen graph if it exists
    PB_PATH = 'frozen_inference_graph.pb'
    PBTXT_PATH = 'label_map.pbtxt'
    if os.path.exists(PB_PATH) and os.path.exists(PBTXT_PATH):
        try:
            # OpenCV readNetFromTensorflow is most stable with both .pb and .pbtxt
            tf_net = cv2.dnn.readNetFromTensorflow(PB_PATH, PBTXT_PATH)
            tf_net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
            tf_net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
            print("Loaded TensorFlow frozen inference graph with label map.")
        except Exception as e:
            print(f"Warning: Could not load TensorFlow graph {PB_PATH}: {e}")
except ImportError:
    print("WARNING: ultralytics not installed. YOLO inference will fail.")

class DetectionAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        camera_id = request.data.get('camera_id')
        detected_class = request.data.get('class')
        confidence = float(request.data.get('confidence', 0))

        if detected_class in ['ambulance', 'fire truck']:
            # Log the detection
            detection = VehicleDetection.objects.create(
                camera_id=camera_id,
                detected_class=detected_class,
                confidence=confidence
            )

            junction = Junction.objects.first()
            if not junction:
                junction = Junction.objects.create(name="Main Street Junction", latitude=8.4912, longitude=76.9492)
            
            junction.current_status = Junction.Status.GREEN
            junction.save()

            alert_msg = f"Emergency Vehicle ({detected_class}) detected at Camera {camera_id}"
            alert = Alert.objects.create(message=alert_msg, junction=junction, severity='CRITICAL')

            channel_layer = get_channel_layer()
            async_to_sync(channel_layer.group_send)(
                f'alert_{junction.id}',
                {'type': 'send_alert', 'data': {'id': alert.id, 'message': alert_msg, 'junction': junction.name, 'time': str(timezone.now())}}
            )
            async_to_sync(channel_layer.group_send)(
                'alert_global',
                {'type': 'send_alert', 'data': {'id': alert.id, 'message': alert_msg, 'junction': junction.name, 'time': str(timezone.now())}}
            )

            return Response({"status": "Alert triggered and Signal turned Green"}, status=status.HTTP_200_OK)
        
        return Response({"status": "Ignored"}, status=status.HTTP_200_OK)

class GPSUpdateAPIView(APIView):
    def post(self, request):
        pass

class SignalUpdateAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        junction_id = request.data.get('junction_id')
        new_status = request.data.get('status')
        trigger_alert = request.data.get('trigger_alert', False)
        
        if junction_id and new_status in [Junction.Status.RED, Junction.Status.YELLOW, Junction.Status.GREEN]:
            junction = get_object_or_404(Junction, id=junction_id)
            junction.current_status = new_status
            junction.save()

            channel_layer = get_channel_layer()
            async_to_sync(channel_layer.group_send)(
                'global_map',
                {'type': 'map_update', 'data': {'type': 'signal_update', 'junction_id': junction.id, 'status': new_status}}
            )

            if trigger_alert:
                alert_msg = f"Driver Emergency! Approaching {junction.name}. Signal cleared."
                try:
                    alert = Alert.objects.create(message=alert_msg, junction=junction, severity='HIGH')
                    alert_payload = {'type': 'send_alert', 'data': {'id': alert.id, 'message': alert_msg, 'junction': junction.name, 'time': str(timezone.now())}}
                    async_to_sync(channel_layer.group_send)(f'alert_{junction.id}', alert_payload)
                    async_to_sync(channel_layer.group_send)('alert_global', alert_payload)
                except Exception as e:
                    print("Alert creation failed:", e)

            return Response({"status": f"Signal updated to {new_status}"}, status=status.HTTP_200_OK)
        return Response({"error": "Invalid data"}, status=status.HTTP_400_BAD_REQUEST)

class AlertResolveAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        alert_id = request.data.get('alert_id')
        if alert_id:
            alert = get_object_or_404(Alert, id=alert_id)
            alert.is_resolved = True
            alert.save()
            return Response({"status": "Alert resolved"}, status=status.HTTP_200_OK)
        return Response({"error": "Alert ID required"}, status=status.HTTP_400_BAD_REQUEST)

class EmergencyRequestAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        return Response({"status": "Emergency request acknowledged. Proximity scanner active."}, status=status.HTTP_200_OK)


class WebcamDetectAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        if yolo_model is None:
            return Response({"error": "YOLO model not loaded"}, status=500)
            
        b64_image = request.data.get('image')
        camera_id = request.data.get('camera_id', 'default')
        if not b64_image:
            return Response({"error": "No image provided"}, status=400)
            
        try:
            header, encoded = b64_image.split(",", 1) if "," in b64_image else ("", b64_image)
            image_data = base64.b64decode(encoded)
            np_arr = np.frombuffer(image_data, np.uint8)
            img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
            
            if img is None:
                return Response({"error": "Failed to decode image. Buffer might be corrupted."}, status=400)

            results = yolo_model(img, stream=True, verbose=False)
            
            if camera_id not in DETECTION_HISTORY:
                DETECTION_HISTORY[camera_id] = []

            detections = []
            frame_has_emergency = False
            
            for r in results:
                for box in r.boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    class_name = yolo_model.names[cls_id]
                    
                    if class_name in ['truck', 'bus', 'van'] and conf > 0.40:
                        x1, y1, x2, y2 = box.xyxy[0].tolist()
                        width, height = x2 - x1, y2 - y1
                        aspect_ratio = height / (width + 1e-6)
                        if aspect_ratio < 0.75: continue
                            
                        is_ambulance = False
                        display_conf = conf
                        
                        if classifier_model:
                            crop = img[int(y1):int(y2), int(x1):int(x2)]
                            if crop.size > 0:
                                cls_results = classifier_model(crop, verbose=False, imgsz=224)
                                for c_r in cls_results:
                                    if c_r.names[int(c_r.probs.top1)] == 'ambulance' and float(c_r.probs.top1conf) > 0.85:
                                        tf_verified = True
                                        if tf_net and not tf_net.empty():
                                            try:
                                                blob = cv2.dnn.blobFromImage(crop, size=(300, 300), swapRB=True, crop=False)
                                                tf_net.setInput(blob)
                                                tf_outs = tf_net.forward()
                                                
                                                found_id_1 = False
                                                if len(tf_outs.shape) >= 3:
                                                    num_detections = tf_outs.shape[2]
                                                    for i in range(num_detections):
                                                        try:
                                                            cls_id = int(tf_outs[0, 0, i, 1])
                                                            cls_conf = float(tf_outs[0, 0, i, 2])
                                                            if cls_id == 1 and cls_conf > 0.4:
                                                                found_id_1 = True
                                                                break
                                                        except IndexError:
                                                            continue
                                                if not found_id_1: tf_verified = False
                                            except Exception as tf_e:
                                                print(f"TF Verification failed, falling back to YOLO classifier: {tf_e}")
                                                # Fallback: trust the YOLO classifier if TF crashes
                                                tf_verified = True
                                        
                                        if tf_verified:
                                            is_ambulance = True
                                            display_conf = float(c_r.probs.top1conf)
                                            frame_has_emergency = True
                                            detections.append({"class": "ambulance", "confidence": display_conf, "bbox": [int(x1), int(y1), int(x2), int(y2)], "is_emergency": False})
            
            DETECTION_HISTORY[camera_id].append(frame_has_emergency)
            if len(DETECTION_HISTORY[camera_id]) > 5: DETECTION_HISTORY[camera_id].pop(0)
            confirmed_emergency = (sum(DETECTION_HISTORY[camera_id]) >= 4)
            
            for d in detections:
                d["is_emergency"] = confirmed_emergency
                d["status"] = "VERIFIED" if confirmed_emergency else "VERIFYING..."
                        
            return Response({"detections": detections}, status=status.HTTP_200_OK)
        except Exception as e:
            traceback.print_exc() # Print full error to console for debugging
            return Response({"error": str(e)}, status=500)


def distance_calc(lat1, lon1, lat2, lon2):
    R = 6371000
    dLat, dLon = (lat2 - lat1) * math.pi / 180, (lon2 - lon1) * math.pi / 180
    a = math.sin(dLat / 2)**2 + math.cos(lat1 * math.pi / 180) * math.cos(lat2 * math.pi / 180) * math.sin(dLon / 2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def calculate_bearing(lat1, lon1, lat2, lon2):
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_lambda = math.radians(lon2 - lon1)
    y = math.sin(delta_lambda) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(delta_lambda)
    bearing = (math.degrees(math.atan2(y, x)) + 360) % 360
    return (bearing + 90) % 360


def ghost_ambulance_worker(amb_id, route_coords, start_j, dest_j):
    channel_layer = get_channel_layer()
    junctions_on_route = []
    for j in junction_map.values():
        best_idx, best_dist = -1, 50
        for r_idx, (rLat, rLng) in enumerate(route_coords):
            d = distance_calc(j.latitude, j.longitude, rLat, rLng)
            if d < best_dist: best_dist, best_idx = d, r_idx
        if best_idx != -1: junctions_on_route.append({'junction': j, 'route_index': best_idx})
    
    time.sleep(3)
    async_to_sync(channel_layer.group_send)('global_map', {'type': 'map_update', 'data': {'type': 'route_start', 'ambulance_id': amb_id, 'route_path': route_coords, 'color': '#ff0000', 'is_ai': True, 'target_junction_id': dest_j.id}})

    first_update = True
    current_rotation = 0
    for idx, (cLat, cLng) in enumerate(route_coords):
        target_bearing = 0
        if idx < len(route_coords) - 1: target_bearing = calculate_bearing(cLat, cLng, route_coords[idx+1][0], route_coords[idx+1][1])
        elif idx > 0: target_bearing = calculate_bearing(route_coords[idx-1][0], route_coords[idx-1][1], cLat, cLng)
        
        delta = target_bearing - (current_rotation % 360)
        if delta > 180: delta -= 360
        elif delta < -180: delta += 360
        current_rotation += delta

        for jr in junctions_on_route:
            j_obj, j_idx = jr['junction'], jr['route_index']
            dist = distance_calc(cLat, cLng, j_obj.latitude, j_obj.longitude)
            is_leaving = idx >= j_idx

            if (not is_leaving and dist < 500) or (is_leaving and dist < 100):
                if j_obj.current_status != 'GREEN':
                    if j_obj.id not in active_junctions: active_junctions[j_obj.id] = j_obj.current_status
                    j_obj.current_status = 'GREEN'; j_obj.save()
                    async_to_sync(channel_layer.group_send)("global_map", {'type': 'map_update', 'data': {'type': 'signal_update', 'junction_id': j_obj.id, 'status': 'GREEN'}})
            elif (not is_leaving and dist < 600) or (is_leaving and dist < 200):
                if j_obj.current_status != 'YELLOW':
                    if j_obj.id not in active_junctions: active_junctions[j_obj.id] = j_obj.current_status
                    j_obj.current_status = 'YELLOW'; j_obj.save()
                    async_to_sync(channel_layer.group_send)("global_map", {'type': 'map_update', 'data': {'type': 'signal_update', 'junction_id': j_obj.id, 'status': 'YELLOW'}})
            elif j_obj.id in active_junctions:
                orig_status = active_junctions.pop(j_obj.id)
                j_obj.current_status = orig_status; j_obj.save()
                async_to_sync(channel_layer.group_send)("global_map", {'type': 'map_update', 'data': {'type': 'signal_update', 'junction_id': j_obj.id, 'status': orig_status}})

        pos_data = {'type': 'map_update', 'ambulance_id': amb_id, 'lat': cLat, 'lng': cLng, 'rotation': current_rotation, 'is_ai': True, 'color': '#ff0000', 'target_junction_id': dest_j.id}
        if first_update: pos_data['route_path'] = route_coords; first_update = False
        async_to_sync(channel_layer.group_send)('global_map', {'type': 'map_update', 'data': pos_data})
        time.sleep(0.5)

    async_to_sync(channel_layer.group_send)('global_map', {'type': 'map_update', 'data': {'type': 'route_end', 'ambulance_id': amb_id}})
    for j_id, orig_status in list(active_junctions.items()):
        j_c = junction_map.get(j_id)
        if j_c: 
            j_c.current_status = orig_status; j_c.save()
            async_to_sync(channel_layer.group_send)("global_map", {'type': 'map_update', 'data': {'type': 'signal_update', 'junction_id': j_id, 'status': orig_status}})


class StartSimulationAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        manual_points = request.data.get('points')
        if manual_points and len(manual_points) >= 2:
            coords_str = ";".join([f"{p[1]},{p[0]}" for p in manual_points])
            all_j = list(Junction.objects.all())
            start_j = min(all_j, key=lambda j: distance_calc(manual_points[0][0], manual_points[0][1], j.latitude, j.longitude))
            dest_j = min(all_j, key=lambda j: distance_calc(manual_points[-1][0], manual_points[-1][1], j.latitude, j.longitude))
        else:
            junctions = list(Junction.objects.all())
            if len(junctions) < 2: return Response({"error": "Not enough junctions"}, status=400)
            selected = random.sample(junctions, 2)
            start_j, dest_j = selected[0], selected[1]
            coords_str = f"{start_j.longitude},{start_j.latitude};{dest_j.longitude},{dest_j.latitude}"
        
        try:
            res = requests.get(f"https://router.project-osrm.org/route/v1/driving/{coords_str}?overview=full&geometries=geojson", timeout=5)
            data = res.json()
            if 'routes' not in data or not data['routes']: route_coords = manual_points if manual_points else [[start_j.latitude, start_j.longitude], [dest_j.latitude, dest_j.longitude]]
            else:
                coords = data['routes'][0]['geometry']['coordinates']
                full_coords = [[c[1], c[0]] for c in coords]
                # Downsample to move fastly, skip sharp edges, and reduce websocket lag
                route_coords = full_coords[::4] 
                if route_coords[-1] != full_coords[-1]: route_coords.append(full_coords[-1])
            
            amb_id = f"AI-GHOST-{random.randint(1000, 9999)}"
            threading.Thread(target=ghost_ambulance_worker, args=(amb_id, route_coords, start_j, dest_j), daemon=True).start()
            return Response({"message": "Simulation started", "ambulance_id": amb_id, "route_path": route_coords}, status=200)
        except Exception as e:
            return Response({"error": str(e)}, status=500)
