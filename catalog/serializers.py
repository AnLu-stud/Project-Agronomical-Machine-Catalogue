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


class MachineListParamsSerializer(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True, max_length=150)
    category = serializers.IntegerField(required=False, min_value=1, max_value=MAX_SQLITE_ID)
    manufacturer = serializers.IntegerField(
        required=False, min_value=1, max_value=MAX_SQLITE_ID
    )
