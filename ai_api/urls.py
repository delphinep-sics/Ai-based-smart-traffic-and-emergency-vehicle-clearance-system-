from django.urls import path
from .views import (
    DetectionAPIView, GPSUpdateAPIView, SignalUpdateAPIView, 
    AlertResolveAPIView, EmergencyRequestAPIView,
    WebcamDetectAPIView, StartSimulationAPIView
)

urlpatterns = [
    path('detect/', DetectionAPIView.as_view(), name='api_detect'),
    path('gps/', GPSUpdateAPIView.as_view(), name='api_gps'),
    path('signal/update/', SignalUpdateAPIView.as_view(), name='api_signal_update'),
    path('alert/resolve/', AlertResolveAPIView.as_view(), name='api_alert_resolve'),
    path('emergency-request/', EmergencyRequestAPIView.as_view(), name='api_emergency_request'),
    path('webcam-detect/', WebcamDetectAPIView.as_view(), name='api_webcam_detect'),
    path('start-sim/', StartSimulationAPIView.as_view(), name='api_start_sim'),
]
