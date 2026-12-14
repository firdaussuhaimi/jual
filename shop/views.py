from collections import Counter
from datetime import timedelta

from urllib.parse import quote

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.db import transaction
from django.db.models import DecimalField, ExpressionWrapper, F, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ItemFormSet, OrderForm, ProductForm
from .models import Order, OrderItem, Product


def dashboard(request):
    orders = Order.objects.prefetch_related('items')
    today = timezone.localdate()
    days = [today - timedelta(days=n) for n in range(13, -1, -1)]
    rows = (OrderItem.objects.filter(order__date__gte=days[0]).values('order__date')
            .annotate(profit=Sum(ExpressionWrapper((F('price') - F('cost')) * F('quantity'),
                                                   output_field=DecimalField()))))
    by_day = {r['order__date']: float(r['profit']) for r in rows}
    return render(request, 'shop/dashboard.html', {
        'sales': sum(o.total for o in orders),
        'profit': sum(o.profit for o in orders),
        'unpaid': sum(o.balance for o in orders),
        'daily': {'labels': [d.strftime('%d %b') for d in days],
                  'profit': [by_day.get(d, 0) for d in days]},
        'top': list(OrderItem.objects.values('product__name')
                    .annotate(qty=Sum('quantity')).order_by('-qty')[:5]),
        'low': Product.objects.filter(stock__lte=F('low_stock_level')),
        'expiring': Product.objects.filter(stock__gt=0, expiry_date__lte=today + timedelta(days=30)),
    })


@login_not_required
def catalog(request):
    items = Product.objects.filter(is_listed=True, stock__gt=0)
    number = settings.WHATSAPP_NUMBER
    for p in items:
        p.save_rm = (p.market_price - p.selling_price) if p.market_price and p.market_price > p.selling_price else None
        text = f"Hi! I'd like to order {p.name} (RM{p.selling_price}). Quantity: "
        p.wa = f'https://wa.me/{number}?text={quote(text)}' if number else ''
    return render(request, 'shop/catalog.html', {
        'products': items, 'shop_name': settings.SHOP_NAME, 'has_wa': bool(number)})


def products(request):
    return render(request, 'shop/products.html', {'products': Product.objects.all()})


def product_edit(request, pk=None):
    product = get_object_or_404(Product, pk=pk) if pk else None
    form = ProductForm(request.POST or None, instance=product)
    if form.is_valid():
        form.save()
        return redirect('products')
    return render(request, 'shop/form.html', {'form': form, 'title': 'Product'})


def orders(request):
    return render(request, 'shop/orders.html', {
        'orders': Order.objects.prefetch_related('items__product')})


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
    for item in order.items.all():
        Product.objects.filter(pk=item.product_id).update(stock=F('stock') + item.quantity)
    order.delete()
    return redirect('orders')
