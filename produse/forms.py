from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import DetaliiLivrare
from .models import Produs, IntrebareProdus
from .models import Recenzie
from django.core.exceptions import ValidationError
import re

def valideaza_parola_complexa(parola):
    if len(parola) < 8:
        raise ValidationError("Parola trebuie să aibă cel puțin 8 caractere.")
    if not re.search(r'[A-Z]', parola):
        raise ValidationError("Parola trebuie să conțină cel puțin o literă mare.")
    if not re.search(r'\d', parola):
        raise ValidationError("Parola trebuie să conțină cel puțin o cifră.")
    if not re.search(r'[!@#$%^&*()_+=\[{\]};:<>|./?,\-]', parola):
        raise ValidationError("Parola trebuie să conțină cel puțin un caracter special.")


class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Email")

    def clean_password1(self):
        parola = self.cleaned_data.get("password1")
        valideaza_parola_complexa(parola)
        return parola

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")

class ProdusForm(forms.ModelForm):
    class Meta:
        model = Produs
        fields = ['nume', 'descriere', 'pret', 'stoc', 'imagine','categorie']



class LivrareForm(forms.ModelForm):
    class Meta:
        model = DetaliiLivrare
        fields = ['nume', 'telefon', 'adresa', 'metoda_plata']
        widgets = {
            'metoda_plata': forms.RadioSelect
        }


class RecenzieForm(forms.ModelForm):
    class Meta:
        model = Recenzie
        fields = ['rating', 'comentariu']
        widgets = {
            'rating': forms.Select(choices=[(i, f'{i} stele') for i in range(1, 6)]),
            'comentariu': forms.Textarea(attrs={'rows': 3}),
        }
class IntrebareProdusForm(forms.ModelForm):
    class Meta:
        model = IntrebareProdus
        fields = ['intrebare']
        widgets = {
            'intrebare': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Pune o întrebare despre produs...'}),
        }

