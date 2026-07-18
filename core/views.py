from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from accounts.models import User, PoliceProfile, DriverProfile
from core.models import Junction, TrafficSignal, Alert
from .forms import AddPoliceForm, AddDriverForm

@login_required
def admin_dashboard(request):
    junctions = Junction.objects.all()
    return render(request, 'core/admin_dashboard.html', {'junctions': junctions})

@login_required
def manage_police(request):
    if not request.user.is_superuser and request.user.role != 'ADMIN':
        return redirect('home')
    police_users = User.objects.filter(role='POLICE')
    junctions = Junction.objects.all()
    return render(request, 'core/manage_police.html', {'police_users': police_users, 'junctions': junctions})

@login_required
def manage_drivers(request):
    if not request.user.is_superuser and request.user.role != 'ADMIN':
        return redirect('home')
    driver_users = User.objects.filter(role='DRIVER')
    return render(request, 'core/manage_drivers.html', {'driver_users': driver_users})

@login_required
def delete_police(request, user_id):
    if not request.user.is_superuser and request.user.role != 'ADMIN': return redirect('home')
    User.objects.filter(id=user_id, role='POLICE').delete()
    messages.success(request, 'Police officer deleted.')
    return redirect('manage_police')

@login_required
def assign_junction(request, user_id):
    if not request.user.is_superuser and request.user.role != 'ADMIN': return redirect('home')
    if request.method == 'POST':
        junction_id = request.POST.get('junction_id')
        user = User.objects.filter(id=user_id, role='POLICE').first()
        if user:
            if junction_id:
                profile, _ = PoliceProfile.objects.get_or_create(user=user)
                profile.assigned_junction_id = junction_id
                profile.save()
                messages.success(request, f'Assigned junction to {user.username}.')
            else:
                messages.error(request, "Please select a valid junction.")
    return redirect('manage_police')

@login_required
def clear_all_police(request):
    if not request.user.is_superuser and request.user.role != 'ADMIN': return redirect('home')
    if request.method == 'POST':
        User.objects.filter(role='POLICE').delete()
        messages.success(request, 'All police officers have been removed.')
    return redirect('manage_police')

@login_required
def delete_driver(request, user_id):
    if not request.user.is_superuser and request.user.role != 'ADMIN': return redirect('home')
    User.objects.filter(id=user_id, role='DRIVER').delete()
    messages.success(request, 'Driver deleted.')
    return redirect('manage_drivers')

@login_required
def clear_all_drivers(request):
    if not request.user.is_superuser and request.user.role != 'ADMIN': return redirect('home')
    if request.method == 'POST':
        User.objects.filter(role='DRIVER').delete()
        messages.success(request, 'All drivers have been removed.')
    return redirect('manage_drivers')

@login_required
def clear_all_alerts(request):
    if not request.user.is_superuser and request.user.role != 'ADMIN': return redirect('home')
    if request.method == 'POST':
        Alert.objects.all().delete()
        messages.success(request, 'All emergency alerts have been cleared from the database.')
    return redirect('admin_alerts')


@login_required
def live_map(request):
    if not request.user.is_superuser and request.user.role != 'ADMIN':
        return redirect('home')
    junctions = Junction.objects.all()
    return render(request, 'core/live_map.html', {'junctions': junctions})

@login_required
def admin_alerts(request):
    if not request.user.is_superuser and request.user.role != 'ADMIN':
        return redirect('home')
    alerts = Alert.objects.all().order_by('-timestamp')
    return render(request, 'core/admin_alerts.html', {'alerts': alerts})

@login_required
def manage_signals(request):
    if not request.user.is_superuser and request.user.role != 'ADMIN':
        return redirect('home')
    junctions = Junction.objects.all()
    
    if request.method == 'POST':
        junction_id = request.POST.get('junction_id')
        new_status = request.POST.get('status')
        if junction_id and new_status in [choice[0] for choice in Junction.Status.choices]:
            try:
                junction = Junction.objects.get(id=junction_id)
                junction.current_status = new_status
                junction.save()
                messages.success(request, f"Status for {junction.name} updated to {new_status}.")
            except Junction.DoesNotExist:
                messages.error(request, "Junction not found.")
        return redirect('manage_signals')
        
    return render(request, 'core/manage_signals.html', {'junctions': junctions})

@login_required
def add_police(request):
    if not request.user.is_superuser and request.user.role != 'ADMIN':
        return redirect('home')
    
    if request.method == 'POST':
        form = AddPoliceForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Police officer added successfully!')
            return redirect('manage_police')
    else:
        form = AddPoliceForm()
    
    return render(request, 'core/add_police.html', {'form': form})

@login_required
def add_driver(request):
    if not request.user.is_superuser and request.user.role != 'ADMIN':
        return redirect('home')
    
    if request.method == 'POST':
        form = AddDriverForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ambulance driver added successfully!')
            return redirect('manage_drivers')
    else:
        form = AddDriverForm()
        
    return render(request, 'core/add_driver.html', {'form': form})

@login_required
def police_dashboard(request):
    junctions = Junction.objects.all()
    assigned_junction = None
    if hasattr(request.user, 'police_profile'):
        assigned_junction = request.user.police_profile.assigned_junction
    
    # Fallback to first junction if none assigned (to prevent broken UI during demo)
    if not assigned_junction and junctions.exists():
        assigned_junction = junctions.first()
        
    return render(request, 'core/police_dashboard.html', {
        'junctions': junctions,
        'assigned_junction': assigned_junction
    })

@login_required
def driver_dashboard(request):
    junctions = Junction.objects.all()
    return render(request, 'core/driver_dashboard.html', {'junctions': junctions})
