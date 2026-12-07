from rest_framework import generics, permissions, status
from rest_framework.response import Response

from .models import Interest
from .serializers import InterestCreateSerializer, InterestInboxSerializer
from .services import create_interest_and_notify


class InterestCreateView(generics.CreateAPIView):
    serializer_class = InterestCreateSerializer
    permission_classes = (permissions.IsAuthenticated,)
    throttle_scope = 'interest_create'

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        interest, whatsapp_url = create_interest_and_notify(
            buyer=request.user,
            listing=serializer.validated_data['listing'],
            message=serializer.validated_data.get('message', ''),
        )
        return Response(
            {
                'id': interest.id,
                'listing': interest.listing_id,
                'message': interest.message,
                'created_at': interest.created_at,
                'whatsapp_url': whatsapp_url,
            },
            status=status.HTTP_201_CREATED,
        )


class SellerInboxListView(generics.ListAPIView):
    serializer_class = InterestInboxSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Interest.objects.none()
        return (
            Interest.objects.filter(listing__seller=self.request.user)
            .select_related('listing', 'buyer', 'buyer__institution')
        )
