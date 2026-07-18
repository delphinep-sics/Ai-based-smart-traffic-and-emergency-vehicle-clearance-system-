import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'traffic_clearance.settings')
django.setup()

from core.models import Junction

# Create some dummy junctions in Trivandrum 
junctions_data = [
    {"name": "Palayam Junction", "latitude": 8.5040,  "longitude": 76.9511, "status": "GREEN"},
    {"name": "Pattom Signal", "latitude": 8.518691492911685, "longitude": 76.9423675704889, "status": "RED"},
    {"name": "Thampanoor Signal", "latitude": 8.4875,  "longitude": 76.9525, "status": "RED"},
    {"name": "Vellayambalam", "latitude": 8.511605312876549, "longitude": 76.96248243525461, "status": "YELLOW"},
    {"name": "East Fort Junction", "latitude": 8.482909324638117, "longitude": 76.94758059714218, "status": "RED"},
    {"name": "Medical College Jn", "latitude": 8.52292438117677, "longitude": 76.92962872361007, "status": "GREEN"},
    {"name": "Kesavadasapuram", "latitude": 8.529640822917768, "longitude": 76.93843884266208, "status": "RED"},
    {"name": "Kowdiar Junction", "latitude": 8.522201306410166, "longitude": 76.96061980654795, "status": "YELLOW"},
    {"name": "Statue Junction", "latitude": 8.497692435767773, "longitude": 76.94853988128088, "status": "GREEN"},
    {"name": "Kazhakoottam (Technopark)", "latitude": 8.557755545566529, "longitude": 76.87653355318562, "status": "RED"},
]


from accounts.models import User, PoliceProfile

for jd in junctions_data:
    junction, created = Junction.objects.update_or_create(
        name=jd["name"],
        defaults={"latitude": jd["latitude"], "longitude": jd["longitude"], "current_status": jd["status"]}
    )

# Assign Palayam Junction to Police1 for demo
try:
    police_user = User.objects.get(username='Police1')
    palayam = Junction.objects.get(name='Palayam Junction')
    profile, _ = PoliceProfile.objects.get_or_create(user=police_user)
    profile.assigned_junction = palayam
    profile.save()
    print(f"Assigned {palayam.name} to {police_user.username}")
except User.DoesNotExist:
    print("User Police1 not found, skip assignment.")

print("Seed data for Trivandrum Junctions and Police assignment created successfully.")
