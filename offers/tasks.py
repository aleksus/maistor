from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from .models import Offer


@shared_task
def send_new_offer_notification(offer_id):
    try:
        offer = Offer.objects.select_related(
            "job_request",
            "job_request__client",
        ).get(pk=offer_id)
    except Offer.DoesNotExist:
        return "Офертата не е намерена."

    client = offer.job_request.client

    if not client.email:
        return "Клиентът няма посочен имейл адрес."

    subject = "Получихте нова оферта в Majstor.bg"

    message = (
        f"Здравейте, {client.username}!\n\n"
        f"Получихте нова оферта по заявката "
        f"„{offer.job_request.title}“.\n\n"
        f"Цена: {offer.price} €\n"
        f"Срок за изпълнение: {offer.estimated_days} дни\n\n"
        "Влезте в Majstor.bg, за да разгледате офертата."
    )

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[client.email],
        fail_silently=False,
    )

    return f"Известие изпратено до {client.email}."
