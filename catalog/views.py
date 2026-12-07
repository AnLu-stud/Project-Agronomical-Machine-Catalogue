from django.db.models import Func
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import AllowAny

from .models import Category, Machine, MachineStatus, Manufacturer
from .serializers import (
    CategorySerializer,
    MachineDetailSerializer,
    MachineListParamsSerializer,
    MachineListSerializer,
    ManufacturerSerializer,
)


PUBLISHED_MACHINES = Machine.objects.filter(
    status=MachineStatus.PUBLISHED
).select_related("category", "manufacturer")


class MachineListView(ListAPIView):
    permission_classes = [AllowAny]
    queryset = PUBLISHED_MACHINES.order_by("model_name", "pk")
    serializer_class = MachineListSerializer

    def get_queryset(self):
        params = MachineListParamsSerializer(data=self.request.query_params.dict())
        params.is_valid(raise_exception=True)
        filters = {
            f"{name}_id": params.validated_data[name]
            for name in ("category", "manufacturer")
            if name in params.validated_data
        }
        queryset = super().get_queryset().filter(**filters)
        search = params.validated_data.get("search")
        if search:
            queryset = queryset.alias(
                folded_model_name=Func("model_name", function="catalog_casefold")
            ).filter(folded_model_name__contains=search.casefold())
        return queryset


class MachineDetailView(RetrieveAPIView):
    permission_classes = [AllowAny]
    queryset = PUBLISHED_MACHINES
    serializer_class = MachineDetailSerializer


class CategoryListView(ListAPIView):
    permission_classes = [AllowAny]
    queryset = Category.objects.order_by("name", "pk")
    serializer_class = CategorySerializer


class ManufacturerListView(ListAPIView):
    permission_classes = [AllowAny]
    queryset = Manufacturer.objects.order_by("name", "pk")
    serializer_class = ManufacturerSerializer
