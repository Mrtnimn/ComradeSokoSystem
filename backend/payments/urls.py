from django.urls import path

from .views import (
    DarajaCallbackView,
    FeaturedConfigView,
    FeaturedPaymentDetailView,
    FeatureListingView,
)

urlpatterns = [
    path('payments/config/', FeaturedConfigView.as_view(), name='payment-config'),
    path('payments/feature/', FeatureListingView.as_view(), name='payment-feature'),
    path('payments/<int:pk>/', FeaturedPaymentDetailView.as_view(), name='payment-detail'),
    path('payments/callback/<str:token>/', DarajaCallbackView.as_view(), name='payment-callback'),
]
