from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import include, path

from shop.forms import LoginForm

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', auth.LoginView.as_view(authentication_form=LoginForm), name='login'),
    path('logout/', auth.LogoutView.as_view(), name='logout'),
    path('', include('shop.urls')),
]
