from django.contrib import admin
from .models import Produs, Categorie, ProdusImagine, Comanda, Banner

class ProdusImagineInline(admin.TabularInline):
    model = ProdusImagine
    extra = 3

@admin.register(Produs)
class ProdusAdmin(admin.ModelAdmin):
    list_display = ['nume', 'pret', 'discount', 'discount_start', 'discount_end', 'discount_max_bucati']
    list_editable = ['discount', 'discount_start', 'discount_end', 'discount_max_bucati']
    inlines = [ProdusImagineInline]


@admin.register(Comanda)
class ComandaAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'data', 'status')
    list_filter = ('status', 'data')

@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    readonly_fields = ['slug']

admin.site.register(Banner)
