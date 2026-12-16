from django.conf import settings
from django.contrib import admin
from django.contrib.auth.decorators import login_not_required
from django.views.generic import RedirectView
from django.contrib.auth import views as auth
from django.urls import include, path

from shop.forms import LoginForm

urlpatterns = [
    path('admin/', admin.site.urls),
    path('favicon.ico', login_not_required(RedirectView.as_view(url=settings.STATIC_URL + 'shop/favicon.ico'))),
    path('login/', auth.LoginView.as_view(authentication_form=LoginForm), name='login'),
    path('logout/', auth.LogoutView.as_view(), name='logout'),
    path('', include('shop.urls')),
]
