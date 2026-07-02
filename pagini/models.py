from django.db import models

class MesajContact(models.Model):
    nume = models.CharField(max_length=100)
    email = models.EmailField()
    mesaj = models.TextField()
    data_trimitere = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nume} - {self.email}"


