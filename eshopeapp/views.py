from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.models import User
from .models import Product, Order, Cart, CartItem
from .serializers import (
    RegisterSerializer, CustomTokenObtainPairSerializer,
    ProductSerializer, OrderSerializer, CartItemSerializer, UserProfileSerializer
)
from rest_framework.pagination import PageNumberPagination
from django.core.mail import send_mail
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

class StandardPagination(PageNumberPagination):
    page_size = 12
    page_size_query_param = 'page_size'
    max_page_size = 100

class ProductListView(generics.ListAPIView):
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductSerializer
    permission_classes = []
    pagination_class = StandardPagination

class ProductCreateView(generics.CreateAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAdminUser]

    def perform_create(self, serializer):
        serializer.save()
        logger.info(f"Product created by {self.request.user.username}")

class ProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAdminUser]

    def perform_update(self, serializer):
        serializer.save()
        logger.info(f"Product {serializer.instance.name} updated by {self.request.user.username}")

    def perform_destroy(self, instance):
        logger.info(f"Product {instance.name} deleted by {self.request.user.username}")
        instance.delete()

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = []
    serializer_class = RegisterSerializer

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            logger.info(f"User {request.user.username} logged out")
            return Response(status=status.HTTP_205_RESET_CONTENT)
        except Exception as e:
            logger.error(f"Logout failed: {str(e)}")
            return Response(status=status.HTTP_400_BAD_REQUEST)

class UserProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data)

class CartItemAddView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        product_id = request.data.get("product_id")
        quantity = int(request.data.get("quantity", 1))

        if not product_id:
            return Response({"error": "Product ID is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response({"error": "Product not found."}, status=status.HTTP_404_NOT_FOUND)

        cart, _ = Cart.objects.get_or_create(user=request.user)

        cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)
        if not created:
            cart_item.quantity += quantity
        else:
            cart_item.quantity = quantity
        cart_item.save()

        logger.info(f"Cart item added by {request.user.username}")
        return Response({"message": "Added to cart"}, status=status.HTTP_200_OK)

class CartItemListView(generics.ListAPIView):
    serializer_class = CartItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        cart, _ = Cart.objects.get_or_create(user=self.request.user)
        return CartItem.objects.filter(cart=cart)


class CartItemUpdateView(generics.UpdateAPIView):
    queryset = CartItem.objects.all()
    serializer_class = CartItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_update(self, serializer):
        serializer.save()
        logger.info(f"Cart item updated by {self.request.user.username}")

class CartItemDeleteView(generics.DestroyAPIView):
    queryset = CartItem.objects.all()
    permission_classes = [permissions.IsAuthenticated]

    def perform_destroy(self, instance):
        logger.info(f"Cart item {instance.product.name} deleted by {self.request.user.username}")
        instance.delete()

class OrderCreateView(generics.CreateAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
        logger.info(f"Order created by {self.request.user.username}")

class OrderListView(generics.ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        try:
            logger.info(f"Fetching orders for user: {self.request.user.username} (ID: {self.request.user.id})")
            queryset = Order.objects.filter(user=self.request.user)
            logger.info(f"Found {queryset.count()} orders for user ID {self.request.user.id}")
            if queryset.count() == 0:
                logger.info(f"All orders: {list(Order.objects.all().values('id', 'user__username', 'user_id'))}")
            return queryset
        except Exception as e:
            logger.error(f"Error in OrderListView: {str(e)}")
            raise

class CheckoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            logger.info(f"Checkout by user: {request.user.username} (ID: {request.user.id})")
            logger.info(f"Request data: {request.data}")
            cart = Cart.objects.get(user=request.user)
            cart_items = CartItem.objects.filter(cart=cart)
            if not cart_items:
                logger.warning("Cart is empty")
                return Response({"error": "Cart is empty"}, status=status.HTTP_400_BAD_REQUEST)
            shipping_address = request.data.get('shipping_address', '').strip()
            phone = request.data.get('phone', '').strip()
            if not shipping_address or not phone:
                logger.warning(f"Missing address or phone: address={shipping_address}, phone={phone}")
                return Response({"error": "Shipping address and phone are required"}, status=status.HTTP_400_BAD_REQUEST)
            for item in cart_items:
                order = Order.objects.create(
                    user=request.user,
                    product=item.product,
                    quantity=item.quantity,
                    shipping_address=shipping_address,
                    phone=phone
                )
                logger.info(f"Order {order.id} created for user {request.user.username} with address: {shipping_address}, phone: {phone}")
            cart_items.delete()
            return Response({"message": "Order placed successfully"}, status=status.HTTP_201_CREATED)
        except Cart.DoesNotExist:
            logger.error("Cart not found for user")
            return Response({"error": "Cart not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error in CheckoutView: {str(e)}")
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)