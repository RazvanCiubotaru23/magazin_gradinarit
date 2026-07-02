from django.db import models
from django.utils.text import slugify
from django.contrib.auth.models import User
from django.utils import timezone
class Comanda(models.Model):
    STATUS_CHOICES = [
        ('noua', 'Nouă'),
        ('in_procesare', 'În procesare'),
        ('livrata', 'Livrată'),
        ('anulata', 'Anulată'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    data = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='noua')

    class Meta:
        verbose_name = "Comandă"
        verbose_name_plural = "Comenzi"

    def __str__(self):
        return f'Comanda #{self.id} - {self.user.username}'


class Categorie(models.Model):
    nume = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, blank=True)

    class Meta:
        verbose_name = "Categorie"
        verbose_name_plural = "Categorii"

    def __str__(self):
        return self.nume

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nume)
        super().save(*args, **kwargs)


class Produs(models.Model):
    nume = models.CharField(max_length=100)
    descriere = models.TextField()
    pret = models.DecimalField(max_digits=10, decimal_places=2)
    stoc = models.IntegerField()
    stoc_minim = models.IntegerField(default=4)
    imagine = models.ImageField(upload_to='produse/', blank=True, null=True)
    categorie = models.ForeignKey(Categorie, on_delete=models.SET_NULL, null=True, blank=True)
    discount = models.PositiveIntegerField(default=0, help_text="Reducere în procente (0-100)")
    discount_start = models.DateTimeField(null=True, blank=True)
    discount_end = models.DateTimeField(null=True, blank=True)
    discount_max_bucati = models.PositiveIntegerField(null=True, blank=True, help_text="Număr maxim de produse la care se aplică reducerea")
    class Meta:
        verbose_name = "Produs"
        verbose_name_plural = "Produse"

    def __str__(self):
        return self.nume

    @property
    def pret_discount(self):
        acum = timezone.now()
        if (
                self.discount and self.discount > 0 and
                self.discount_start and self.discount_end and
                self.discount_start <= acum <= self.discount_end
        ):
            # Daca avem limita de bucati reduse, verificam daca mai sunt disponibile
            if self.discount_max_bucati is None or self.discount_max_bucati > 0:
                return self.pret - (self.pret * self.discount / 100)
        return self.pret

    def get_procent_discount(self):
        acum = timezone.now()
        if (
                self.discount and self.discount > 0 and
                self.discount_start and self.discount_end and
                self.discount_start <= acum <= self.discount_end
        ):
            if self.discount_max_bucati is None or self.discount_max_bucati > 0:
                return self.discount
        return 0

    def rating_mediu(self):
        recenzii = self.recenzii.all()
        if recenzii.exists():
            return round(sum([r.rating for r in recenzii]) / recenzii.count(), 1)
        return None


class ComandaProdus(models.Model):
    comanda = models.ForeignKey(Comanda, on_delete=models.CASCADE)
    produs = models.ForeignKey(Produs, on_delete=models.CASCADE)
    cantitate = models.PositiveIntegerField()
    pret_unitar = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def total(self):
        return self.pret_unitar * self.cantitate

    def __str__(self):
        return f'{self.produs.nume} x{self.cantitate}'


class ProdusImagine(models.Model):
    produs = models.ForeignKey(Produs, on_delete=models.CASCADE, related_name='imagini')
    imagine = models.ImageField(upload_to='produse/')

    def __str__(self):
        return f"Imagine pentru {self.produs.nume}"


class DetaliiLivrare(models.Model):
    comanda = models.OneToOneField(Comanda, on_delete=models.CASCADE, related_name='detaillivrare')
    nume = models.CharField(max_length=100)
    telefon = models.CharField(max_length=20)
    adresa = models.TextField()
    metoda_plata = models.CharField(max_length=10, choices=[
        ('card', 'Card'),
        ('cash', 'Cash')
    ])

    def __str__(self):
        return f"Livrare pentru {self.comanda.user.username}"


class Recenzie(models.Model):
    produs = models.ForeignKey('Produs', on_delete=models.CASCADE, related_name='recenzii')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.IntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    comentariu = models.TextField()
    data = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.produs.nume} ({self.rating}★)"

class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    produs = models.ForeignKey(Produs, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('user', 'produs')  # un produs favorit o singură dată per user

    def __str__(self):
        return f"{self.user.username} - {self.produs.nume}"


class Banner(models.Model):
    titlu = models.CharField(max_length=100)
    imagine = models.ImageField(upload_to='bannere/')
    link = models.URLField(blank=True)
    produs = models.ForeignKey(Produs, on_delete=models.SET_NULL, null=True, blank=True)  #  NOU
    activ = models.BooleanField(default=True)
    data_start = models.DateField(null=True, blank=True)
    data_end = models.DateField(null=True, blank=True)

    def este_valabil(self):
        azi = timezone.now().date()
        if self.data_start and azi < self.data_start:
            return False
        if self.data_end and azi > self.data_end:
            return False
        return self.activ

    def __str__(self):
        return self.titlu


class IntrebareProdus(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    produs = models.ForeignKey(Produs, on_delete=models.CASCADE, related_name='intrebari')
    intrebare = models.TextField()
    raspuns = models.TextField(blank=True, null=True)
    data = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Întrebare la {self.produs.nume} de {self.user.username}"

