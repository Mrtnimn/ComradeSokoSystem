from django.core.exceptions import ImproperlyConfigured
from django.db.models import Case, F, IntegerField, Q, Value, When
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response
from rest_framework.views import APIView

from .cloudinary_utils import build_cloudinary_upload_signature
from .filters import ListingFilter
from .models import Category, Listing, ListingReport
from .permissions import IsOwnerOrReadOnly
from .serializers import CategorySerializer, ListingReportSerializer, ListingSerializer


class CategoryListView(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = (permissions.AllowAny,)


class CloudinaryUploadSignatureView(APIView):
    permission_classes = (permissions.IsAuthenticated,)
    throttle_scope = 'cloudinary_signature'

    @extend_schema(request=None, responses={200: dict, 503: dict})
    def post(self, request):
        try:
            payload = build_cloudinary_upload_signature()
        except ImproperlyConfigured:
            return Response(
                {'detail': 'Image upload is not configured on the server (missing CLOUDINARY_URL).'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response(payload, status=status.HTTP_200_OK)


class NullsLastOrderingFilter(OrderingFilter):
    """Ensure NULL dates sort last in both ascending and descending order across SQLite and Postgres."""

    NULLS_LAST_FIELDS = {'available_until', 'featured_until'}

    def filter_queryset(self, request, queryset, view):
        ordering = self.get_ordering(request, queryset, view)
        if not ordering:
            return queryset
        expressions = []
        for field in ordering:
            descending = field.startswith('-')
            name = field[1:] if descending else field
            if name in self.NULLS_LAST_FIELDS:
                expr = F(name).desc(nulls_last=True) if descending else F(name).asc(nulls_last=True)
                expressions.append(expr)
            else:
                expressions.append(field)
        return queryset.order_by(*expressions)


class ListingViewSet(viewsets.ModelViewSet):
    serializer_class = ListingSerializer
    permission_classes = (permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly)
    lookup_field = 'slug'
    filter_backends = (DjangoFilterBackend, SearchFilter, NullsLastOrderingFilter)
    filterset_class = ListingFilter
    search_fields = ('title', 'description', 'pickup_area')
    ordering_fields = ('price_kes', 'created_at', 'available_until', 'featured_until')

    def get_queryset(self):
        now = timezone.now()
        qs = (
            Listing.objects.select_related('seller', 'institution', 'category')
            .prefetch_related('images')
            .annotate(
                is_currently_featured=Case(
                    When(featured_until__gt=now, then=Value(1)),
                    default=Value(0),
                    output_field=IntegerField(),
                )
            )
            .order_by('-is_currently_featured', '-created_at')
        )
        if self.action == 'list':
            return qs.filter(status=Listing.Status.ACTIVE)
        if self.action == 'mine':
            return qs.filter(seller=self.request.user)
        if self.request.user and self.request.user.is_authenticated:
            return qs.filter(Q(status=Listing.Status.ACTIVE) | Q(seller=self.request.user))
        return qs.filter(status=Listing.Status.ACTIVE)

    def perform_create(self, serializer):
        if not (self.request.user.phone or '').strip():
            raise ValidationError(
                {'phone': 'Add a Kenyan phone number to your profile before posting a listing.'}
            )
        institution = serializer.validated_data.get('institution') or self.request.user.institution
        if not institution:
            raise ValidationError({'institution': 'Select an institution for this listing.'})
        serializer.save(seller=self.request.user, institution=institution)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def mine(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return self.get_paginated_response(serializer.data)

    @action(
        detail=True,
        methods=['post'],
        url_path='mark-sold',
        permission_classes=[permissions.IsAuthenticated, IsOwnerOrReadOnly],
    )
    def mark_sold(self, request, slug=None):
        listing = self.get_object()
        listing.status = Listing.Status.SOLD
        listing.save(update_fields=['status', 'updated_at'])
        return Response(self.get_serializer(listing).data, status=status.HTTP_200_OK)

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[permissions.IsAuthenticated],
    )
    def report(self, request, slug=None):
        listing = self.get_object()
        if ListingReport.objects.filter(listing=listing, reporter=request.user).exists():
            raise ValidationError({'listing': 'You have already reported this listing.'})
        serializer = ListingReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        report = ListingReport.objects.create(
            listing=listing,
            reporter=request.user,
            reason=serializer.validated_data['reason'],
            details=serializer.validated_data.get('details', ''),
        )
        return Response(ListingReportSerializer(report).data, status=status.HTTP_201_CREATED)
