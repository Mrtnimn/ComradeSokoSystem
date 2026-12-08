from datetime import timedelta
import secrets

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Listing

from .daraja import DarajaError
from .models import FeaturedPayment
from .serializers import FeaturedPaymentCreateSerializer, FeaturedPaymentSerializer
from .services import (
    initiate_featured_payment,
    process_stk_callback,
    reconcile_payment_with_query,
)


class FeaturedConfigView(APIView):
    permission_classes = (permissions.AllowAny,)

    @extend_schema(responses={200: dict})
    def get(self, request):
        return Response(
            {
                'featured_price_kes': int(getattr(settings, 'FEATURED_PRICE_KES', 20)),
                'featured_days': int(getattr(settings, 'FEATURED_DAYS', 7)),
            },
            status=status.HTTP_200_OK,
        )


class FeatureListingView(APIView):
    permission_classes = (permissions.IsAuthenticated,)
    throttle_scope = 'payment_feature'

    @extend_schema(
        request=FeaturedPaymentCreateSerializer,
        responses={201: FeaturedPaymentSerializer, 502: dict, 503: dict},
    )
    def post(self, request):
        serializer = FeaturedPaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        listing = get_object_or_404(
            Listing.objects.select_related('seller'),
            slug=serializer.validated_data['listing_slug'],
        )
        try:
            payment = initiate_featured_payment(
                listing=listing,
                user=request.user,
                phone=serializer.validated_data['phone'],
            )
        except ImproperlyConfigured as exc:
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except DarajaError as exc:
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            FeaturedPaymentSerializer(payment).data,
            status=status.HTTP_201_CREATED,
        )


class FeaturedPaymentDetailView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(responses={200: FeaturedPaymentSerializer})
    def get(self, request, pk):
        payment = get_object_or_404(
            FeaturedPayment.objects.select_related('listing'),
            pk=pk,
        )
        if payment.user_id != request.user.id and not request.user.is_staff:
            raise PermissionDenied('You do not have permission to view this payment.')

        if payment.status == FeaturedPayment.Status.PENDING:
            age = timezone.now() - payment.created_at
            if age >= timedelta(seconds=20) or request.query_params.get('reconcile') == '1':
                payment = reconcile_payment_with_query(payment)

        return Response(FeaturedPaymentSerializer(payment).data, status=status.HTTP_200_OK)


class DarajaCallbackView(APIView):
    permission_classes = (permissions.AllowAny,)
    authentication_classes = ()

    @extend_schema(request=dict, responses={200: dict, 403: dict})
    def post(self, request, token):
        expected = (getattr(settings, 'DARAJA', {}).get('CALLBACK_TOKEN') or '').strip()
        if not expected or not secrets.compare_digest(token, expected):
            return Response(
                {'detail': 'Invalid callback token.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        process_stk_callback(request.data)
        return Response(
            {'ResultCode': 0, 'ResultDesc': 'Accepted'},
            status=status.HTTP_200_OK,
        )
