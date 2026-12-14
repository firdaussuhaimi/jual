from django import forms

from .models import Order, OrderItem, Product


def style(form):
    for f in form.fields.values():
        w = f.widget
        w.attrs['class'] = 'form-check-input' if w.input_type == 'checkbox' else (
            'form-select' if w.input_type == 'select' else 'form-control')


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = '__all__'
        widgets = {'expiry_date': forms.DateInput(attrs={'type': 'date'})}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        style(self)


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['buyer', 'date', 'paid']
        labels = {'paid': 'Total paid (RM)'}
        widgets = {'date': forms.DateInput(attrs={'type': 'date'})}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        style(self)


class ItemForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = ['product', 'quantity']

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        style(self)


ItemFormSet = forms.inlineformset_factory(
    Order, OrderItem, form=ItemForm,
    extra=5, min_num=1, validate_min=True, can_delete=False,
)
