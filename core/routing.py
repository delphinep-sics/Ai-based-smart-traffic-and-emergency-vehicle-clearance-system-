from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'ws/map/$', consumers.MapConsumer.as_asgi()),
    re_path(r'ws/alerts/(?P<junction_id>\w+)/$', consumers.AlertConsumer.as_asgi()),
]
