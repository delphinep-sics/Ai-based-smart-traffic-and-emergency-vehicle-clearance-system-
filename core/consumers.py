import json
from channels.generic.websocket import AsyncWebsocketConsumer

class MapConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # Join the 'global_map' group
        self.room_group_name = 'global_map'
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()

    async def disconnect(self, close_code):
        # Leave group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        
        # Broadcast all map updates to everyone listening to the global map
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'map_update',
                'data': text_data_json
            }
        )

    # Receive message from group (Backend -> Frontend)
    async def map_update(self, event):
        data = event['data']
        # Send message to WebSocket
        await self.send(text_data=json.dumps(data))


class AlertConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.junction_id = self.scope['url_route']['kwargs']['junction_id']
        if self.junction_id == 'global':
            self.room_group_name = 'alert_global'
        else:
            self.room_group_name = f'alert_{self.junction_id}'

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    # Receive message from built-in Django logic when an ambulance is detected
    async def send_alert(self, event):
        data = event['data']
        await self.send(text_data=json.dumps({
            'type': 'new_alert',
            'data': data
        }))
