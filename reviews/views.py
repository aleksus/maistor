
from django.contrib import messages
from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
    UserPassesTestMixin,
)
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import CreateView, UpdateView, DeleteView

from offers.models import Offer
from job_requests.models import JobRequest
from .forms import ReviewForm
from .models import Review


class ClientReviewAccessMixin(
    LoginRequiredMixin,
    UserPassesTestMixin,
    PermissionRequiredMixin,
):

    def test_func(self):
        return self.request.user.role == "client"

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(
                self.request,
                "Само клиенти могат да управляват отзиви."
            )
            return redirect("home")

        return super().handle_no_permission()


class CreateReviewView(ClientReviewAccessMixin, CreateView):
    model = Review
    form_class = ReviewForm
    template_name = "reviews/create_review.html"
    permission_required = "reviews.add_review"

    def get_offer(self):
        if not hasattr(self, "_offer"):
            self._offer = get_object_or_404(
                Offer.objects.select_related(
                    "job_request",
                    "master__user"
                ),
                pk=self.kwargs["offer_id"],
                job_request__client=self.request.user,
                status=Offer.Status.ACCEPTED,
                job_request__status=JobRequest.Status.COMPLETED
            )

        return self._offer

    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)

        if (
            request.user.is_authenticated
            and request.user.role == "client"
            and Review.objects.filter(
                offer_id=kwargs["offer_id"],
                offer__job_request__client=request.user
            ).exists()
        ):
            offer = get_object_or_404(
                Offer,
                pk=kwargs["offer_id"],
                job_request__client=request.user
            )
            messages.warning(
                request,
                "Вече си оставил отзив за тази поръчка."
            )
            return redirect("master_detail", pk=offer.master.pk)

        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["offer"] = self.get_offer()
        return context

    def form_valid(self, form):
        form.instance.offer = self.get_offer()

        response = super().form_valid(form)

        messages.success(
            self.request,
            "Благодарим ти за оставения отзив!"
        )

        return response

    def get_success_url(self):
        return reverse(
            "master_detail",
            kwargs={"pk": self.get_offer().master.pk}
        )


class UpdateReviewView(ClientReviewAccessMixin, UpdateView):
    model = Review
    form_class = ReviewForm
    template_name = "reviews/edit_review.html"
    context_object_name = "review"
    permission_required = "reviews.change_review"

    def get_queryset(self):
        return Review.objects.filter(
            offer__job_request__client=self.request.user
        ).select_related(
            "offer",
            "offer__master"
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["offer"] = self.object.offer
        return context

    def form_valid(self, form):
        messages.success(
            self.request,
            "Отзивът беше редактиран успешно."
        )
        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            "master_detail",
            kwargs={"pk": self.object.offer.master.pk}
        )


class DeleteReviewView(ClientReviewAccessMixin, DeleteView):
    model = Review
    template_name = "reviews/confirm_delete.html"
    context_object_name = "review"
    permission_required = "reviews.delete_review"

    def get_queryset(self):
        return Review.objects.filter(
            offer__job_request__client=self.request.user
        ).select_related(
            "offer",
            "offer__master"
        )

    def get_success_url(self):
        return reverse(
            "master_detail",
            kwargs={"pk": self.object.offer.master.pk}
        )

    def form_valid(self, form):
        messages.success(
            self.request,
            "Отзивът беше изтрит успешно."
        )
        return super().form_valid(form)
