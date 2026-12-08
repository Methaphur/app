from django.urls import path

from . import views

urlpatterns = [
    path('', views.ListingList.as_view()),
    path('choices/', views.Choices.as_view()),
    path('<int:pk>/', views.ListingDetail.as_view()),
]
