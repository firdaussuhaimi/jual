from collections import Counter
from datetime import timedelta

from urllib.parse import quote

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.db import transaction
from django.db.models import DecimalField, ExpressionWrapper, F, Sum
from django.core.paginator import Paginator
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import CheckoutForm, ItemFormSet, OrderForm, ProductForm
from .models import Order, OrderItem, Product


def paginate(request, qs, per_page):
    return Paginator(qs, per_page).get_page(request.GET.get('page'))


def dashboard(request):
    orders = Order.objects.exclude(status='cancelled').prefetch_related('items')
    today = timezone.localdate()
    days = [today - timedelta(days=n) for n in range(13, -1, -1)]
    rows = (OrderItem.objects.exclude(order__status='cancelled').filter(order__date__gte=days[0]).values('order__date')
            .annotate(profit=Sum(ExpressionWrapper((F('price') - F('cost')) * F('quantity'),
                                                   output_field=DecimalField()))))
    by_day = {r['order__date']: float(r['profit']) for r in rows}
    return render(request, 'shop/dashboard.html', {
        'sales': sum(o.total for o in orders),
        'profit': sum(o.profit for o in orders),
        'unpaid': sum(o.balance for o in orders),
        'daily': {'labels': [d.strftime('%d %b') for d in days],
                  'profit': [by_day.get(d, 0) for d in days]},
        'top': list(OrderItem.objects.exclude(order__status='cancelled').values('product__name')
                    .annotate(qty=Sum('quantity')).order_by('-qty')[:5]),
        'new_orders': Order.objects.filter(status='new').count(),
        'low': Product.objects.filter(archived=False, stock__lte=F('low_stock_level')),
        'expiring': Product.objects.filter(archived=False, stock__gt=0, expiry_date__lte=today + timedelta(days=30)),
    })


@login_not_required
def catalog(request):
    items = Product.objects.defer('image_data').filter(is_listed=True, archived=False, stock__gt=0)
    page = paginate(request, items, 12)
    items = list(page)
    for p in items:
        p.save_rm = (p.market_price - p.selling_price) if p.market_price and p.market_price > p.selling_price else None
    return render(request, 'shop/catalog.html', {
        'products': items, 'page': page, 'shop_name': settings.SHOP_NAME, **cart_summary(request)})


def products(request):
    page = paginate(request, Product.objects.defer('image_data').filter(archived=False), 12)
    return render(request, 'shop/products.html', {'products': page, 'page': page})


def product_edit(request, pk=None):
    product = get_object_or_404(Product, pk=pk) if pk else None
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if form.is_valid():
        form.save()
        return redirect('products')
    return render(request, 'shop/form.html', {'form': form, 'title': 'Product'})


def orders(request):
    status = request.GET.get('status', '')
    qs = Order.objects.prefetch_related('items__product')
    if status in dict(Order.STATUSES):
        qs = qs.filter(status=status)
    else:
        status = ''
    page = paginate(request, qs, 10)
    return render(request, 'shop/orders.html', {
        'orders': page, 'page': page, 'status': status, 'statuses': Order.STATUSES})


@transaction.atomic
def order_new(request):
    form = OrderForm(request.POST or None)
    items = ItemFormSet(request.POST or None)
    if request.method == 'POST' and all([form.is_valid(), items.is_valid()]):
        wanted = Counter()
        for row in items.cleaned_data:
            if row:
                wanted[row['product'].pk] += row['quantity']
        # Lock rows so two people cannot sell the same last unit
        stock = Product.objects.select_for_update().in_bulk(wanted)
        short = [p.name for pk, p in stock.items() if wanted[pk] > p.stock]
        if not short:
            order = form.save()
            for pk, qty in wanted.items():
                p = stock[pk]
                order.items.create(product=p, quantity=qty, price=p.selling_price, cost=p.cost_price)
                p.stock -= qty
                p.save(update_fields=['stock'])
            return redirect('orders')
        messages.error(request, 'Not enough stock: ' + ', '.join(short))
    return render(request, 'shop/form.html', {'form': form, 'items': items, 'title': 'New order'})


@require_POST
def order_paid(request, pk):
    order = get_object_or_404(Order, pk=pk)
    order.paid = order.total
    order.save(update_fields=['paid'])
    return redirect('orders')


@require_POST
@transaction.atomic
def order_delete(request, pk):
    order = get_object_or_404(Order.objects.select_for_update(), pk=pk)
    if order.status != 'cancelled':  # cancelling already put the stock back
        for item in order.items.all():
            Product.objects.filter(pk=item.product_id).update(stock=F('stock') + item.quantity)
    order.delete()
    return redirect('orders')


@login_not_required
def product_image(request, pk):
    data = Product.objects.filter(pk=pk).values_list('image_data', flat=True).first()
    if not data:
        raise Http404
    r = HttpResponse(bytes(data), content_type='image/jpeg')
    r['Cache-Control'] = 'public, max-age=31536000'  # the URL changes (?v=) when the photo does
    return r


def cart_lines(request):
    raw = request.session.get('cart', {})
    prods = Product.objects.defer('image_data').in_bulk([int(k) for k in raw])
    lines = []
    for k, q in raw.items():
        p = prods.get(int(k))
        if p and p.is_listed and p.stock > 0:
            q = min(q, p.stock)
            lines.append({'p': p, 'qty': q, 'sub': p.selling_price * q})
    return lines


def cart_summary(request):
    lines = cart_lines(request)
    return {'cart_n': sum(l['qty'] for l in lines), 'cart_total': sum(l['sub'] for l in lines)}


@login_not_required
@require_POST
def cart_add(request):
    cart = request.session.setdefault('cart', {})
    pid = str(get_object_or_404(Product, pk=request.POST.get('pid'), is_listed=True).pk)
    cart[pid] = cart.get(pid, 0) + 1
    request.session.modified = True
    return redirect(request.POST.get('next') or 'catalog')


@login_not_required
@require_POST
def cart_set(request):
    cart = request.session.setdefault('cart', {})
    pid, qty = request.POST.get('pid', ''), int(request.POST.get('qty') or 0)
    if qty > 0:
        cart[pid] = min(qty, 99)
    else:
        cart.pop(pid, None)
    request.session.modified = True
    return redirect('cart')


@login_not_required
@transaction.atomic
def cart(request):
    lines = cart_lines(request)
    form = CheckoutForm(request.POST or None)
    if request.method == 'POST' and lines and form.is_valid():
        if form.cleaned_data['website']:
            return redirect('catalog')
        stock = Product.objects.select_for_update().in_bulk([l['p'].pk for l in lines])
        short = [l['p'].name for l in lines if l['qty'] > stock[l['p'].pk].stock]
        if short:
            messages.error(request, 'Sorry, not enough stock for: ' + ', '.join(short))
        else:
            d = form.cleaned_data
            order = Order.objects.create(buyer=d['name'], phone=d['phone'], note=d['note'], source='shop', status='new')
            for l in lines:
                p = stock[l['p'].pk]
                order.items.create(product=p, quantity=l['qty'], price=p.selling_price, cost=p.cost_price)
                p.stock -= l['qty']
                p.save(update_fields=['stock'])
            request.session['cart'], request.session['last_order'] = {}, order.pk
            return redirect('thanks', pk=order.pk)
    return render(request, 'shop/cart.html', {
        'lines': lines, 'form': form, 'shop_name': settings.SHOP_NAME, **cart_summary(request)})


@login_not_required
def thanks(request, pk):
    if request.session.get('last_order') != pk:
        return redirect('catalog')
    order = get_object_or_404(Order.objects.prefetch_related('items__product'), pk=pk)
    lines = '\n'.join(f'{i.quantity} x {i.product.name} (RM{i.price * i.quantity:.2f})' for i in order.items.all())
    text = (f'Hi! I just placed order #{order.pk} on the shop page.\n{order.buyer} ({order.phone})\n{lines}\n'
            f'Total: RM{order.total:.2f}' + (f'\nNote: {order.note}' if order.note else ''))
    number = settings.WHATSAPP_NUMBER.lstrip('+')
    return render(request, 'shop/thanks.html', {
        'order': order, 'shop_name': settings.SHOP_NAME,
        'wa': f'https://wa.me/{number}?text={quote(text)}' if number else ''})


@require_POST
def product_delete(request, pk):
    p = get_object_or_404(Product, pk=pk)
    if p.orderitem_set.exists():  # keep history: hide it instead
        p.archived, p.is_listed = True, False
        p.save(update_fields=['archived', 'is_listed'])
        messages.success(request, f'{p.name} has past orders, so it was archived instead of deleted.')
    else:
        p.delete()
        messages.success(request, f'{p.name} deleted.')
    return redirect('products')


@require_POST
@transaction.atomic
def order_status(request, pk):
    order = get_object_or_404(Order.objects.select_for_update(), pk=pk)
    new = request.POST.get('status')
    allowed = {'new': ['confirmed', 'cancelled'], 'confirmed': ['collected', 'cancelled']}
    if new in allowed.get(order.status, []):
        if new == 'cancelled':
            for item in order.items.all():
                Product.objects.filter(pk=item.product_id).update(stock=F('stock') + item.quantity)
        order.status = new
        order.save(update_fields=['status'])
    nxt = request.POST.get('next', '')
    return redirect(nxt if nxt.startswith('/orders/') else 'orders')


@login_not_required
@require_POST
def cart_clear(request):
    request.session['cart'] = {}
    return redirect('cart')
