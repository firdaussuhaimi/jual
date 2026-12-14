from django.contrib.auth.models import User
from django.test import TestCase

from .models import Order, Product


class OrderFlowTest(TestCase):
    def test_stock_profit_and_restore(self):
        self.client.force_login(User.objects.create_user('u'))
        p = Product.objects.create(name='Rice', stock=5, cost_price=10, selling_price=15)
        data = {'buyer': 'Ali', 'date': '2026-12-10', 'paid': '0',
                'items-TOTAL_FORMS': '1', 'items-INITIAL_FORMS': '0',
                'items-0-product': p.pk, 'items-0-quantity': '2'}
        self.client.post('/orders/new/', data)
        order = Order.objects.get()
        p.refresh_from_db()
        self.assertEqual((p.stock, order.profit, order.balance), (3, 10, 30))
        self.client.post('/orders/new/', {**data, 'items-0-quantity': '9'})
        self.assertEqual(Order.objects.count(), 1)
        for url in ['/', '/products/', '/orders/', '/orders/new/']:
            self.assertEqual(self.client.get(url).status_code, 200)
        self.client.post(f'/orders/{order.pk}/delete/')
        p.refresh_from_db()
        self.assertEqual(p.stock, 5)


class CatalogAndSeedTest(TestCase):
    def test_public_catalog_and_seed(self):
        from django.core.management import call_command
        call_command('seed', verbosity=0)
        r = self.client.get('/shop/')
        self.assertContains(r, 'Beras Jati')
        self.assertNotContains(r, 'cost_price')
        self.assertTrue(Order.objects.exists())
        self.client.force_login(User.objects.create_user('u'))
        self.assertEqual(self.client.get('/').status_code, 200)
