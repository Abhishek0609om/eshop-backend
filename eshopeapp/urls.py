from django.urls import path
from .views import (
    ProductListView, ProductCreateView, ProductDetailView,
    RegisterView, CustomTokenObtainPairView, LogoutView,
    UserProfileView, CartItemAddView, CartItemListView,
    CartItemUpdateView, CartItemDeleteView, OrderCreateView,
    OrderListView, CheckoutView
)
from rest_framework_simplejwt.views import TokenRefreshView
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('products/', ProductListView.as_view(), name='product-list'),
    path('products/create/', ProductCreateView.as_view(), name='product-create'),
    path('products/<int:pk>/', ProductDetailView.as_view(), name='product-detail'),
    path('register/', RegisterView.as_view(), name='auth_register'),
    path('login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('logout/', LogoutView.as_view(), name='auth_logout'),
    path('profile/', UserProfileView.as_view(), name='user-profile'),
    path('cart/add/', CartItemAddView.as_view(), name='cart-add'),
    path('cart/', CartItemListView.as_view(), name='cart-list'),
    path('cart/<int:pk>/', CartItemUpdateView.as_view(), name='cart-update'),
    path('cart/<int:pk>/delete/', CartItemDeleteView.as_view(), name='cart-delete'),
    path('orders/', OrderCreateView.as_view(), name='create-order'),
    path('orders/my/', OrderListView.as_view(), name='my-orders'),
    path('orders/checkout/', CheckoutView.as_view(), name='checkout'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)