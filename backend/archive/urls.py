from django.urls import path

from . import views

urlpatterns = [
    path('courses/', views.CourseList.as_view()),
    path('courses/<str:code>/', views.CourseDetail.as_view()),
    path('courses/<str:code>/semesters/', views.ItrList.as_view()),
    path('leaderboard/', views.Leaderboard.as_view()),
    path('popular/', views.Popular.as_view()),
    path('semesters/<int:pk>/files/', views.FileList.as_view()),
    path('semesters/<int:pk>/comments/', views.CommentList.as_view()),
    path('files/<int:pk>/report/', views.FileReport.as_view()),
    path('files/<int:pk>/opened/', views.FileOpened.as_view()),
    path('files/<int:pk>/<str:name>', views.download),
    path('comments/<int:pk>/', views.CommentDetail.as_view()),
    path('comments/<int:pk>/report/', views.CommentReportView.as_view()),
]
