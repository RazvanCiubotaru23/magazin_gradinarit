import os

from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
from .models import Produs, Categorie, Favorite, Banner
from .forms import ProdusForm, IntrebareProdusForm
from django.core.paginator import Paginator
from .forms import CustomUserCreationForm
from django.contrib.auth import login, logout
from .forms import RecenzieForm
from .models import Recenzie
from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required
from .models import Comanda, ComandaProdus
from .forms import LivrareForm
from .cart import Cart
from django.views.decorators.http import require_POST
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum, F
from .utils import genereaza_factura_pdf
from django.core.mail import EmailMessage
from django.utils import timezone
from django.core.mail import send_mail
from openai import OpenAI


@require_POST
def adauga_in_cos(request, produs_id):
    produs = get_object_or_404(Produs, id=produs_id)
    cart = Cart(request)

    try:
        cantitate = int(request.POST.get('cantitate', 1))
    except ValueError:
        cantitate = 1

    cart.add(produs=produs, cantitate=cantitate, override=False)
    return redirect('vezi_cos')
def vezi_cos(request):
    cart = Cart(request)
    return render(request, 'produse/cos.html', {'cart': cart})


@login_required
def contul_meu(request):
    comenzi = Comanda.objects.filter(user=request.user).order_by('-data')

    return render(request, 'produse/contul_meu.html', {
    'comenzi': comenzi,
})


def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data['email']
            user.save()
            login(request, user)
            return redirect('home')
    else:
        form = CustomUserCreationForm()
    return render(request, 'produse/register.html', {'form': form})



def home(request):
    produse = Produs.objects.all()
    categorii = Categorie.objects.all()
    bannere = Banner.objects.filter(activ=True)
    azi = timezone.now().date()
    bannere = [b for b in Banner.objects.filter(activ=True) if b.este_valabil()]

    #  Filtrare
    cautare = request.GET.get('cautare')
    pret_min = request.GET.get('pret_min')
    pret_max = request.GET.get('pret_max')
    cat_id = request.GET.get('categorie')

    if cautare:
        produse = produse.filter(nume__icontains=cautare)
    if pret_min:
        produse = produse.filter(pret__gte=pret_min)
    if pret_max:
        produse = produse.filter(pret__lte=pret_max)
    if cat_id:
        produse = produse.filter(categorie__id=cat_id)

    #  Sortare
    sortare = request.GET.get('sortare')
    if sortare == 'pret_cresc':
        produse = produse.order_by('pret')
    elif sortare == 'pret_desc':
        produse = produse.order_by('-pret')
    elif sortare == 'nume_az':
        produse = produse.order_by('nume')
    elif sortare == 'nume_za':
        produse = produse.order_by('-nume')

    # Paginare (16 produse/pagina)
    paginator = Paginator(produse, 16)
    pagina = request.GET.get('pagina')
    produse_paginat = paginator.get_page(pagina)

    return render(request, 'produse/home.html', {
        'produse': produse_paginat,
        'categorii': categorii,
        'bannere': bannere,
    })


def produs_detail(request, produs_id):
    produs = get_object_or_404(Produs, id=produs_id)
    return render(request, 'produse/detaliu.html', {'produs': produs})

def adauga_produs(request):
    if request.method == 'POST':
        form = ProdusForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('home')
    else:
        form = ProdusForm()

    return render(request, 'produse/adauga.html', {'form': form})

def produse_pe_categorie(request, slug):
    categorie = get_object_or_404(Categorie, slug=slug)
    produse = Produs.objects.filter(categorie=categorie)
    return render(request, 'produse/categorie.html', {
        'categorie': categorie,
        'produse': produse
    })
def logout_view(request):
    logout(request)
    return redirect('home')

from django.contrib import messages  # pentru mesaje de eroare

@login_required
def cumpara_produs(request, produs_id):
    produs = get_object_or_404(Produs, id=produs_id)

    if request.method == 'POST':
        try:
            cantitate = int(request.POST.get('cantitate', 1))
        except ValueError:
            cantitate = 1

        if cantitate < 1:
            cantitate = 1

        if cantitate > produs.stoc:
            messages.error(request, f"Stoc insuficient. Doar {produs.stoc} bucăți disponibile.")
            return redirect('produs_detail', produs_id=produs.id)

        # creeaza comanda si scade stocul
        comanda = Comanda.objects.create(user=request.user)
        ComandaProdus.objects.create(comanda=comanda, produs=produs, cantitate=cantitate)

        produs.stoc -= cantitate
        produs.save()

        messages.success(request, f"Comanda ta a fost plasată pentru {cantitate} x {produs.nume}")
        return redirect('contul_meu')


@require_POST
def sterge_din_cos(request, produs_id):
    produs = get_object_or_404(Produs, id=produs_id)
    cart = Cart(request)
    cart.remove(produs)
    return redirect('vezi_cos')
@login_required
@require_POST
def finalizeaza_comanda(request):
    cart = Cart(request)

    if len(cart) == 0:
        messages.error(request, "Coșul este gol.")
        return redirect('vezi_cos')

    # verifica stoc inainte de a crea comanda
    for item in cart:
        produs = item['produs']
        if item['cantitate'] > produs.stoc:
            messages.error(request, f"Stoc insuficient pentru: {produs.nume}. Disponibil: {produs.stoc} buc.")
            return redirect('vezi_cos')

    # totul ok → creeaza comanda
    comanda = Comanda.objects.create(user=request.user)

    for item in cart:
        produs = item['produs']
        cantitate = item['cantitate']

        if cantitate > produs.stoc:
            messages.error(request, f"Stoc insuficient pentru: {produs.nume}. Disponibil: {produs.stoc} buc.")
            comanda.delete()  # elimina comanda incompleta
            return redirect('vezi_cos')

        # scade stocul inainte de salvare
        produs.stoc -= cantitate
        produs.save()

        ComandaProdus.objects.create(
            comanda=comanda,
            produs=produs,
            cantitate=cantitate
        )
        return redirect('livrare')




@require_POST
def actualizeaza_cos(request, produs_id):
    produs = get_object_or_404(Produs, id=produs_id)
    cart = Cart(request)

    try:
        cantitate = int(request.POST.get('cantitate', 1))
        if cantitate > 0:
            cart.add(produs=produs, cantitate=cantitate, override=True)
        else:
            cart.remove(produs)
    except ValueError:
        pass  # ignora valorile gresite

    return redirect('vezi_cos')
@login_required
def livrare(request):
    cart = Cart(request)

    if len(cart) == 0:
        messages.error(request, "Coșul este gol.")
        return redirect('vezi_cos')

    if request.method == 'POST':
        form = LivrareForm(request.POST)
        if form.is_valid():
            comanda = Comanda.objects.create(user=request.user)
            for item in cart:
                produs = item['produs']
                cantitate = item['cantitate']

                if cantitate > produs.stoc:
                    messages.error(request, f"Stoc insuficient: {produs.nume}")
                    comanda.delete()
                    return redirect('vezi_cos')

                produs.stoc -= cantitate

                #  Scade si din discount_max_bucati daca e in perioada promotiei
                acum = timezone.now()
                if (
                    produs.discount and produs.discount > 0 and
                    produs.discount_start and produs.discount_end and
                    produs.discount_start <= acum <= produs.discount_end and
                    produs.discount_max_bucati and produs.discount_max_bucati > 0
                ):
                    produs.discount_max_bucati = max(0, produs.discount_max_bucati - cantitate)

                produs.save()

                ComandaProdus.objects.create(
                    comanda=comanda,
                    produs=produs,
                    cantitate=cantitate,
                    pret_unitar=produs.pret_discount
                )

            livrare = form.save(commit=False)
            livrare.comanda = comanda
            livrare.save()

            if livrare.metoda_plata == 'card':
                return redirect('plata_card', comanda_id=comanda.id)

            pdf_buffer = genereaza_factura_pdf(comanda)
            email = EmailMessage(
                subject="Factura pentru comanda ta",
                body="Bună! Atașat găsești factura comenzii tale. Mulțumim pentru achiziție!",
                from_email="noreply@magazingradinarit.ro",
                to=[comanda.user.email],
            )
            email.attach(f"Factura_{comanda.id}.pdf", pdf_buffer.getvalue(), 'application/pdf')
            email.send()

            messages.success(request, "Comanda a fost plasată și factura a fost trimisă pe email.")
            return redirect('contul_meu')
    else:
        form = LivrareForm()

    return render(request, 'produse/livrare.html', {'form': form})


@staff_member_required
def admin_dashboard(request):
    if request.method == 'POST':
        # Actualizare stocuri
        for produs in Produs.objects.all():
            nou_stoc = request.POST.get(f'stoc_{produs.id}')
            if nou_stoc is not None:
                try:
                    produs.stoc = int(nou_stoc)
                    produs.save()
                except ValueError:
                    pass

        # Actualizare status comenzi si trimitere email la "livrata"
        for comanda in Comanda.objects.exclude(status='livrata'):
            nou_status = request.POST.get(f'status_{comanda.id}')
            if nou_status and nou_status != comanda.status:
                comanda.status = nou_status
                comanda.save()

                if nou_status == 'livrata':
                    send_mail(
                        subject=f"Comanda #{comanda.id} a fost livrată",
                        message=f"Salut {comanda.user.username}, comanda ta a fost livrată. Mulțumim că ai comandat de la noi!",
                        from_email="noreply@magazingradinarit.ro",
                        recipient_list=[comanda.user.email],
                        fail_silently=True,
                    )

        messages.success(request, "Stocurile și comenzile au fost actualizate.")
        return redirect('admin_dashboard')

    # Date pentru afișare
    total_comenzi = Comanda.objects.count()
    comenzi_noi = Comanda.objects.filter(status='noua').count()
    produse_top = ComandaProdus.objects.values('produs__nume').annotate(total=Sum('cantitate')).order_by('-total')[:5]
    toate_produsele = Produs.objects.all()
    produse_sub_stoc = Produs.objects.filter(stoc__lt=F('stoc_minim'))
    comenzi_nelivrate = Comanda.objects.exclude(status__in=['livrata', 'anulata']).order_by('-data')

    return render(request, 'produse/admin_dashboard.html', {
        'total_comenzi': total_comenzi,
        'comenzi_noi': comenzi_noi,
        'produse_top': produse_top,
        'toate_produsele': toate_produsele,
        'produse_sub_stoc': produse_sub_stoc,
        'comenzi_nelivrate': comenzi_nelivrate,
        'status_choices': Comanda.STATUS_CHOICES,
    })


@login_required
def produs_detail(request, produs_id):
    produs = get_object_or_404(Produs, id=produs_id)
    recenzii = produs.recenzii.all().order_by('-data')
    recenzie_existenta = Recenzie.objects.filter(user=request.user, produs=produs).exists()

    #  verificare daca e in favorite
    este_favorit = Favorite.objects.filter(user=request.user, produs=produs).exists()

    if request.method == 'POST' and not recenzie_existenta:
        form = RecenzieForm(request.POST)
        if form.is_valid():
            recenzie = form.save(commit=False)
            recenzie.produs = produs
            recenzie.user = request.user
            recenzie.save()
            messages.success(request, "Recenzia a fost adăugată.")
            return redirect('produs_detail', produs_id=produs.id)
    else:
        form = RecenzieForm()

    return render(request, 'produse/detaliu.html', {
        'produs': produs,
        'recenzii': recenzii,
        'form': form,
        'recenzie_existenta': recenzie_existenta,
        'este_favorit': este_favorit,
        'now': timezone.now(),
    })
@login_required
def toggle_favorite(request, produs_id):
    produs = get_object_or_404(Produs, id=produs_id)
    favorite, created = Favorite.objects.get_or_create(user=request.user, produs=produs)
    if not created:
        favorite.delete()
        messages.info(request, "Produsul a fost eliminat din favorite.")
    else:
        messages.success(request, "Produsul a fost adăugat la favorite.")
    return redirect('produs_detail', produs_id=produs.id)
@login_required
def favorite_list(request):
    favorite_produse = Produs.objects.filter(favorite__user=request.user)

    return render(request, 'produse/favorite.html', {'favorite_produse': favorite_produse})
@login_required
def plata_card(request, comanda_id):
    comanda = get_object_or_404(Comanda, id=comanda_id, user=request.user)

    if request.method == 'POST':
        comanda.status = 'Nouă'
        comanda.save()
        pdf_buffer = genereaza_factura_pdf(comanda)
        email = EmailMessage(
            subject="Factura pentru comanda ta",
            body="Bună! Atașat găsești factura comenzii tale. Mulțumim pentru achiziție!",
            from_email="noreply@magazingradinarit.ro",
            to=[comanda.user.email],
        )
        email.attach(f"Factura_{comanda.id}.pdf", pdf_buffer.getvalue(), 'application/pdf')
        email.send()

        messages.success(request, "Plata a fost procesată cu succes! Factura a fost trimisă pe email.")
        return redirect('contul_meu')

    return render(request, 'produse/plata_card.html', {'comanda': comanda})

def produs_detail(request, produs_id):
    produs = get_object_or_404(Produs, id=produs_id)
    recenzii_list = produs.recenzii.all().order_by('-data')
    paginator = Paginator(recenzii_list, 4)
    pagina = request.GET.get('pagina_recenzie')
    recenzii = paginator.get_page(pagina)

    recenzie_existenta = False
    este_favorit = False

    if request.user.is_authenticated:
        recenzie_existenta = Recenzie.objects.filter(user=request.user, produs=produs).exists()
        este_favorit = Favorite.objects.filter(user=request.user, produs=produs).exists()

    recenzie_form = RecenzieForm()
    similare = Produs.objects.filter(categorie=produs.categorie).exclude(id=produs.id)[:4]

    if request.method == 'POST':
        if not recenzie_existenta and request.user.is_authenticated:
            recenzie_form = RecenzieForm(request.POST)
            if recenzie_form.is_valid():
                recenzie = recenzie_form.save(commit=False)
                recenzie.produs = produs
                recenzie.user = request.user
                recenzie.save()
                messages.success(request, "Recenzia a fost adăugată.")
                return redirect('produs_detail', produs_id=produs.id)

    return render(request, 'produse/detaliu.html', {
        'produs': produs,
        'recenzii': recenzii,
        'form': recenzie_form,
        'recenzie_existenta': recenzie_existenta,
        'este_favorit': este_favorit,
        'now': timezone.now(),
        'similare': similare,
        'paginator': paginator,
    })

@login_required
@require_POST
def sterge_favorite(request, produs_id):
    produs = get_object_or_404(Produs, id=produs_id)
    Favorite.objects.filter(user=request.user, produs=produs).delete()
    messages.success(request, "Produsul a fost eliminat din favorite.")
    return redirect('favorite_list')

@csrf_exempt
def raspunde_la_chat_ajax(request, produs_id):
    if request.method == 'POST':
        intrebare = request.POST.get('intrebare', '')
        produs = get_object_or_404(Produs, id=produs_id)

        conversatie = request.session.get('chat_gpt_conversatie', [])
        context = {
            "role": "system",
            "content": f"Ești un asistent pentru produsul: {produs.nume}. {produs.descriere}"
        }

        conversatie.append({"role": "user", "content": intrebare})

        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[context] + conversatie
        )
        raspuns = response.choices[0].message.content
        conversatie.append({"role": "assistant", "content": raspuns})

        request.session['chat_gpt_conversatie'] = conversatie

        return JsonResponse({'raspuns': raspuns})
    return JsonResponse({'error': 'Metodă invalidă'}, status=400)


@login_required
def descarca_factura(request, comanda_id):
    comanda = get_object_or_404(Comanda, id=comanda_id, user=request.user)
    pdf_buffer = genereaza_factura_pdf(comanda)

    preview = request.GET.get('preview') == '1'
    response = HttpResponse(pdf_buffer, content_type='application/pdf')

    if not preview:
        response['Content-Disposition'] = f'attachment; filename="Factura_{comanda.id}.pdf"'
    return response


