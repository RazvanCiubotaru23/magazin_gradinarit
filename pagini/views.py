from django.shortcuts import render, redirect
from .forms import ContactForm
def despre_noi(request):
    return render(request, 'pagini/despre_noi.html')
def contact(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('home')
    else:
        form = ContactForm()
    return render(request, 'pagini/contact.html', {'form': form})
