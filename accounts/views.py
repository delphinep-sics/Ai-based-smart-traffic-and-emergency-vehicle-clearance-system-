from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from .models import User

def custom_login(request):
    if request.user.is_authenticated:
        if request.user.is_police:
            return redirect('police_dashboard')
        elif request.user.is_driver:
            return redirect('driver_dashboard')
        else:
            return redirect('admin_dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        role = request.POST.get('role')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            # We enforce that the user logs in with their actual role
            if user.role != role and user.role != 'ADMIN':
                # Admins can log in as admin, but drivers must select driver
                messages.error(request, f"Access denied. You selected {role} but your role is {user.get_role_display()}.")
            else:
                login(request, user)
                if user.is_police:
                    return redirect('police_dashboard')
                elif user.is_driver:
                    return redirect('driver_dashboard')
                else:
                    return redirect('admin_dashboard')
        else:
            messages.error(request, "Invalid username or password.")
            
    return render(request, 'accounts/login.html')

def custom_logout(request):
    logout(request)
    messages.success(request, "You have been successfully logged out.")
    return redirect('login')

def check_availability(request):
    username = request.GET.get('username')
    email = request.GET.get('email')
    
    if username:
        exists = User.objects.filter(username__iexact=username).exists()
    elif email:
        exists = User.objects.filter(email__iexact=email).exists()
    else:
        return JsonResponse({"error": "No parameters provided"}, status=400)
    
    return JsonResponse({"available": not exists})
