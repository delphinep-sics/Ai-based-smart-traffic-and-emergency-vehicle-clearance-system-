import re
from django import forms
from django.core.validators import RegexValidator
from accounts.models import User, PoliceProfile, DriverProfile

name_validator = RegexValidator(r'^[a-zA-Z\s]+$', "Name must contain only alphabetic characters and spaces.")

class BaseUserForm(forms.ModelForm):
    username = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True, label="First Name", validators=[name_validator])
    last_name = forms.CharField(max_length=30, required=True, label="Last Name", validators=[name_validator])
    password = forms.CharField(widget=forms.PasswordInput, min_length=8)
    confirm_password = forms.CharField(widget=forms.PasswordInput, min_length=8, label="Confirm Password")

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password']

    def clean_first_name(self):
        return self.cleaned_data.get('first_name', '').strip()

    def clean_last_name(self):
        return self.cleaned_data.get('last_name', '').strip()

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Email already exists.")
        return email

    def clean_password(self):
        password = self.cleaned_data.get('password')
        if not any(char.isdigit() for char in password):
            raise forms.ValidationError("Password must contain at least one digit.")
        if not any(char.isalpha() for char in password):
            raise forms.ValidationError("Password must contain at least one letter.")
        return password

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match.")
        return cleaned_data

class AddPoliceForm(BaseUserForm):
    class Meta(BaseUserForm.Meta):
        fields = BaseUserForm.Meta.fields

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        user.role = 'POLICE'
        if commit:
            user.save()
            # Create associated profile
            PoliceProfile.objects.create(user=user)
        return user

class AddDriverForm(BaseUserForm):
    ambulance_id = forms.CharField(max_length=50, required=True)
    vehicle_number = forms.CharField(max_length=50, required=True)

    class Meta(BaseUserForm.Meta):
        fields = BaseUserForm.Meta.fields + ['ambulance_id', 'vehicle_number']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        user.role = 'DRIVER'
        if commit:
            user.save()
            # Create associated profile
            DriverProfile.objects.create(
                user=user,
                ambulance_id=self.cleaned_data['ambulance_id'],
                vehicle_number=self.cleaned_data['vehicle_number']
            )
        return user
