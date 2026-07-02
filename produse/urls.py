from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .views import register

urlpatterns = [
    path('', views.home, name='home'),
    path('produs/<int:produs_id>/', views.produs_detail, name='produs_detail'),
    path('adauga/', views.adauga_produs, name='adauga_produs'),
    path('categorie/<slug:slug>/', views.produse_pe_categorie, name='produse_pe_categorie'),
    path('cumpara/<int:produs_id>/', views.cumpara_produs, name='cumpara_produs'),
    path('cos/', views.vezi_cos, name='vezi_cos'),
    path('cos/adauga/<int:produs_id>/', views.adauga_in_cos, name='adauga_in_cos'),
    path('cos/sterge/<int:produs_id>/', views.sterge_din_cos, name='sterge_din_cos'),
    path('cos/finalizeaza/', views.finalizeaza_comanda, name='finalizeaza_comanda'),
    path('cos/actualizeaza/<int:produs_id>/', views.actualizeaza_cos, name='actualizeaza_cos'),
    path('livrare/', views.livrare, name='livrare'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('register/', register, name='register'),
    path('favorite/<int:produs_id>/', views.toggle_favorite, name='toggle_favorite'),
    path('favorite/', views.favorite_list, name='favorite_list'),
    path('plata-card/<int:comanda_id>/', views.plata_card, name='plata_card'),
    path('chat-ajax/<int:produs_id>/', views.raspunde_la_chat_ajax, name='chat_ajax'),
    path('factura/<int:comanda_id>/', views.descarca_factura, name='descarca_factura'),
    path('favorite/sterge/<int:produs_id>/', views.sterge_favorite, name='sterge_favorite'),




    # autentificare
    path('login/', auth_views.LoginView.as_view(template_name='produse/login.html'), name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register, name='register'),
    path('contul-meu/', views.contul_meu, name='contul_meu'),



]
