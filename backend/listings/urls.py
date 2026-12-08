from django.urls import path

from . import views

urlpatterns = [
    path('', views.ListingList.as_view()),
    path('choices/', views.Choices.as_view()),
    path('<int:pk>/', views.ListingDetail.as_view()),
    path('<int:pk>/offer/', views.MyOffer.as_view()),
    path('<int:pk>/offers/', views.OfferList.as_view()),
    path('<int:pk>/offers/<int:offer>/accept/', views.AcceptOffer.as_view()),
    path('<int:pk>/bids/', views.BidList.as_view()),
    path('<int:pk>/close/', views.CloseAuction.as_view()),
    path('<int:pk>/reopen/', views.ReopenAuction.as_view()),
]
