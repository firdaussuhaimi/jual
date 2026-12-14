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

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} (RM{self.selling_price}, {self.stock} left)'


class Order(models.Model):
    buyer = models.CharField(max_length=120)
    date = models.DateField(default=timezone.localdate)
    paid = money(default=0)

    class Meta:
        ordering = ['-date', '-id']

    @property
    def total(self):
        return sum(i.price * i.quantity for i in self.items.all())

    @property
    def profit(self):
        return sum((i.price - i.cost) * i.quantity for i in self.items.all())

    @property
    def balance(self):
        return max(self.total - self.paid, 0)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, models.PROTECT)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    # Copied at sale time so later price changes do not alter old profit
    price = money()
    cost = money()
