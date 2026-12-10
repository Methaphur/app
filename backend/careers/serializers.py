from django.core.validators import URLValidator
from django.utils.timezone import localdate
from rest_framework import serializers

from app.photos import PhotoField
from app.posts import PostSerializer

from .models import Opportunity


class OptionalDateField(serializers.DateField):
    def __init__(self, **kwargs):
        super().__init__(required=False, allow_null=True, **kwargs)

    def validate_empty_values(self, data):
        # What a form sends for a field left blank.
        return super().validate_empty_values(None if data == '' else data)


class LinkField(serializers.CharField):
    """A web address, which people often type without the start."""

    def __init__(self, **kwargs):
        super().__init__(max_length=500, required=False, allow_blank=True, **kwargs)
        self.validators.append(URLValidator(schemes=['http', 'https'], message="That doesn't look like a web address."))

    def to_internal_value(self, data):
        link = super().to_internal_value(data)
        return link if '://' in link else f'https://{link}'


class OpportunitySerializer(PostSerializer):
    photo = PhotoField(required=False, allow_null=True)
    link = LinkField()
    deadline = OptionalDateField()
    saved = serializers.SerializerMethodField()

    class Meta(PostSerializer.Meta):
        model = Opportunity
        fields = PostSerializer.Meta.fields + [
            'category', 'title', 'organisation', 'description', 'link', 'deadline', 'closed', 'saved',
        ]

    def get_saved(self, opportunity):
        # Looked up by the views. Nobody has saved a new one.
        return getattr(opportunity, 'saved', False)

    def validate_deadline(self, deadline):
        # One that has passed can stay, so that the rest can still be edited.
        unchanged = self.instance is not None and deadline == self.instance.deadline
        if deadline is not None and deadline < localdate() and not unchanged:
            raise serializers.ValidationError("That's in the past.")
        return deadline
