from rest_framework import serializers
from .models import RequiredDocument


class RequiredDocumentSerializer(serializers.ModelSerializer):

    class Meta:
        model = RequiredDocument

        fields = [
            'required_doc_id',
            'scholarship',
            'document_name',
            'description',
            'is_mandatory'
        ]

        read_only_fields = [
            'required_doc_id',
            'scholarship'
        ]

    def validate_document_name(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                'Document name is required.'
            )

        return value