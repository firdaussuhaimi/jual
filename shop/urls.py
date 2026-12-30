from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('shop/', views.catalog, name='catalog'),
    path('img/<int:pk>/', views.product_image, name='product_image'),
    path('shop/cart/', views.cart, name='cart'),
    path('shop/cart/add/', views.cart_add, name='cart_add'),
    path('shop/cart/set/', views.cart_set, name='cart_set'),
    path('shop/thanks/<int:pk>/', views.thanks, name='thanks'),
    path('products/', views.products, name='products'),
    path('products/<int:pk>/delete/', views.product_delete, name='product_delete'),
    path('products/new/', views.product_edit, name='product_new'),
    path('products/<int:pk>/', views.product_edit, name='product_edit'),
    path('orders/', views.orders, name='orders'),
    path('orders/new/', views.order_new, name='order_new'),
    path('orders/<int:pk>/status/', views.order_status, name='order_status'),
    path('shop/cart/clear/', views.cart_clear, name='cart_clear'),
    path('orders/<int:pk>/paid/', views.order_paid, name='order_paid'),
    path('orders/<int:pk>/delete/', views.order_delete, name='order_delete'),
]
