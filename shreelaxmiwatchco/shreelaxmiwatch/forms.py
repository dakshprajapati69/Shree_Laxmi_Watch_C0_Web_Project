from django import forms
from .models import *

class OfferForm(forms.ModelForm):
    class Meta:
        model = offer
        fields = ['offer_id','offer_name', 'offer_start_date', 'offer_end_date', 'offer_discount', 'offer_image']
        widgets = {
            'offer_start_date': forms.DateInput(attrs={'type': 'date'}),
            'offer_end_date': forms.DateInput(attrs={'type': 'date'}),
        }

class BrandForm(forms.ModelForm):
    class Meta:
        model = brand
        fields = ['brand_id','brand_name', 'brand_image']

class CategoryForm(forms.ModelForm):
    class Meta:
        model = category
        fields = ['cat_id','cat_name', 'cat_image']

class SubCategoryForm(forms.ModelForm):
    class Meta:
        model = sub_category
        fields = ['sub_cat_id','sub_cat_name', 'cat_name', 'sub_cat_image']
        widgets = {
            'sub_cat_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter Subcategory Name'}),
            'sub_cat_image': forms.ClearableFileInput(attrs={'class': 'form-control-file'}),
            'cat_name': forms.Select(attrs={'class': 'form-control'})  # Add form-control to category dropdown
        }

class OrderEditForm(forms.ModelForm):
    class Meta:
        model = order
        fields = ['delivery_status', 'is_cancel'] 

from django import forms
from .models import user

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = user
        fields = ['firstname', 'lastname', 'useremail', 'userphone', 'address', 'Gender', 'area_code']

# forms.py
from django import forms
from django.contrib.auth.models import User

class AdminProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['email', 'first_name', 'last_name']  # Fields you want to allow updating
    
    