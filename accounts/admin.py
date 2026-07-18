from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, PoliceProfile, DriverProfile

class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_staff')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active')
    fieldsets = UserAdmin.fieldsets + (
        ('Role Settings', {'fields': ('role',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Role Settings', {'fields': ('role',)}),
    )

admin.site.register(User, CustomUserAdmin)
admin.site.register(PoliceProfile)
admin.site.register(DriverProfile)
