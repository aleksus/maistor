from django.urls import path

from . import views

urlpatterns = [
    path("create/",
         views.CreateJobView.as_view(),
         name="create_job"),

    path("my-jobs/",
         views.MyJobsView.as_view(),
         name="my_jobs"),

    path(
        "available/",
        views.AvailableRequestsView.as_view(),
        name="available_requests"
    ),

    path(
        "available/<int:pk>/",
        views.RequestDetailView.as_view(),
        name="request_detail"
    ),

    path(
        "delete/<int:pk>/",
        views.DeleteJobView.as_view(),
        name="delete_job"
    ),

    path(
        "edit/<int:pk>/",
        views.UpdateJobView.as_view(),
        name="edit_job"
    ),
]
