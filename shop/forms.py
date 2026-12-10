from django import forms

from .models import Order, OrderItem, Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = '__all__'
        widgets = {'expiry_date': forms.DateInput(attrs={'type': 'date'})}


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['buyer', 'date', 'paid']
        labels = {'paid': 'Total paid (RM)'}
        widgets = {'date': forms.DateInput(attrs={'type': 'date'})}


ItemFormSet = forms.inlineformset_factory(
    Order, OrderItem, fields=['product', 'quantity'],
    extra=5, min_num=1, validate_min=True, can_delete=False,
)
