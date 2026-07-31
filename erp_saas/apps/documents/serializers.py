from rest_framework import serializers

from .models import Document, DocumentVersion


class DocumentVersionSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = DocumentVersion
        fields = [
            "id",
            "version",
            "file",
            "file_url",
            "file_name",
            "content_type",
            "size",
            "notes",
            "uploaded_by",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "version",
            "file_name",
            "content_type",
            "size",
            "uploaded_by",
            "created_at",
        ]
        extra_kwargs = {"file": {"write_only": True}}

    def get_file_url(self, obj):
        request = self.context.get("request")
        if not obj.file:
            return None
        url = obj.file.url
        return request.build_absolute_uri(url) if request else url

    def create(self, validated_data):
        request = self.context["request"]
        document = self.context["document"]
        uploaded_file = validated_data["file"]

        last_version = document.versions.order_by("-version").first()
        next_version = (last_version.version + 1) if last_version else 1

        return DocumentVersion.objects.create(
            document=document,
            version=next_version,
            file=uploaded_file,
            file_name=uploaded_file.name,
            content_type=getattr(uploaded_file, "content_type", "") or "",
            size=uploaded_file.size,
            notes=validated_data.get("notes", ""),
            uploaded_by=request.user,
        )


class DocumentSerializer(serializers.ModelSerializer):
    latest_version = DocumentVersionSerializer(read_only=True)
    versions_count = serializers.IntegerField(source="versions.count", read_only=True)

    class Meta:
        model = Document
        fields = [
            "id",
            "project",
            "title",
            "category",
            "created_by",
            "created_at",
            "updated_at",
            "latest_version",
            "versions_count",
        ]
        read_only_fields = ["id", "project", "created_by", "created_at", "updated_at"]

    def create(self, validated_data):
        request = self.context["request"]
        validated_data["created_by"] = request.user
        return super().create(validated_data)
