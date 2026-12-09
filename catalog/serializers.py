from decimal import Decimal

from rest_framework import serializers

from .models import Category, Machine, Manufacturer, TechnicalCharacteristic


MAX_SQLITE_ID = 2**63 - 1


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name")


class ManufacturerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Manufacturer
        fields = ("id", "name")


class TechnicalCharacteristicSerializer(serializers.ModelSerializer):
    class Meta:
        model = TechnicalCharacteristic
        fields = ("name", "value", "unit")


class MachineListSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    manufacturer = ManufacturerSerializer(read_only=True)

    class Meta:
        model = Machine
        fields = ("id", "model_name", "category", "manufacturer")


class MachineDetailSerializer(MachineListSerializer):
    characteristics = TechnicalCharacteristicSerializer(many=True, read_only=True)

    class Meta(MachineListSerializer.Meta):
        fields = MachineListSerializer.Meta.fields + ("characteristics",)


class MachineSummarySerializer(MachineListSerializer):
    primary_characteristic = serializers.SerializerMethodField()

    def get_primary_characteristic(self, machine):
        if machine.summary_characteristics:
            return TechnicalCharacteristicSerializer(machine.summary_characteristics[0]).data
        return None

    class Meta(MachineListSerializer.Meta):
        fields = MachineListSerializer.Meta.fields + ("primary_characteristic",)


class MachineListParamsSerializer(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True, max_length=150)
    category = serializers.IntegerField(required=False, min_value=1, max_value=MAX_SQLITE_ID)
    manufacturer = serializers.IntegerField(
        required=False, min_value=1, max_value=MAX_SQLITE_ID
    )
    min_power = serializers.DecimalField(
        required=False, max_digits=12, decimal_places=2, min_value=Decimal(0)
    )
    max_power = serializers.DecimalField(
        required=False, max_digits=12, decimal_places=2, min_value=Decimal(0)
    )
    drive = serializers.CharField(required=False, max_length=255)
    summary = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        if "min_power" in attrs and "max_power" in attrs:
            if attrs["min_power"] > attrs["max_power"]:
                raise serializers.ValidationError(
                    {"max_power": "Верхняя граница мощности должна быть не меньше нижней."}
                )
        return attrs
