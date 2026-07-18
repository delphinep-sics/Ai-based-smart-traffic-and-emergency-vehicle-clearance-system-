from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/police/', views.police_dashboard, name='police_dashboard'),
    path('dashboard/driver/', views.driver_dashboard, name='driver_dashboard'),
    path('admin/manage-police/', views.manage_police, name='manage_police'),
    path('admin/manage-drivers/', views.manage_drivers, name='manage_drivers'),
    path('admin/live-map/', views.live_map, name='live_map'),
    path('admin/add-police/', views.add_police, name='add_police'),
    path('admin/add-driver/', views.add_driver, name='add_driver'),
    path('admin/alerts/', views.admin_alerts, name='admin_alerts'),
    path('admin/manage-signals/', views.manage_signals, name='manage_signals'),
    
    # New Admin Action endpoints
    path('admin/manage-police/delete/<int:user_id>/', views.delete_police, name='delete_police'),
    path('admin/manage-police/assign/<int:user_id>/', views.assign_junction, name='assign_junction'),
    path('admin/manage-police/clear-all/', views.clear_all_police, name='clear_all_police'),
    path('admin/manage-drivers/delete/<int:user_id>/', views.delete_driver, name='delete_driver'),
    path('admin/manage-drivers/clear-all/', views.clear_all_drivers, name='clear_all_drivers'),
    path('admin/alerts/clear-all/', views.clear_all_alerts, name='clear_all_alerts'),
]
