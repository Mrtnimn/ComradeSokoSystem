from django.urls import path

from .views import InterestCreateView, SellerInboxListView

urlpatterns = [
    path('interests/', InterestCreateView.as_view(), name='interest-create'),
    path('interests/inbox/', SellerInboxListView.as_view(), name='interest-inbox'),
]
