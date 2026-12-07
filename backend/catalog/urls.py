from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CategoryListView, CloudinaryUploadSignatureView, ListingViewSet

router = DefaultRouter()
router.register('listings', ListingViewSet, basename='listing')

urlpatterns = [
    path('categories/', CategoryListView.as_view(), name='category-list'),
    path(
        'uploads/cloudinary-signature/',
        CloudinaryUploadSignatureView.as_view(),
        name='cloudinary-upload-signature',
    ),
    path('', include(router.urls)),
]
