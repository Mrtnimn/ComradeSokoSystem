from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import InstitutionListView, MeView, PublicSellerDetailView, RegisterView

urlpatterns = [
    path('auth/register/', RegisterView.as_view(), name='auth-register'),
    path('auth/login/', TokenObtainPairView.as_view(), name='auth-login'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='auth-refresh'),
    path('auth/me/', MeView.as_view(), name='auth-me'),
    path('institutions/', InstitutionListView.as_view(), name='institution-list'),
    path('sellers/<slug:slug>/', PublicSellerDetailView.as_view(), name='seller-detail'),
]
