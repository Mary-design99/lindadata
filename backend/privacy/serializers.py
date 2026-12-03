from rest_framework import serializers
from .models import VisitorLog, AuditLog


class VisitorLogSerializer(serializers.ModelSerializer):
    masked_id = serializers.SerializerMethodField()
    masked_phone = serializers.SerializerMethodField()

    class Meta:
        model = VisitorLog
        fields = [
            "id", "full_name", "national_id", "phone_number",
            "masked_id", "masked_phone", "channel", "purpose",
            "consent_given", "legal_hold", "created_at", "purge_at"
        ]
        extra_kwargs = {
            "national_id": {"write_only": True},
            "phone_number": {"write_only": True},
        }

    def get_masked_id(self, obj):
        val = obj.national_id or ""
        return f"{val[:2]}****{val[-2:]}" if len(val) >= 4 else "****"

    def get_masked_phone(self, obj):
        val = obj.phone_number or ""
        return f"{val[:4]}***{val[-3:]}" if len(val) >= 7 else "07** *** ***"


class UnmaskedVisitorSerializer(serializers.ModelSerializer):
    class Meta:
        model = VisitorLog
        fields = "__all__"


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = "__all__"
