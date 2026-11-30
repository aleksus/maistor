from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


def format_euro(value):
    """Форматира число с два знака и български разделители."""
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return "—"

    formatted = f"{amount:,.2f}"
    formatted = (
        formatted
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", " ")
    )

    return f"{formatted} €"


@register.filter
def euro(value):
    """Форматира стойност като сума в евро."""
    if value is None or value == "":
        return "—"

    return format_euro(value)


@register.simple_tag
def budget_range(minimum, maximum):
    """Показва бюджет с минимална и/или максимална граница."""
    if minimum is None and maximum is None:
        return "Не е посочен"

    if minimum is None:
        return f"До {format_euro(maximum)}"

    if maximum is None:
        return f"От {format_euro(minimum)}"

    return (
        f"От {format_euro(minimum)} "
        f"до {format_euro(maximum)}"
    )

@register.inclusion_tag("partials/messages.html")
def show_messages(messages):
    """Показва системните съобщения чрез отделен шаблон."""
    return {"messages": messages}