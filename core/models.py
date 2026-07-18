from django.db import models
from django.conf import settings

class Junction(models.Model):
    name = models.CharField(max_length=100)
    latitude = models.FloatField()
    longitude = models.FloatField()
    
    class Status(models.TextChoices):
        RED = 'RED', 'Red'
        GREEN = 'GREEN', 'Green'
        YELLOW = 'YELLOW', 'Yellow'
        
    current_status = models.CharField(max_length=10, choices=Status.choices, default=Status.RED)

    def __str__(self):
        return self.name

class TrafficSignal(models.Model):
    junction = models.ForeignKey(Junction, on_delete=models.CASCADE, related_name='signals')
    direction = models.CharField(max_length=50) # e.g., Northbound, Southbound
    status = models.CharField(max_length=10, choices=Junction.Status.choices, default=Junction.Status.RED)

    def __str__(self):
        return f"{self.junction.name} - {self.direction}"

class AmbulanceRoute(models.Model):
    driver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='routes')
    start_lat = models.FloatField()
    start_lon = models.FloatField()
    end_lat = models.FloatField()
    end_lon = models.FloatField()
    path_data = models.JSONField(blank=True, null=True) # stores array of coordinates
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Route for {self.driver.username} ({'Active' if self.is_active else 'Closed'})"

class Alert(models.Model):
    message = models.TextField()
    police_assigned = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='alerts')
    junction = models.ForeignKey(Junction, on_delete=models.CASCADE, related_name='alerts')
    severity = models.CharField(max_length=20, default='HIGH')
    timestamp = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False)

    def __str__(self):
        return f"Alert at {self.junction.name} - {self.timestamp}"

class VehicleDetection(models.Model):
    camera_id = models.CharField(max_length=100)
    junction = models.ForeignKey(Junction, on_delete=models.SET_NULL, null=True, blank=True)
    detected_class = models.CharField(max_length=50) # 'ambulance', 'fire truck'
    confidence = models.FloatField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.detected_class} at {self.camera_id} ({self.confidence:.2f})"
