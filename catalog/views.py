from django.db.models import Exists, FloatField, Func, OuterRef, Prefetch
from django.db.models.functions import Trim
from django.utils.functional import cached_property
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, Machine, MachineStatus, Manufacturer, TechnicalCharacteristic
from .serializers import (
    CategorySerializer,
    MachineDetailSerializer,
    MachineListParamsSerializer,
    MachineListSerializer,
    MachineSummarySerializer,
    ManufacturerSerializer,
)


PUBLISHED_MACHINES = Machine.objects.filter(
    status=MachineStatus.PUBLISHED
).select_related("category", "manufacturer")

NAMED_CHARACTERISTICS = TechnicalCharacteristic.objects.alias(
    folded_name=Func(Trim("name"), function="catalog_casefold"),
)
DRIVE_CHARACTERISTICS = NAMED_CHARACTERISTICS.filter(folded_name="привод").annotate(
    drive=Trim("value")
)


class MachineListView(ListAPIView):
    permission_classes = [AllowAny]
    queryset = PUBLISHED_MACHINES.order_by("model_name", "pk")
    serializer_class = MachineListSerializer

    @cached_property
    def params(self):
        params = MachineListParamsSerializer(data=self.request.query_params.dict())
        params.is_valid(raise_exception=True)
        return params.validated_data

    def get_serializer_class(self):
        if self.params["summary"]:
            return MachineSummarySerializer
        return super().get_serializer_class()

    def get_queryset(self):
        filters = {
            f"{name}_id": self.params[name]
            for name in ("category", "manufacturer")
            if name in self.params
        }
        queryset = super().get_queryset().filter(**filters)
        search = self.params.get("search")
        if search:
            queryset = queryset.alias(
                folded_model_name=Func("model_name", function="catalog_casefold")
            ).filter(folded_model_name__contains=search.casefold())

        power_limits = {
            f"horsepower__{lookup}": self.params[name]
            for name, lookup in (("min_power", "gte"), ("max_power", "lte"))
            if name in self.params
        }
        if power_limits:
            power = NAMED_CHARACTERISTICS.alias(
                horsepower=Func(
                    "value", "unit", function="catalog_horsepower", output_field=FloatField()
                ),
            ).filter(machine_id=OuterRef("pk"), folded_name="мощность двигателя", **power_limits)
            queryset = queryset.filter(Exists(power))

        drive = self.params.get("drive")
        if drive:
            queryset = queryset.filter(
                Exists(DRIVE_CHARACTERISTICS.filter(machine_id=OuterRef("pk"), drive=drive))
            )

        if self.params["summary"]:
            queryset = queryset.prefetch_related(
                Prefetch(
                    "characteristics",
                    queryset=TechnicalCharacteristic.objects.order_by("pk")[:1],
                    to_attr="summary_characteristics",
                )
            )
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


class MachineFiltersView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        drives = (
            DRIVE_CHARACTERISTICS.filter(machine__status=MachineStatus.PUBLISHED)
            .exclude(drive="")
            .order_by("drive")
            .values_list("drive", flat=True)
            .distinct()
        )
        return Response({"drives": list(drives)})
