from django.urls import path

from . import views

urlpatterns = [
    path('', views.OpportunityList.as_view()),
    path('<int:pk>/', views.OpportunityDetail.as_view()),
    path('<int:pk>/saved/', views.Save.as_view()),
]
