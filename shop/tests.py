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


class CartAndPhotoTest(TestCase):
    def test_photo_cart_checkout(self):
        import io
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile
        self.client.force_login(User.objects.create_user('u'))
        buf = io.BytesIO(); Image.new('RGB', (900, 700), 'red').save(buf, 'PNG')
        r = self.client.post('/products/new/', {
            'name': 'Rice', 'stock': 5, 'cost_price': 10, 'selling_price': 15, 'low_stock_level': 2,
            'emoji': '🍚', 'is_listed': 'on',
            'photo': SimpleUploadedFile('a.png', buf.getvalue(), 'image/png')})
        self.assertEqual(r.status_code, 302)
        p = Product.objects.get()
        self.client.logout()
        self.assertEqual(self.client.get(f'/img/{p.pk}/').headers['Content-Type'], 'image/jpeg')
        self.client.post('/shop/cart/add/', {'pid': p.pk})
        self.client.post('/shop/cart/set/', {'pid': p.pk, 'qty': 2})
        r = self.client.post('/shop/cart/', {'name': 'Ali', 'phone': '0123', 'note': 'Friday'})
        order = Order.objects.get()
        self.assertRedirects(r, f'/shop/thanks/{order.pk}/')
        p.refresh_from_db()
        self.assertEqual((order.source, p.stock, order.total), ('shop', 3, 30))
        self.assertContains(self.client.get(f'/shop/thanks/{order.pk}/'), 'Almost done')
        self.assertContains(self.client.get('/login/'), 'Welcome back')


class DeleteAndPagingTest(TestCase):
    def test_delete_archive_and_pages(self):
        from django.core.management import call_command
        call_command('seed', verbosity=0)
        self.client.force_login(User.objects.create_user('u'))
        used = Product.objects.filter(orderitem__isnull=False).first()
        free = Product.objects.create(name='Spare', cost_price=1, selling_price=2)
        self.client.post(f'/products/{free.pk}/delete/')
        self.client.post(f'/products/{used.pk}/delete/')
        self.assertFalse(Product.objects.filter(pk=free.pk).exists())
        used.refresh_from_db()
        self.assertTrue(used.archived)
        for url in ['/products/?page=2', '/orders/?page=3', '/shop/?page=1', '/products/']:
            self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get('/favicon.ico').status_code, 302)


class StatusCartTest(TestCase):
    def test_status_cancel_clear_og(self):
        user = User.objects.create_user('u')
        p = Product.objects.create(name='Rice', stock=5, cost_price=10, selling_price=15)
        self.client.post('/shop/cart/add/', {'pid': p.pk})
        self.client.post('/shop/cart/clear/')
        self.assertContains(self.client.get('/shop/cart/'), 'empty')
        self.client.post('/shop/cart/add/', {'pid': p.pk})
        self.client.post('/shop/cart/', {'name': 'Ali', 'phone': '012-345 678', 'note': ''})
        o = Order.objects.get()
        self.assertEqual((o.status, o.wa_link), ('new', 'https://wa.me/6012345678'))
        self.assertContains(self.client.get('/shop/'), 'og:image')
        self.client.force_login(user)
        self.client.post(f'/orders/{o.pk}/status/', {'status': 'collected'})  # not allowed from new
        o.refresh_from_db(); self.assertEqual(o.status, 'new')
        self.client.post(f'/orders/{o.pk}/status/', {'status': 'cancelled'})
        p.refresh_from_db(); o.refresh_from_db()
        self.assertEqual((p.stock, o.status, o.balance), (5, 'cancelled', 0))
        self.client.post(f'/orders/{o.pk}/delete/')  # must not restore stock twice
        p.refresh_from_db(); self.assertEqual(p.stock, 5)
        self.assertEqual(self.client.get('/orders/?status=new').status_code, 200)
