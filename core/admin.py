from django.contrib import admin
from .models import Junction, TrafficSignal, AmbulanceRoute, Alert, VehicleDetection

admin.site.register(Junction)
admin.site.register(TrafficSignal)
admin.site.register(AmbulanceRoute)
admin.site.register(Alert)
admin.site.register(VehicleDetection)
