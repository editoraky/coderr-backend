from rest_framework.routers import DefaultRouter

from order_app.api.views import OrderViewSet

router = DefaultRouter()
router.register('orders', OrderViewSet, basename='order')

urlpatterns = router.urls