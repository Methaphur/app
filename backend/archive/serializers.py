from django.utils import timezone
from rest_framework import serializers

from app.models import Course, School
from app.photos import NotAPhoto

from . import uploads
from .combine import MAX_PAGES, combine_photos
from .models import Comment, CommentReport, Item, ItemReport, Itr, SEMS
from .uploads import PHOTO_TYPES, extension, validate_upload

# NISER began teaching in 2007.
FIRST_YEAR = 2007


class CourseSerializer(serializers.ModelSerializer):
    code = serializers.RegexField(
        r'^[A-Za-z]{1,3}\d{3}$',
        error_messages={'invalid': 'A course code looks like M101 or CSE421.'},
    )
    school = serializers.SlugRelatedField(slug_field='abbr', queryset=School.objects.all())

    class Meta:
        model = Course
        fields = ['code', 'name', 'school']

    def validate_code(self, code):
        existing = Course.find(Course.objects, code)
        if existing:
            raise serializers.ValidationError(
                'That course is already here.' if existing.appr
                else 'Someone has already suggested that course.'
            )
        return code.upper()


class ItrSerializer(serializers.Serializer):
    sem = serializers.ChoiceField(choices=SEMS)
    year = serializers.IntegerField()
    instructor = serializers.CharField(max_length=512)

    def validate_year(self, year):
        if not FIRST_YEAR <= year <= timezone.localdate().year + 1:
            raise serializers.ValidationError('Check the year.')
        return str(year)

    def validate(self, data):
        existing = Itr.objects.filter(
            course=self.context['course'], sem=data['sem'], year=data['year'],
        ).first()
        if existing:
            raise serializers.ValidationError(
                'That semester is already here.' if existing.appr
                else 'Someone has already suggested that semester.'
            )
        return data


class ItemSerializer(serializers.ModelSerializer):
    """A file, or photos of a paper's pages, which become one PDF."""

    file = serializers.FileField(source='fl', validators=[validate_upload], required=False)
    pages = serializers.ListField(
        child=serializers.FileField(), required=False, write_only=True, max_length=MAX_PAGES,
        error_messages={'max_length': f'Up to {MAX_PAGES} photos at a time.'},
    )
    description = serializers.CharField(source='desc', max_length=1000, required=False, allow_blank=True)

    class Meta:
        model = Item
        fields = ['name', 'description', 'file', 'pages', 'anonymous']

    def validate(self, data):
        pages = data.pop('pages', None)
        if pages and 'fl' in data:
            raise serializers.ValidationError({'file': 'Send a file or photos of pages, not both.'})
        if pages:
            for number, page in enumerate(pages, 1):
                if extension(page.name) not in PHOTO_TYPES:
                    raise serializers.ValidationError(
                        {'pages': f'Only photos can be made into a PDF, and page {number} isn\'t one.'})
            if sum(page.size for page in pages) > uploads.MAX_BYTES:
                raise serializers.ValidationError(
                    {'pages': f'Those photos are too big together. The limit is {uploads.MAX_BYTES // 1024 // 1024} MB.'})
            try:
                data['fl'] = combine_photos(pages)
            except NotAPhoto as error:
                raise serializers.ValidationError({'pages': str(error)})
        elif 'fl' not in data:
            raise serializers.ValidationError({'file': 'Choose a file.'})
        return data


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source='user.name', read_only=True)
    mine = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ['id', 'text', 'posted', 'author', 'mine']
        read_only_fields = ['posted']

    def get_mine(self, comment):
        return comment.user_id == self.context['request'].user.pk


class ReportSerializer(serializers.Serializer):
    description = serializers.CharField(source='desc', max_length=1000, required=False, allow_blank=True)


class ItemReportSerializer(ReportSerializer):
    reason = serializers.ChoiceField(source='typ', choices=ItemReport.TYPE_CHOICES)


class CommentReportSerializer(ReportSerializer):
    reason = serializers.ChoiceField(source='typ', choices=CommentReport.TYPE_CHOICES)
