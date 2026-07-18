from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        POLICE = "POLICE", "Traffic Police"
        DRIVER = "DRIVER", "Ambulance Driver"

    role = models.CharField(max_length=50, choices=Role.choices, default=Role.ADMIN)

    @property
    def is_police(self):
        return self.role == self.Role.POLICE

    @property
    def is_driver(self):
        return self.role == self.Role.DRIVER

    def save(self, *args, **kwargs):
        if not self.pk and self.role == self.Role.ADMIN:
            self.is_staff = True
            self.is_superuser = True
        return super().save(*args, **kwargs)

class PoliceProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='police_profile')
    phone_number = models.CharField(max_length=15, blank=True)
    assigned_junction = models.ForeignKey('core.Junction', on_delete=models.SET_NULL, null=True, blank=True, related_name='police_officers')

    def __str__(self):
        return f"Police: {self.user.username}"

class DriverProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='driver_profile')
    vehicle_number = models.CharField(max_length=20, blank=True)
    ambulance_id = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return f"Driver: {self.ambulance_id} ({self.user.username})"
