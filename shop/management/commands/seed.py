import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from shop.models import Order, OrderItem, Product

# name, emoji, cost, market, sell, stock, days to expiry (None = no expiry)
PRODUCTS = [
    ('Beras Jati 5kg', '🍚', 19.00, 27.90, 24.50, 14, None),
    ('Minyak Masak 2kg', '🛢️', 9.50, 14.90, 12.50, 3, 200),
    ('Telur Gred A (30)', '🥚', 11.00, 16.50, 14.00, 10, 18),
    ('Milo 1kg', '☕', 14.50, 21.90, 18.50, 8, 150),
    ('Maggi Kari (5 pek)', '🍜', 3.20, 5.50, 4.50, 40, 120),
    ('Kicap Manis 600ml', '🫙', 3.80, 6.90, 5.50, 12, 300),
    ('Susu Dutch Lady 1L', '🥛', 5.20, 8.50, 7.00, 6, 12),
    ('Roti Gardenia Besar', '🍞', 1.80, 3.20, 2.60, 2, 4),
    ('Sabun Basuh Pinggan 900ml', '🧼', 2.90, 5.90, 4.50, 18, None),
    ('Detergen Breeze 3kg', '🧺', 13.50, 24.90, 19.00, 9, None),
    ('Tisu Tandas (10 gulung)', '🧻', 6.50, 12.90, 9.50, 25, None),
    ('Kopi O Kampung (20 uncang)', '☕', 4.80, 8.90, 6.90, 15, 240),
    ('Ayam Bersih 1kg', '🍗', 8.00, 11.50, 10.00, 5, 3),
    ('Gula Pasir 1kg', '🧂', 2.40, 3.60, 3.00, 30, None),
]
BUYERS = ['Aisyah', 'Kak Long', 'Encik Hafiz', 'Siti (HR)', 'Ah Meng', 'Priya', 'Mak Cik Rohani',
          'Daniel', 'Wei Ling', 'Farid (IT)', 'Nurul', 'Uncle Raju', 'Adik Amir', 'Jasmine']


class Command(BaseCommand):
    help = 'Fill the database with sample products and orders'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='Delete ALL products and orders first')

    @transaction.atomic
    def handle(self, *a, clear=False, **k):
        if clear:
            OrderItem.objects.all().delete(); Order.objects.all().delete(); Product.objects.all().delete()
        elif Product.objects.exists() or Order.objects.exists():
            raise CommandError('Data already exists. Use --clear to wipe it first.')
        rnd, today = random.Random(7), timezone.localdate()
        prods = []
        for name, emoji, cost, mkt, sell, stock, exp in PRODUCTS:
            prods.append(Product.objects.create(
                name=name, emoji=emoji, cost_price=cost, market_price=mkt, selling_price=sell,
                stock=stock + 12, low_stock_level=3,
                expiry_date=today + timedelta(days=exp) if exp else None))
        for n in range(34):
            age = int(rnd.triangular(0, 45, 3))
            paid_roll = rnd.random() if age < 20 else rnd.random() * .5
            order = Order.objects.create(buyer=rnd.choice(BUYERS), date=today - timedelta(days=age))
            for p in rnd.sample(prods, rnd.randint(1, 4)):
                qty = min(rnd.randint(1, 3), p.stock)
                if qty:
                    OrderItem.objects.create(order=order, product=p, quantity=qty, price=p.selling_price, cost=p.cost_price)
                    p.stock -= qty; p.save(update_fields=['stock'])
            if not order.items.exists():
                order.delete(); continue
            order.paid = order.total if paid_roll > .25 else (order.total / 2).quantize(Decimal('1')) if paid_roll > .1 else 0
            order.save(update_fields=['paid'])
        self.stdout.write(self.style.SUCCESS(f'{Product.objects.count()} products, {Order.objects.count()} orders added'))
