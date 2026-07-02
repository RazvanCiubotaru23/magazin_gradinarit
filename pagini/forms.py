from django import forms
from .models import MesajContact



class ContactForm(forms.ModelForm):
    class Meta:
        model = MesajContact
        fields = ['nume', 'email', 'mesaj']
