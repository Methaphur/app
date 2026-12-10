"""
The archive. Anyone can browse and download; contributing needs an account.

New courses, semesters and files appear at once. Moderators hear about new
courses and semesters, and can fix one or hide it by unticking Appr in the admin.
Files can be reported.
"""

import re
from urllib.parse import quote

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count, Prefetch, Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.http import content_disposition_header
from django.utils.text import slugify
from django.views.decorators.http import require_safe
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from app.models import Course, School
from app.notify import notify_moderators
from app.throttling import ContributionThrottle

from .leaderboard import TOP, standings, started_rounds
from .models import Comment, CommentReport, Item, ItemReport, Itr
from .popular import count_open, popular
from .serializers import (
    CommentReportSerializer, CommentSerializer, CourseSerializer, ItemReportSerializer,
    ItemSerializer, ItrSerializer,
)
from .uploads import INLINE_TYPES, extension


def visible_courses():
    return Course.objects.filter(appr=True)


def visible_course(code, courses=None):
    """By its code, or by the code it had before NISER renumbered its courses."""
    course = Course.find(courses if courses is not None else visible_courses(), code)
    if course is None:
        raise Http404
    return course


def visible_itrs():
    return Itr.objects.filter(appr=True, course__appr=True)


def visible_items():
    return Item.objects.filter(itr__appr=True, itr__course__appr=True)


def visible_comments():
    return Comment.objects.filter(vis=True, itr__appr=True, itr__course__appr=True)


class ArchiveThrottle(ContributionThrottle):
    scope = 'archive-contribution'
    rate = '60/hour'


class OpenThrottle(ContributionThrottle):
    scope = 'archive-open'
    rate = '120/hour'


def profile_of(user):
    return user.profile if user.is_authenticated else None


class ArchiveView(APIView):
    throttle_classes = [ArchiveThrottle]

    def validated(self, serializer_class, **context):
        serializer = serializer_class(data=self.request.data, context={'request': self.request, **context})
        serializer.is_valid(raise_exception=True)
        return serializer


# --- Browsing ---

def file_name(item):
    """What to call a download, such as m101-midsem-fall-2024.pdf."""
    itr = item.itr
    return slugify(f'{itr.course.code} {item.name} {itr.label}') + extension(item.fl.name)


def describe_file(item):
    try:
        size = item.fl.size
    except OSError:
        size = None
    # Imports note each file's old name last, which means nothing to readers.
    description = re.sub(r'(?:^|\n\n)Imported from [^\n]*$', '', item.desc).strip()
    return {
        'id': item.pk,
        'name': item.name,
        'description': description,
        'type': extension(item.fl.name).lstrip('.'),
        'size': size,
        # Files recovered from the old archive's disk have nobody.
        'uploader': item.op.name if item.op and not item.anonymous else '',
        'url': f'/api/archive/files/{item.pk}/{file_name(item)}',
    }


def known_instructor(inst):
    """The instructor, or '' if nobody knows. The bulk import wrote "Unknown" then."""
    inst = inst.strip()
    return '' if inst.lower() == 'unknown' else inst


def describe_itr(itr):
    return {
        'id': itr.pk,
        'label': itr.label,
        'instructor': known_instructor(itr.inst),
        'files': [describe_file(item) for item in itr.item_set.all()],
    }


class CourseList(ArchiveView):
    """Every course at once. There are about a hundred, so the app can search them itself."""

    def get(self, request):
        courses = (
            visible_courses()
            .select_related('school')
            .annotate(files=Count('itr__item', filter=Q(itr__appr=True)))
            .order_by('code')
        )
        # So that a course can be found by who taught it.
        instructors = {}
        for course, inst in visible_itrs().order_by('inst').values_list('course_id', 'inst').distinct():
            inst = known_instructor(inst)
            if inst and inst not in instructors.setdefault(course, []):
                instructors[course].append(inst)
        return Response({
            'schools': list(School.objects.order_by('name').values('abbr', 'name')),
            'courses': [
                {
                    'code': c.code, 'formerly': c.old_code, 'name': c.name, 'school': c.school.abbr,
                    'instructors': instructors.get(c.pk, []), 'files': c.files,
                }
                for c in courses
            ],
        })

    def post(self, request):
        course = self.validated(CourseSerializer).save(op=request.user.profile, appr=True)
        notify_moderators('A course was added to the archive', (
            f'{request.user} added {course}.\n\n'
            'It is shown already. To fix it, or to hide it by unticking Appr, see Courses in the admin site.\n'
        ))
        return Response({'code': course.code}, status=201)


class CourseDetail(ArchiveView):
    def get(self, request, code):
        course = visible_course(code, visible_courses().select_related('school'))
        itrs = sorted(
            course.itr_set.filter(appr=True).select_related('course').prefetch_related(
                Prefetch('item_set', Item.objects.select_related('itr__course', 'op').order_by('name', 'pk')),
            ),
            # Newest first, and those of unknown year last. Spring is before fall.
            key=lambda itr: (itr.year_known, itr.year, ('WI', 'SP', 'SU', 'FA').index(itr.sem)),
            reverse=True,
        )
        return Response({
            'code': course.code,
            'formerly': course.old_code,
            'name': course.name,
            'school': course.school.name,
            'semesters': [describe_itr(itr) for itr in itrs],
        })


@require_safe
def download(request, pk, name):
    """Sends a file under a sensible name. `name` is only there to look nice."""
    item = get_object_or_404(visible_items().select_related('itr__course'), pk=pk)
    ext = extension(item.fl.name)
    headers = {
        'Content-Type': INLINE_TYPES.get(ext, 'application/octet-stream'),
        'Content-Disposition': content_disposition_header(ext not in INLINE_TYPES, file_name(item)),
    }
    if settings.NGINX_SENDS_FILES:
        return HttpResponse(headers={**headers, 'X-Accel-Redirect': f'/protected/{quote(item.fl.name)}'})
    try:
        response = FileResponse(item.fl.open())
    except FileNotFoundError:
        return HttpResponse(status=404)
    # Afterwards, because FileResponse guesses these and would override ours.
    for header, value in headers.items():
        response[header] = value
    return response


class Popular(ArchiveView):
    """Courses that others in the user's batch, or else everyone, are opening."""

    def get(self, request):
        label, courses = popular(visible_courses(), profile_of(request.user))
        return Response({'label': label, 'courses': [{'code': c.code, 'name': c.name} for c in courses]})


class FileOpened(ArchiveView):
    """The app says when someone opens a file. Only a count is kept, never who."""
    permission_classes = [AllowAny]
    throttle_classes = [OpenThrottle]

    def post(self, request, pk):
        item = get_object_or_404(visible_items().select_related('itr__course'), pk=pk)
        count_open(item.itr.course, profile_of(request.user))
        return Response(status=204)


class Leaderboard(ArchiveView):
    """The top uploaders of a round: the current one, or ?round=<id>."""

    def get(self, request):
        rounds = started_rounds()
        chosen = rounds[0] if rounds else None
        if 'round' in request.query_params:
            chosen = next((each for each in rounds if str(each[0].pk) == request.query_params['round']), None)
            if chosen is None:
                raise Http404
        ranked = standings(visible_items(), chosen[0].start, chosen[1]) if chosen else []
        mine = next((row for row in ranked if row['user'] == request.user.pk), None)
        return Response({
            'rounds': [{'id': each.pk, 'name': each.name, 'start': each.start, 'end': end} for each, end in rounds],
            'round': chosen and chosen[0].pk,
            'leaders': [
                {key: row[key] for key in ('rank', 'name', 'uploads')} for row in ranked if row['rank'] <= TOP
            ],
            'you': (
                {'rank': mine['rank'] if mine else None, 'uploads': mine['uploads'] if mine else 0}
                if request.user.is_authenticated else None
            ),
        })


# --- Contributing ---

class ItrList(ArchiveView):
    def post(self, request, code):
        course = visible_course(code)
        data = self.validated(ItrSerializer, course=course).validated_data
        try:
            with transaction.atomic():
                itr = Itr.objects.create(
                    course=course, op=request.user,
                    sem=data['sem'], year=data['year'], inst=data['instructor'], appr=True,
                )
        except IntegrityError:
            return Response({'detail': 'That semester is already here.'}, status=400)
        notify_moderators('A semester was added to the archive', (
            f'{request.user} added {itr}.\n\n'
            'It is shown already. To fix it, or to hide it by unticking Appr, see Itrs in the admin site.\n'
        ))
        return Response({'id': itr.pk}, status=201)


class FileList(ArchiveView):
    def post(self, request, pk):
        itr = get_object_or_404(visible_itrs(), pk=pk)
        item = self.validated(ItemSerializer).save(itr=itr, op=request.user)
        return Response(describe_file(item), status=201)


class FileReport(ArchiveView):
    def post(self, request, pk):
        item = get_object_or_404(visible_items(), pk=pk)
        data = self.validated(ItemReportSerializer).validated_data
        report = ItemReport.objects.create(user=request.user, item=item, **data)
        notify_moderators('A file was reported', (
            f'{request.user} reported "{item}" in {item.itr} as {report.get_typ_display()}.\n\n'
            f'{report.desc}\n\nSee Item reports in the admin site.\n'
        ))
        return Response(status=204)


class CommentList(ArchiveView):
    def get(self, request, pk):
        itr = get_object_or_404(visible_itrs(), pk=pk)
        comments = visible_comments().filter(itr=itr).select_related('user').order_by('posted')
        return Response(CommentSerializer(comments, many=True, context={'request': request}).data)

    def post(self, request, pk):
        itr = get_object_or_404(visible_itrs(), pk=pk)
        serializer = self.validated(CommentSerializer)
        serializer.save(itr=itr, user=request.user)
        return Response(serializer.data, status=201)


class CommentDetail(ArchiveView):
    def delete(self, request, pk):
        comment = get_object_or_404(visible_comments(), pk=pk, user=request.user)
        comment.vis = False
        comment.save(update_fields=['vis'])
        return Response(status=204)


class CommentReportView(ArchiveView):
    def post(self, request, pk):
        comment = get_object_or_404(visible_comments(), pk=pk)
        data = self.validated(CommentReportSerializer).validated_data
        report = CommentReport.objects.create(user=request.user, comment=comment, **data)
        notify_moderators('A comment was reported', (
            f'{request.user} reported a comment by {comment.user} as {report.get_typ_display()}:\n\n'
            f'{comment.text}\n\n{report.desc}\n\nSee Comment reports in the admin site.\n'
        ))
        return Response(status=204)
