from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from .models import Category, Machine, MachineStatus, Manufacturer, TechnicalCharacteristic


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


class EditorCredentialsSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(trim_whitespace=False, write_only=True)


class DraftSerializer(serializers.ModelSerializer):
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        pk_field=serializers.IntegerField(min_value=1, max_value=MAX_SQLITE_ID),
    )
    manufacturer = serializers.PrimaryKeyRelatedField(
        queryset=Manufacturer.objects.all(),
        pk_field=serializers.IntegerField(min_value=1, max_value=MAX_SQLITE_ID),
    )
    characteristics = TechnicalCharacteristicSerializer(many=True, required=False)

    class Meta:
        model = Machine
        fields = ("id", "model_name", "category", "manufacturer", "characteristics")

    @transaction.atomic
    def create(self, validated_data):
        characteristics = validated_data.pop("characteristics", [])
        draft = Machine.objects.create(status=MachineStatus.DRAFT, **validated_data)
        self.add_characteristics(draft, characteristics)
        return draft

    def update(self, instance, validated_data):
        characteristics = validated_data.pop("characteristics", None)
        instance = super().update(instance, validated_data)
        if characteristics is not None:
            instance.characteristics.all().delete()
            self.add_characteristics(instance, characteristics)
        return instance

    @staticmethod
    def add_characteristics(draft, characteristics):
        TechnicalCharacteristic.objects.bulk_create(
            TechnicalCharacteristic(machine=draft, **item) for item in characteristics
        )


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
