import io

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from PIL import Image, ImageOps

from .models import Order, OrderItem, Product


def style(form):
    for f in form.fields.values():
        w = f.widget
        if w.is_hidden:
            continue
        w.attrs['class'] = 'form-check-input' if w.input_type == 'checkbox' else (
            'form-select' if w.input_type == 'select' else 'form-control')


class LoginForm(AuthenticationForm):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        style(self)


class ProductForm(forms.ModelForm):
    photo = forms.ImageField(required=False, label='Photo')
    remove_photo = forms.BooleanField(required=False, label='Remove current photo')

    class Meta:
        model = Product
        fields = '__all__'
        widgets = {'expiry_date': forms.DateInput(attrs={'type': 'date'})}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        style(self)

    def clean_photo(self):
        f = self.cleaned_data.get('photo')
        if f and f.size > 8 * 1024 * 1024:
            raise forms.ValidationError('Photo is too big (max 8 MB).')
        return f

    def save(self, commit=True):
        p = super().save(commit=False)
        f = self.cleaned_data.get('photo')
        if f:  # shrink to a ~600px JPEG so it stays small in the database
            img = ImageOps.exif_transpose(Image.open(f)).convert('RGB')
            img.thumbnail((600, 600))
            buf = io.BytesIO()
            img.save(buf, 'JPEG', quality=80)
            p.image_data, p.photo_ver = buf.getvalue(), p.photo_ver + 1
        elif self.cleaned_data.get('remove_photo'):
            p.image_data, p.photo_ver = None, 0
        if commit:
            p.save()
        return p


class CheckoutForm(forms.Form):
    name = forms.CharField(max_length=120, label='Your name')
    phone = forms.CharField(max_length=30, label='WhatsApp / phone number')
    note = forms.CharField(max_length=300, required=False, label='Note (pickup time, etc.)')
    website = forms.CharField(required=False, widget=forms.HiddenInput)  # spam trap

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
        self.fields['product'].queryset = Product.objects.defer('image_data').filter(archived=False)
        style(self)


ItemFormSet = forms.inlineformset_factory(
    Order, OrderItem, form=ItemForm,
    extra=5, min_num=1, validate_min=True, can_delete=False,
)
