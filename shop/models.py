from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


def money(**kw):
    return models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], **kw)


class Product(models.Model):
    name = models.CharField(max_length=120)
    stock = models.PositiveIntegerField(default=0)
    cost_price = money()
    market_price = money(blank=True, null=True)
    selling_price = money()
    expiry_date = models.DateField(blank=True, null=True)
    low_stock_level = models.PositiveIntegerField(default=2)
    emoji = models.CharField(max_length=8, default='🛒', blank=True)
    is_listed = models.BooleanField('Show on customer page', default=True)
    image_data = models.BinaryField(null=True, editable=False)  # one small JPEG, kept in the database
    archived = models.BooleanField(default=False, editable=False)
    photo_ver = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} (RM{self.selling_price}, {self.stock} left)'


class Order(models.Model):
    STATUSES = [('new', 'New'), ('confirmed', 'Confirmed'), ('collected', 'Collected'), ('cancelled', 'Cancelled')]
    status = models.CharField(max_length=10, choices=STATUSES, default='collected')
    buyer = models.CharField(max_length=120)
    date = models.DateField(default=timezone.localdate)
    paid = money(default=0)
    source = models.CharField(max_length=10, default='admin')  # 'admin' or 'shop'
    phone = models.CharField(max_length=30, blank=True)
    note = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ['-date', '-id']

    @property
    def wa_link(self):  # Malaysian numbers: 012-345 -> 6012345
        d = ''.join(c for c in self.phone if c.isdigit())
        return f"https://wa.me/{'6' + d if d.startswith('0') else d}" if d else ''

    @property
    def total(self):
        return sum(i.price * i.quantity for i in self.items.all())

    @property
    def profit(self):
        return sum((i.price - i.cost) * i.quantity for i in self.items.all())

    @property
    def balance(self):
        if self.status == 'cancelled':
            return 0
        return max(self.total - self.paid, 0)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, models.PROTECT)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    # Copied at sale time so later price changes do not alter old profit
    price = money()
    cost = money()
