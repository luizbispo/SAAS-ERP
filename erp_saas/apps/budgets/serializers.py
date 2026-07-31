from rest_framework import serializers

from .models import Budget, BudgetItem


class BudgetItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = BudgetItem
        fields = ["id", "description", "quantity", "unit_price", "subtotal"]
        read_only_fields = ["id", "subtotal"]

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("A quantidade deve ser maior que zero.")
        return value

    def validate_unit_price(self, value):
        if value < 0:
            raise serializers.ValidationError("O preço unitário não pode ser negativo.")
        return value


class BudgetSerializer(serializers.ModelSerializer):
    items = BudgetItemSerializer(many=True, read_only=True)

    class Meta:
        model = Budget
        fields = [
            "id",
            "project",
            "title",
            "currency",
            "total_amount",
            "status",
            "created_by",
            "decided_by",
            "decided_at",
            "created_at",
            "updated_at",
            "items",
        ]
        read_only_fields = [
            "id",
            "project",
            "total_amount",
            "status",
            "created_by",
            "decided_by",
            "decided_at",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        request = self.context["request"]
        validated_data["created_by"] = request.user
        return super().create(validated_data)
