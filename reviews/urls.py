
from django.urls import path

from . import views


urlpatterns = [
    path(
        "create/<int:offer_id>/",
        views.CreateReviewView.as_view(),
        name="create_review"
    ),
    path(
        "edit/<int:pk>/",
        views.UpdateReviewView.as_view(),
        name="edit_review"
    ),
    path(
        "delete/<int:pk>/",
        views.DeleteReviewView.as_view(),
        name="delete_review"
    ),
]
