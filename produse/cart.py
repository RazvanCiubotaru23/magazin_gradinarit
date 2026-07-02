from decimal import Decimal
from produse.models import Produs

class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get('cart')
        if not cart:
            cart = self.session['cart'] = {}
        self.cart = cart

    def add(self, produs, cantitate=1, override=False):
        produs_id = str(produs.id)
        if produs_id not in self.cart:
            self.cart[produs_id] = {'cantitate': 0, 'pret': str(produs.pret_discount)}
        if override:
            self.cart[produs_id]['cantitate'] = cantitate
        else:
            self.cart[produs_id]['cantitate'] += cantitate
        self.save()

    def remove(self, produs):
        produs_id = str(produs.id)
        if produs_id in self.cart:
            del self.cart[produs_id]
            self.save()

    def save(self):
        self.session.modified = True

    def __iter__(self):
        produse_ids = self.cart.keys()
        produse = Produs.objects.filter(id__in=produse_ids)
        for produs in produse:
            item = self.cart[str(produs.id)].copy()
            item['produs'] = produs
            item['pret'] = Decimal(item['pret'])
            item['total'] = item['pret'] * item['cantitate']
            yield item

    def __len__(self):
        return sum(item['cantitate'] for item in self.cart.values())

    def get_total(self):
        return sum(Decimal(item['pret']) * item['cantitate'] for item in self.cart.values())

    def clear(self):
        self.session['cart'] = {}
        self.save()
