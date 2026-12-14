from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('shop/', views.catalog, name='catalog'),
    path('products/', views.products, name='products'),
    path('products/new/', views.product_edit, name='product_new'),
    path('products/<int:pk>/', views.product_edit, name='product_edit'),
    path('orders/', views.orders, name='orders'),
    path('orders/new/', views.order_new, name='order_new'),
    path('orders/<int:pk>/paid/', views.order_paid, name='order_paid'),
    path('orders/<int:pk>/delete/', views.order_delete, name='order_delete'),
]
